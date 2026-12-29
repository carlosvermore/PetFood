"""Punto de entrada de la API PetFood: fabrica de aplicacion FastAPI."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.base import BaseHTTPMiddleware

from .bootstrap import initialize_database
from .config import PACKAGE_DIR, Settings
from .database import create_database_engine, create_session_factory, run_migrations
from .errors import AppError, NotFoundError
from .routers import admin_catalog, admin_orders, admin_system, auth, catalog, customer, health
from .throttle import LoginThrottle

logger = logging.getLogger("petfood.api")

SWAGGER_DIR = PACKAGE_DIR / "static" / "swagger"

OPENAPI_TAGS = [
    {"name": "Sistema", "description": "Salud y diagnostico del servicio."},
    {"name": "Autenticacion", "description": "Registro, inicio de sesion, renovacion y perfil."},
    {"name": "Catalogo publico", "description": "Categorias, productos y configuracion publica."},
    {"name": "Cliente", "description": "Direcciones, favoritos y pedidos del usuario autenticado."},
    {
        "name": "Administracion - Catalogo",
        "description": "Categorias, productos, imagenes e inventario.",
    },
    {
        "name": "Administracion - Pedidos y usuarios",
        "description": "Gestion de pedidos, clientes y usuarios.",
    },
    {
        "name": "Administracion - Sistema",
        "description": "Configuracion, tablero, reportes y auditoria.",
    },
]

_DOCS_PATHS = {"/api/docs", "/api/redoc", "/api/openapi.json"}


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Cabeceras de seguridad para respuestas de la API y de la web."""

    async def dispatch(self, request: Request, call_next):  # type: ignore[no-untyped-def]
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
        )
        path = request.url.path
        if path in _DOCS_PATHS or path.startswith("/api/docs-assets/"):
            response.headers.setdefault(
                "Content-Security-Policy",
                "default-src 'self'; script-src 'self' 'unsafe-inline'; "
                "style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
                "connect-src 'self'; frame-ancestors 'none'",
            )
        elif not path.startswith("/api/"):
            response.headers.setdefault(
                "Content-Security-Policy",
                "default-src 'self'; img-src 'self' data: blob:; "
                "style-src 'self' 'unsafe-inline'; script-src 'self'; "
                "font-src 'self' data:; connect-src 'self'; "
                "object-src 'none'; base-uri 'self'; frame-ancestors 'none'",
            )
        return response


def _register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content=exc.to_dict(), headers=exc.headers)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        details = []
        for error in exc.errors():
            location = [
                str(part) for part in error.get("loc", ()) if part not in ("body", "query", "path")
            ]
            details.append(
                {
                    "field": ".".join(location) or "solicitud",
                    "message": error.get("msg", "Valor invalido"),
                }
            )
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "validation_error",
                    "message": "Datos invalidos. Revisa los campos marcados.",
                    "details": details,
                }
            },
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = "not_found" if exc.status_code == 404 else "http_error"
        message = "Recurso no encontrado" if exc.status_code == 404 else str(exc.detail)
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": code, "message": message}},
            headers=getattr(exc, "headers", None),
        )

    @app.exception_handler(OperationalError)
    async def handle_database_busy(_request: Request, exc: OperationalError) -> JSONResponse:
        logger.exception("Error operacional de base de datos", exc_info=exc)
        return JSONResponse(
            status_code=503,
            content={
                "error": {
                    "code": "database_unavailable",
                    "message": "La base de datos esta ocupada. Intenta de nuevo en unos segundos.",
                }
            },
        )

    @app.exception_handler(Exception)
    async def handle_unexpected(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Error no controlado", exc_info=exc)
        return JSONResponse(
            status_code=500,
            content={"error": {"code": "internal_error", "message": "Error interno del servidor"}},
        )


def _configure_static(app: FastAPI, settings: Settings) -> None:
    app.mount("/media", StaticFiles(directory=settings.media_dir), name="media")
    if SWAGGER_DIR.is_dir():
        app.mount("/api/docs-assets", StaticFiles(directory=SWAGGER_DIR), name="swagger-assets")

    web_dir = settings.resolved_web_dir
    if web_dir is None:

        @app.get("/", include_in_schema=False)
        def api_only_root() -> dict[str, str]:
            current: Settings = app.state.settings
            return {
                "name": current.app_name,
                "version": current.version,
                "docs": "/api/docs",
                "web": "no compilada",
            }

        return

    assets_dir = web_dir / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="web-assets")

    resolved_root = web_dir.resolve()

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str) -> Response:
        if full_path.startswith(("api/", "media/")):
            raise NotFoundError("Recurso no encontrado")
        if full_path:
            candidate = (web_dir / full_path).resolve()
            try:
                candidate.relative_to(resolved_root)
            except ValueError:
                raise NotFoundError("Recurso no encontrado") from None
            if candidate.is_file():
                return FileResponse(candidate)
            if full_path.startswith("assets/") or "." in Path(full_path).name:
                raise NotFoundError("Recurso no encontrado")
        index = web_dir / "index.html"
        return FileResponse(index, headers={"Cache-Control": "no-cache"})


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    settings.ensure_directories()

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        run_migrations(settings)
        initialize_database(
            application.state.session_factory,
            settings,
            create_default_admin=settings.seed_default_admin,
            seed_demo_data=settings.seed_demo_data,
        )
        logger.info("PetFood API iniciada (datos en %s)", settings.data_dir)
        yield
        application.state.engine.dispose()

    local_swagger = (SWAGGER_DIR / "swagger-ui-bundle.js").is_file() and (
        SWAGGER_DIR / "swagger-ui.css"
    ).is_file()
    if local_swagger:
        docs_kwargs: dict = {
            "docs_url": "/api/docs",
            "redoc_url": None,
            "openapi_url": "/api/openapi.json",
            "swagger_js_url": "/api/docs-assets/swagger-ui-bundle.js",
            "swagger_css_url": "/api/docs-assets/swagger-ui.css",
            "swagger_favicon_url": "/api/docs-assets/favicon-32x32.png",
            "swagger_ui_parameters": {"persistAuthorization": True, "displayRequestDuration": True},
        }
    else:
        docs_kwargs = {
            "docs_url": "/api/docs",
            "redoc_url": "/api/redoc",
            "openapi_url": "/api/openapi.json",
        }

    app = FastAPI(
        title=settings.app_name,
        version=settings.version,
        description=(
            "API REST de PetFood para gestionar catalogo, inventario y pedidos de una tienda "
            "de productos para mascotas. Autenticacion con JWT y roles ADMIN, STAFF y CUSTOMER."
        ),
        openapi_tags=OPENAPI_TAGS,
        lifespan=lifespan,
        **docs_kwargs,
    )

    engine = create_database_engine(settings)
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = create_session_factory(engine)
    app.state.login_throttle = LoginThrottle(
        max_attempts=settings.login_max_attempts, window_seconds=settings.login_lock_seconds
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["Authorization", "Content-Type"],
    )
    app.add_middleware(SecurityHeadersMiddleware)
    _register_exception_handlers(app)

    api_router = APIRouter(prefix="/api/v1")
    api_router.include_router(health.router)
    api_router.include_router(auth.router)
    api_router.include_router(catalog.router)
    api_router.include_router(customer.router)
    api_router.include_router(admin_catalog.router)
    api_router.include_router(admin_orders.router)
    api_router.include_router(admin_system.router)
    app.include_router(api_router)

    _configure_static(app, settings)
    return app


app = create_app()
