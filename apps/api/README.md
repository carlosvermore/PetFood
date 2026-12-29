# PetFood API (`apps/api`)

API REST de PetFood construida con **Python 3.12**, **FastAPI**, **SQLAlchemy 2**, **Alembic** y
**SQLite en modo WAL**. Contiene el dominio de la tienda (catálogo, carrito/pedidos, usuarios con
roles `ADMIN`, `STAFF` y `CUSTOMER`), las migraciones, los datos semilla y la web compilada que se
sirve en la misma URL.

También es el servicio que embebe la aplicación de escritorio y la base de datos de la app Android.

## Puesta en marcha

Desde la raíz del repositorio (requiere [uv](https://docs.astral.sh/uv/), que instalará Python 3.12
automáticamente):

```powershell
uv sync
uv run uvicorn petfood_api.main:app --host 0.0.0.0 --port 8000
```

En el primer arranque la API:

1. Crea las carpetas de datos en `%LOCALAPPDATA%\PetFood` (o en `PETFOOD_DATA_DIR`).
2. Aplica las migraciones de Alembic y crea `petfood.db`.
3. Crea la configuración de la tienda y el catálogo semilla (5 categorías y 10 productos).
4. Crea el administrador de desarrollo `admin@petfood.com` / `Admin1234!` (si
   `PETFOOD_SEED_DEFAULT_ADMIN=true`, valor por defecto).
5. Siembra los datos de demostración (3 clientes, 1 empleado y 11 pedidos) si
   `PETFOOD_SEED_DEMO_DATA=true` y la base está vacía (valor por defecto).

Después abre:

| Destino | URL |
|---|---|
| Tienda web | `http://localhost:8000/` |
| Administración web | `http://localhost:8000/admin` |
| Swagger UI | `http://localhost:8000/api/docs` |
| ReDoc (si no hay Swagger local) | `http://localhost:8000/api/redoc` |
| OpenAPI JSON | `http://localhost:8000/api/openapi.json` |
| Salud | `http://localhost:8000/api/v1/health` |

> La web que se sirve en `/` y `/admin` es el build copiado en
> `apps/api/petfood_api/static/web`. Para actualizarla tras cambiar `apps/web`, ejecuta
> `npm run build` dentro de `apps/web` (el script `postbuild` la copia automáticamente).

## Configuración

Todas las opciones se leen de variables de entorno con prefijo `PETFOOD_` (o de un archivo `.env`
en el directorio desde el que se ejecuta uvicorn). Las más usadas:

| Variable | Por defecto | Descripción |
|---|---|---|
| `PETFOOD_DATA_DIR` | `%LOCALAPPDATA%\PetFood` (`~/.local/share/petfood` en Linux/macOS) | Carpeta de base de datos, medios, respaldos y logs |
| `PETFOOD_HOST` / `PETFOOD_PORT` | `0.0.0.0` / `8000` | Interfaz y puerto |
| `PETFOOD_ENVIRONMENT` | `development` | Entorno (`development` o `production`) |
| `PETFOOD_SEED_DEFAULT_ADMIN` | `true` | Crear el administrador de desarrollo |
| `PETFOOD_DEFAULT_ADMIN_EMAIL` / `PETFOOD_DEFAULT_ADMIN_PASSWORD` | `admin@petfood.com` / `Admin1234!` | Credenciales del administrador inicial |
| `PETFOOD_SEED_DEMO_DATA` | `true` | Sembrar datos de demostración en bases vacías |
| `PETFOOD_JWT_SECRET` | se genera y guarda en `.jwt_secret` | Secreto de firma de tokens |
| `PETFOOD_ACCESS_TOKEN_MINUTES` / `PETFOOD_REFRESH_TOKEN_DAYS` | `30` / `14` | Vigencia de tokens |
| `PETFOOD_CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Orígenes permitidos (Vite en desarrollo) |
| `PETFOOD_MAX_UPLOAD_BYTES` | `2097152` | Tamaño máximo de imagen (2 MB) |
| `PETFOOD_LOGIN_MAX_ATTEMPTS` / `PETFOOD_LOGIN_LOCK_SECONDS` | `5` / `300` | Bloqueo temporal tras intentos fallidos |
| `PETFOOD_WEB_DIR` | build embebido | Carpeta de la web compilada (opcional) |

Ejemplo en Windows PowerShell:

```powershell
$env:PETFOOD_SEED_DEMO_DATA = "false"
$env:PETFOOD_SEED_DEFAULT_ADMIN = "false"
$env:PETFOOD_DATA_DIR = ".data\api"
uv run uvicorn petfood_api.main:app --host 0.0.0.0 --port 8000
```

La lista completa de campos está en `petfood_api/config.py`.

## Datos y estructura

- **Base de datos:** `%LOCALAPPDATA%\PetFood\petfood.db` (SQLite WAL).
- **Medios:** `%LOCALAPPDATA%\PetFood\media` (semilla y subidas).
- **Respaldos:** `%LOCALAPPDATA%\PetFood\backups`.
- **Logs:** `%LOCALAPPDATA%\PetFood\logs`.
- **Código:** `petfood_api/`
  - `main.py`: fábrica de la aplicación FastAPI, middleware y montaje de la web.
  - `config.py`: configuración `PETFOOD_*`.
  - `bootstrap.py` y `demo.py`: catálogo semilla, administrador inicial y datos de demostración.
  - `routers/`: endpoints `/api/v1` (salud, autenticación, catálogo, cliente y administración).
  - `migrations/`: migraciones Alembic (se aplican solas al arrancar).
  - `static/web/`: build de la web servido por la API.
  - `assets/seed_media/`: imágenes de los productos semilla.

> No ejecutes la API de desarrollo y el escritorio a la vez sobre el mismo puerto y la misma
> carpeta de datos. Para pruebas aisladas, usa `PETFOOD_DATA_DIR` (API) o `--data-dir` (escritorio)
> con una carpeta dentro de `.data/` (ignorada por Git).

## Pruebas y calidad

```powershell
# Pruebas de la API (desde la raíz)
uv run pytest apps/api/tests

# Cobertura combinada con el escritorio
uv run pytest --cov=petfood_api --cov=petfood_desktop --cov-report=term-missing

# Lint y formato
uv run ruff check apps/api
uv run ruff format --check apps/api

# Seguridad
uv run bandit -r apps/api/petfood_api -x "*/tests/*,*/migrations/*"
```

Las pruebas usan bases temporales con `seed_demo_data=False`. La batería completa está en
[`scripts/quality.ps1`](../../scripts/quality.ps1) y el plan de pruebas en
[`docs/qa/plan-de-pruebas.md`](../../docs/qa/plan-de-pruebas.md).

## Herramientas relacionadas

- [`apps/desktop`](../desktop/README.md): empaqueta la API en PetFood Hub para Windows.
- [`apps/web`](../web/README.md): build que se copia en `petfood_api/static/web`.
- Documento OpenAPI: se genera en tiempo de ejecución en `/api/openapi.json`.
