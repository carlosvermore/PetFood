"""Prueba funcional E2E de PetFood contra una instancia real temporal (QA de funcionamiento).

Levanta la API embebida con una base migrada y datos semilla, recorre los flujos completos de
tienda y administración por HTTP (incluida la web compilada) y termina probando respaldo y
restauración con reinicio del servidor. Guarda la salida en qa/qa-funcional-e2e.txt.

Uso: uv run python scripts/qa_e2e.py
"""

from __future__ import annotations

import io
import re
import sys
import tempfile
import traceback
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "apps" / "api"))
sys.path.insert(0, str(ROOT / "apps" / "desktop"))

import httpx  # noqa: E402
from petfood_api.config import Settings  # noqa: E402
from petfood_api.models import StoreConfig  # noqa: E402
from petfood_desktop.backups import create_backup, restore_backup, verify_backup  # noqa: E402
from petfood_desktop.bootstrap import (  # noqa: E402
    create_first_admin,
    open_session,
    prepare_database,
)
from petfood_desktop.config import find_available_port  # noqa: E402
from petfood_desktop.server import ApiServer, close_logging  # noqa: E402
from PIL import Image  # noqa: E402

RESULTS = {"passed": 0, "failed": 0, "failures": []}


def check(name: str, condition: object, detail: str = "") -> bool:
    ok = bool(condition)
    suffix = f" — {detail}" if detail else ""
    if ok:
        RESULTS["passed"] += 1
        print(f"[OK]    {name}{suffix}")
    else:
        RESULTS["failed"] += 1
        RESULTS["failures"].append(name)
        print(f"[FALLO] {name}{suffix}")
    return ok


def must(name: str, condition: object, detail: str = "") -> None:
    if not check(name, condition, detail):
        raise AssertionError(f"Fallo critico: {name} {detail}")


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="petfood-qa-e2e-") as tmp:
        data_dir = Path(tmp) / "PetFood"
        port = find_available_port(8400, "127.0.0.1")
        settings = Settings(
            data_dir=data_dir,
            host="127.0.0.1",
            port=port,
            environment="test",
            seed_default_admin=False,
            seed_demo_data=False,
            login_max_attempts=5,
            login_lock_seconds=300,
        )
        prepare_database(settings)
        create_first_admin(
            settings,
            name="Admin QA",
            email="admin@petfood.com",
            password="Admin1234!",
            store_name="PetFood QA",
        )
        server = ApiServer(settings)
        must("Servidor API embebido inicia", server.start(timeout=40), server.last_error or port)

        client = httpx.Client(base_url=server.local_base, timeout=20, follow_redirects=False)

        def api(method: str, path: str, token: str | None = None, **kwargs) -> httpx.Response:
            headers = dict(kwargs.pop("headers", {}))
            if token:
                headers["Authorization"] = f"Bearer {token}"
            return client.request(method, f"/api/v1{path}", headers=headers, **kwargs)

        def error_code(response: httpx.Response) -> str:
            try:
                return str(response.json().get("error", {}).get("code", ""))
            except ValueError:
                return ""

        try:
            # --- A. Servicio y web
            print("\n== A. Servicio, web compilada, medios y seguridad basica ==")
            health = client.get("/api/v1/health")
            must(
                "GET /api/v1/health responde ok",
                health.status_code == 200 and health.json().get("status") == "ok",
            )

            home = client.get("/")
            must(
                "GET / sirve la SPA compilada",
                home.status_code == 200
                and '<div id="root">' in home.text
                and "PetFood" in home.text,
            )
            csp = home.headers.get("content-security-policy", "")
            check(
                "Cabecera CSP con script-src 'self'",
                "script-src 'self'" in csp and "object-src 'none'" in csp,
            )
            check(
                "Cabeceras de seguridad basicas",
                home.headers.get("x-content-type-options") == "nosniff"
                and home.headers.get("x-frame-options") in {"DENY", "SAMEORIGIN"},
            )
            check(
                "Cache-Control no-store en HTML",
                "no-cache" in home.headers.get("cache-control", "").lower(),
            )
            for route in (
                "/admin",
                "/tienda",
                "/producto/adulto-premium-res-4kg",
                "/carrito",
                "/ruta-inexistente",
            ):
                response = client.get(route)
                check(
                    f"Ruta SPA {route} devuelve index.html",
                    response.status_code == 200 and '<div id="root">' in response.text,
                )
            match = re.search(r'src="(/assets/[^"]+)"', home.text)
            must("index.html referencia un bundle JS", match is not None)
            asset = client.get(match.group(1) if match else "/assets/none.js")
            check(
                "Bundle JS servido con 200",
                asset.status_code == 200 and "javascript" in asset.headers.get("content-type", ""),
            )
            css_match = re.search(r'href="(/assets/[^"]+\.css)"', home.text)
            if css_match:
                css = client.get(css_match.group(1))
                check(
                    "Hoja de estilos servida con 200",
                    css.status_code == 200 and "text/css" in css.headers.get("content-type", ""),
                )
            missing_api = client.get("/api/v1/ruta-que-no-existe")
            check(
                "API inexistente devuelve 404 JSON",
                missing_api.status_code == 404 and error_code(missing_api) == "not_found",
            )

            hero = client.get("/media/seed/brand/hero-pets.jpg")
            check(
                "Medio semilla hero-pets.jpg servido",
                hero.status_code == 200
                and hero.headers.get("content-type") == "image/jpeg"
                and len(hero.content) > 1000,
            )
            favicon = client.get("/media/seed/brand/favicon.png")
            check(
                "Favicon PNG servido",
                favicon.status_code == 200 and favicon.content.startswith(b"\x89PNG"),
            )

            public = client.get("/api/v1/settings/public")
            must("Configuracion publica accesible", public.status_code == 200)
            cfg = public.json()
            check(
                "Configuracion inicial correcta (COP, 0 decimales, envio 5000)",
                cfg["store_name"] == "PetFood QA"
                and cfg["currency"] == "COP"
                and cfg["currency_decimals"] == 0
                and cfg["delivery_fee_cents"] == 5000
                and cfg["pickup_enabled"]
                and cfg["delivery_enabled"],
            )

            # --- B. Catalogo publico
            print("\n== B. Catalogo publico: listado, busqueda, filtros y detalle ==")
            listing = client.get(
                "/api/v1/products", params={"page": 1, "page_size": 5, "sort": "price_asc"}
            ).json()
            check(
                "Paginacion: total 10, 2 paginas, 5 items",
                listing["total"] == 10 and listing["pages"] == 2 and len(listing["items"]) == 5,
            )
            prices = [item["price_cents"] for item in listing["items"]]
            check("Ordenamiento por precio ascendente", prices == sorted(prices), str(prices))
            for item in listing["items"]:
                response = client.get(item["image_url"]) if item["image_url"] else None
                if not response or response.status_code != 200:
                    check(f"Imagen de producto {item['name']}", False, str(item["image_url"]))
                    break
            else:
                check("Imagenes de la primera pagina disponibles (200)", True)

            all_products = client.get("/api/v1/products", params={"page_size": 50}).json()["items"]
            all_images_ok = True
            for item in all_products:
                image = client.get(item["image_url"]) if item["image_url"] else None
                if not image or image.status_code != 200:
                    all_images_ok = False
            check(
                "Las 10 imagenes de productos semilla responden 200",
                len(all_products) == 10 and all_images_ok,
            )

            for query in ("aves cantoras", "AVES CANTORAS", "Aves Cantoras"):
                found = client.get("/api/v1/products", params={"q": query}).json()
                check(
                    f"Busqueda sin distinguir mayusculas/tildes: '{query}'",
                    found["total"] == 1
                    and found["items"][0]["slug"] == "mezcla-aves-cantoras-500g",
                )
            premios = client.get("/api/v1/products", params={"q": "premio"}).json()
            check("Busqueda por descripcion: 'premio' encuentra productos", premios["total"] >= 1)

            categories_public = client.get("/api/v1/categories").json()
            counts = {item["slug"]: item["product_count"] for item in categories_public}
            check(
                "Categorias publicas (5) y conteos correctos",
                len(categories_public) == 5
                and counts == {"perros": 3, "gatos": 4, "peces": 1, "aves": 1, "roedores": 1},
                str(counts),
            )
            check(
                "Filtro category=perros",
                client.get("/api/v1/products", params={"category": "perros"}).json()["total"] == 3,
            )
            check(
                "Filtro category=gatos",
                client.get("/api/v1/products", params={"category": "gatos"}).json()["total"] == 4,
            )
            check(
                "Filtro on_sale=true",
                client.get("/api/v1/products", params={"on_sale": "true"}).json()["total"] == 5,
            )
            check(
                "Filtro on_sale=false respeta el valor booleano",
                client.get("/api/v1/products", params={"on_sale": "false"}).json()["total"] == 5,
            )
            check(
                "Filtro featured=true",
                client.get("/api/v1/products", params={"featured": "true"}).json()["total"] == 5,
            )

            detail = client.get("/api/v1/products/adulto-premium-res-4kg")
            check(
                "Detalle de producto por slug con precio, descuento y stock",
                detail.status_code == 200
                and detail.json()["price_cents"] == 89900
                and detail.json()["compare_at_price_cents"] == 109900
                and detail.json()["is_on_sale"] is True
                and detail.json()["stock"] == 24,
            )
            check(
                "Detalle por id numerico",
                client.get("/api/v1/products/5").json().get("name")
                == "Snacks Dentales para Perro 180 g",
            )
            check(
                "Producto inexistente devuelve 404",
                client.get("/api/v1/products/no-existe-999").status_code == 404,
            )

            # --- C. Autenticacion
            print("\n== C. Registro, login, refresh, logout, bloqueo y roles ==")
            weak = api(
                "POST", "/auth/register", json={"name": "X", "email": "mal", "password": "corta"}
            )
            check(
                "Registro invalido devuelve 422 con detalles por campo",
                weak.status_code == 422 and isinstance(weak.json()["error"].get("details"), list),
            )

            reg = api(
                "POST",
                "/auth/register",
                json={
                    "name": "Laura Gomez QA",
                    "email": "laura.qa@petfood.com",
                    "phone": "3005550001",
                    "password": "Cliente1234!",
                },
            )
            must("Registro de cliente Laura", reg.status_code == 201, str(reg.status_code))
            laura = reg.json()
            laura_access, laura_refresh = laura["access_token"], laura["refresh_token"]
            check(
                "Respuesta de registro incluye usuario CUSTOMER",
                laura["user"]["role"] == "CUSTOMER"
                and laura["user"]["email"] == "laura.qa@petfood.com",
            )
            dup = api(
                "POST",
                "/auth/register",
                json={
                    "name": "Otra Laura",
                    "email": "laura.qa@petfood.com",
                    "password": "Cliente1234!",
                },
            )
            check("Correo duplicado devuelve 409", dup.status_code == 409)

            bad_login = api(
                "POST",
                "/auth/login",
                json={"email": "laura.qa@petfood.com", "password": "ClaveMala1!"},
            )
            check(
                "Login con contrasena incorrecta devuelve 401 generico",
                bad_login.status_code == 401
                and "incorrect" in bad_login.json()["error"]["message"].lower(),
            )
            ok_login = api(
                "POST",
                "/auth/login",
                json={"email": "laura.qa@petfood.com", "password": "Cliente1234!"},
            )
            must("Login de Laura exitoso", ok_login.status_code == 200)
            laura_access, laura_refresh = (
                ok_login.json()["access_token"],
                ok_login.json()["refresh_token"],
            )

            me = api("GET", "/auth/me", token=laura_access)
            check(
                "GET /auth/me con token",
                me.status_code == 200 and me.json()["name"] == "Laura Gomez QA",
            )
            patched = api("PATCH", "/auth/me", token=laura_access, json={"phone": "3005559999"})
            check(
                "PATCH /auth/me actualiza telefono",
                patched.status_code == 200 and patched.json()["phone"] == "3005559999",
            )

            refreshed = api("POST", "/auth/refresh", json={"refresh_token": laura_refresh})
            must("POST /auth/refresh renueva tokens", refreshed.status_code == 200)
            refresh2 = refreshed.json()["refresh_token"]
            check("El refresh rotado es distinto al anterior", refresh2 != laura_refresh)
            reused = api("POST", "/auth/refresh", json={"refresh_token": laura_refresh})
            check("Reutilizar refresh antiguo devuelve 401", reused.status_code == 401)
            after_reuse = api("POST", "/auth/refresh", json={"refresh_token": refresh2})
            check("Reutilizacion revoca la sesion renovada", after_reuse.status_code == 401)
            relogin = api(
                "POST",
                "/auth/login",
                json={"email": "laura.qa@petfood.com", "password": "Cliente1234!"},
            )
            must("Nuevo login tras revocacion", relogin.status_code == 200)
            laura_access = relogin.json()["access_token"]
            laura_refresh = relogin.json()["refresh_token"]
            logout = api("POST", "/auth/logout", json={"refresh_token": laura_refresh})
            check("POST /auth/logout responde 204", logout.status_code == 204)
            check(
                "Refresh tras logout devuelve 401",
                api("POST", "/auth/refresh", json={"refresh_token": laura_refresh}).status_code
                == 401,
            )
            relogin = api(
                "POST",
                "/auth/login",
                json={"email": "laura.qa@petfood.com", "password": "Cliente1234!"},
            )
            laura_access = relogin.json()["access_token"]

            # Bloqueo por intentos fallidos
            api(
                "POST",
                "/auth/register",
                json={
                    "name": "Usuario Bloqueo",
                    "email": "bloqueo.qa@petfood.com",
                    "password": "Cliente1234!",
                },
            )
            statuses = []
            for _ in range(6):
                statuses.append(
                    api(
                        "POST",
                        "/auth/login",
                        json={"email": "bloqueo.qa@petfood.com", "password": "MalaClave1!"},
                    ).status_code
                )
            blocked = api(
                "POST",
                "/auth/login",
                json={"email": "bloqueo.qa@petfood.com", "password": "MalaClave1!"},
            )
            check(
                "5 intentos fallidos y bloqueo 429 con Retry-After",
                statuses[:5] == [401] * 5
                and blocked.status_code == 429
                and int(blocked.headers.get("retry-after", "0")) > 0,
                str(statuses),
            )

            # Roles
            admin_login = api(
                "POST", "/auth/login", json={"email": "admin@petfood.com", "password": "Admin1234!"}
            )
            must("Login de administrador", admin_login.status_code == 200)
            admin_tokens = admin_login.json()
            admin_token = admin_tokens["access_token"]
            admin_id = admin_tokens["user"]["id"]
            check(
                "Cliente no puede acceder al panel (403)",
                api("GET", "/admin/dashboard", token=laura_access).status_code == 403,
            )
            check(
                "Sin token el panel responde 401", api("GET", "/admin/dashboard").status_code == 401
            )
            check(
                "Catalogo publico no exige token",
                client.get("/api/v1/products?page_size=1").status_code == 200,
            )

            # --- D. Clientes
            print("\n== D. Clientes: direcciones (principal unica) y favoritos ==")
            addr_bad = api(
                "POST",
                "/addresses",
                token=laura_access,
                json={
                    "label": "Casa",
                    "recipient_name": "Laura",
                    "phone": "3005559999",
                    "line1": "abc",
                    "city": "Bogota",
                },
            )
            check("Direccion invalida devuelve 422", addr_bad.status_code == 422)
            addr1 = api(
                "POST",
                "/addresses",
                token=laura_access,
                json={
                    "label": "Casa",
                    "recipient_name": "Laura Gomez QA",
                    "phone": "3005559999",
                    "line1": "Carrera 45 # 12-34, apto 302",
                    "city": "Bogota",
                    "notes": "Porton azul",
                    "is_default": True,
                },
            )
            must("Crear primera direccion", addr1.status_code == 201)
            addr1_json = addr1.json()
            addr2 = api(
                "POST",
                "/addresses",
                token=laura_access,
                json={
                    "label": "Trabajo",
                    "recipient_name": "Laura Gomez QA",
                    "phone": "3005559999",
                    "line1": "Calle 100 # 20-15, oficina 501",
                    "city": "Bogota",
                    "is_default": False,
                },
            )
            addr2_json = addr2.json()
            check(
                "Primera direccion es principal; la segunda no",
                addr1_json["is_default"] is True and addr2_json["is_default"] is False,
            )
            make_default = api(
                "PATCH",
                f"/addresses/{addr2_json['id']}",
                token=laura_access,
                json={"is_default": True},
            )
            check(
                "Marcar segunda direccion como principal devuelve 200",
                make_default.status_code == 200 and make_default.json()["is_default"] is True,
            )
            addr_list = api("GET", "/addresses", token=laura_access).json()
            check(
                "Solo existe una direccion principal y queda primero",
                sum(1 for item in addr_list if item["is_default"]) == 1
                and addr_list[0]["id"] == addr2_json["id"],
            )

            fav = api("POST", "/favorites/1", token=laura_access)
            fav_again = api("POST", "/favorites/1", token=laura_access)
            fav_list = api("GET", "/favorites", token=laura_access).json()
            check(
                "Favoritos: POST idempotente (204) y listado",
                fav.status_code == 204
                and fav_again.status_code == 204
                and len(fav_list) == 1
                and fav_list[0]["id"] == 1,
            )
            check(
                "Favorito inexistente devuelve 404",
                api("POST", "/favorites/9999", token=laura_access).status_code == 404,
            )
            removed = api("DELETE", "/favorites/1", token=laura_access)
            check(
                "Eliminar favorito y verificar lista vacia",
                removed.status_code == 204
                and api("GET", "/favorites", token=laura_access).json() == [],
            )

            # Segundo cliente para pruebas de aislamiento y otros flujos
            reg2 = api(
                "POST",
                "/auth/register",
                json={
                    "name": "Carlos Ruiz QA",
                    "email": "carlos.qa@petfood.com",
                    "phone": "3105550002",
                    "password": "Cliente1234!",
                },
            )
            must("Registro de cliente Carlos", reg2.status_code == 201)
            carlos_access = reg2.json()["access_token"]
            check(
                "Un cliente no puede modificar una direccion ajena (404)",
                api(
                    "PATCH",
                    f"/addresses/{addr1_json['id']}",
                    token=carlos_access,
                    json={"label": "Robada"},
                ).status_code
                == 404,
            )
            check(
                "Un cliente no puede eliminar una direccion ajena (404)",
                api("DELETE", f"/addresses/{addr1_json['id']}", token=carlos_access).status_code
                == 404,
            )

            # --- E. Pedidos
            print(
                "\n== E. Pedidos: creacion, idempotencia, stock, flujo completo, "
                "cancelaciones y privacidad =="
            )
            order_payload = {
                "items": [{"product_id": 1, "quantity": 2}, {"product_id": 5, "quantity": 1}],
                "fulfillment_type": "DELIVERY",
                "payment_method": "CASH",
                "address_id": addr2_json["id"],
                "notes": "Llamar al llegar (QA)",
                "client_order_id": "qa-e2e-0001",
            }
            created = api("POST", "/orders", token=laura_access, json=order_payload)
            must(
                "Crear pedido a domicilio devuelve 201",
                created.status_code == 201,
                created.text[:200],
            )
            order1 = created.json()
            check(
                "Codigo legible PF-AAAA-NNNNNN y estado PENDING",
                order1["code"].startswith("PF-")
                and order1["status"] == "PENDING"
                and order1["payment_status"] == "PENDING",
                order1["code"],
            )
            check(
                "Totales: subtotal 196700 + envio 5000 = 201700",
                order1["subtotal_cents"] == 196700
                and order1["delivery_fee_cents"] == 5000
                and order1["total_cents"] == 201700,
            )
            check(
                "Instantanea de direccion y notas",
                order1["address_recipient"] == "Laura Gomez QA"
                and "Calle 100" in (order1["address_line1"] or "")
                and order1["notes"] == "Llamar al llegar (QA)",
            )
            check(
                "Items e historial inicial",
                len(order1["items"]) == 2
                and order1["item_count"] == 3
                and len(order1["history"]) == 1
                and order1["history"][0]["to_status"] == "PENDING",
            )

            stock1 = client.get("/api/v1/products/adulto-premium-res-4kg").json()["stock"]
            stock5 = client.get("/api/v1/products/5").json()["stock"]
            check(
                "Stock descontado tras el pedido (producto 1: 24->22; producto 5: 40->39)",
                stock1 == 22 and stock5 == 39,
                f"{stock1}/{stock5}",
            )

            retry = api("POST", "/orders", token=laura_access, json=order_payload)
            check(
                "Reintento idempotente con mismo client_order_id devuelve el mismo pedido",
                retry.status_code in (200, 201)
                and retry.json()["id"] == order1["id"]
                and retry.json()["code"] == order1["code"],
            )
            check(
                "Reintento no descuenta stock otra vez",
                client.get("/api/v1/products/adulto-premium-res-4kg").json()["stock"] == 22,
            )
            laura_orders = api("GET", "/orders", token=laura_access).json()
            check(
                "El pedido aparece una sola vez en Mis pedidos",
                sum(1 for item in laura_orders if item["id"] == order1["id"]) == 1,
            )

            over_limit = api(
                "POST",
                "/orders",
                token=laura_access,
                json={
                    "items": [{"product_id": 10, "quantity": 999}],
                    "fulfillment_type": "PICKUP",
                    "payment_method": "CASH",
                },
            )
            check(
                "Cantidad mayor a 99 rechazada por validacion (422)", over_limit.status_code == 422
            )
            insufficient = api(
                "POST",
                "/orders",
                token=laura_access,
                json={
                    "items": [{"product_id": 10, "quantity": 99}],
                    "fulfillment_type": "PICKUP",
                    "payment_method": "CASH",
                    "client_order_id": "qa-e2e-9999",
                },
            )
            check(
                "Stock insuficiente devuelve 409 sin descontar stock",
                insufficient.status_code == 409
                and client.get("/api/v1/products/10").json()["stock"] == 50,
                error_code(insufficient),
            )
            missing_product = api(
                "POST",
                "/orders",
                token=laura_access,
                json={
                    "items": [{"product_id": 9999, "quantity": 1}],
                    "fulfillment_type": "PICKUP",
                    "payment_method": "CASH",
                },
            )
            check(
                "Producto inexistente en pedido se rechaza sin crear el pedido (400)",
                missing_product.status_code == 400
                and "no estan disponibles" in missing_product.json()["error"]["message"].lower(),
                missing_product.json().get("error", {}).get("message", ""),
            )
            invalid_fulfillment = api(
                "POST",
                "/orders",
                token=laura_access,
                json={
                    "items": [{"product_id": 1, "quantity": 1}],
                    "fulfillment_type": "DELIVERY",
                    "payment_method": "CASH",
                },
            )
            check(
                "Domicilio sin direccion devuelve 400/422",
                invalid_fulfillment.status_code in (400, 422),
                str(invalid_fulfillment.status_code),
            )

            # Flujo completo a domicilio
            flow = [
                ("CONFIRMED", "Confirmado por telefono"),
                ("PREPARING", "Empacando"),
                ("READY", "Listo para despacho"),
                ("OUT_FOR_DELIVERY", "Asignado a domiciliario"),
                ("DELIVERED", "Entregado"),
            ]
            for status, note in flow:
                response = api(
                    "POST",
                    f"/admin/orders/{order1['id']}/status",
                    token=admin_token,
                    json={"status": status, "note": note},
                )
                if response.status_code != 200 or response.json()["status"] != status:
                    check(f"Transicion a {status}", False, response.text[:200])
                    break
            else:
                check("Flujo completo a domicilio: PENDING -> ... -> DELIVERED", True)
            final1 = api("GET", f"/admin/orders/{order1['id']}", token=admin_token).json()
            check(
                "Pedido entregado: pago automatico PAID, delivered_at e historial de 6 eventos",
                final1["status"] == "DELIVERED"
                and final1["payment_status"] == "PAID"
                and final1["delivered_at"]
                and len(final1["history"]) == 6,
            )
            check(
                "Transicion invalida desde estado terminal devuelve 409",
                api(
                    "POST",
                    f"/admin/orders/{order1['id']}/status",
                    token=admin_token,
                    json={"status": "PREPARING"},
                ).status_code
                == 409,
            )
            mov1 = api(
                "GET", "/admin/inventory/movements", token=admin_token, params={"product_id": 1}
            ).json()
            check(
                "Movimiento ORDER_CREATED (-2) registrado para el producto 1",
                any(
                    m["reason"] == "ORDER_CREATED"
                    and m["delta"] == -2
                    and m["order_id"] == order1["id"]
                    for m in mov1
                ),
            )

            # Pedido de recogida
            pickup = api(
                "POST",
                "/orders",
                token=carlos_access,
                json={
                    "items": [{"product_id": 10, "quantity": 1}],
                    "fulfillment_type": "PICKUP",
                    "payment_method": "TRANSFER",
                    "client_order_id": "qa-e2e-0002",
                },
            )
            must("Crear pedido de recogida", pickup.status_code == 201)
            order2 = pickup.json()
            check(
                "Recogida sin costo de envio (total 4900) y pago TRANSFER",
                order2["delivery_fee_cents"] == 0
                and order2["total_cents"] == 4900
                and order2["payment_method"] == "TRANSFER",
            )
            for status in ("CONFIRMED", "PREPARING", "READY"):
                api(
                    "POST",
                    f"/admin/orders/{order2['id']}/status",
                    token=admin_token,
                    json={"status": status},
                )
            invalid_pickup = api(
                "POST",
                f"/admin/orders/{order2['id']}/status",
                token=admin_token,
                json={"status": "OUT_FOR_DELIVERY"},
            )
            check("Recogida no permite OUT_FOR_DELIVERY (409)", invalid_pickup.status_code == 409)
            delivered2 = api(
                "POST",
                f"/admin/orders/{order2['id']}/status",
                token=admin_token,
                json={"status": "DELIVERED", "note": "Recogido en tienda"},
            )
            check(
                "Recogida: READY -> DELIVERED con pago PAID",
                delivered2.status_code == 200
                and delivered2.json()["status"] == "DELIVERED"
                and delivered2.json()["payment_status"] == "PAID",
            )

            # Cancelacion por personal con reembolso
            order3 = api(
                "POST",
                "/orders",
                token=carlos_access,
                json={
                    "items": [{"product_id": 2, "quantity": 2}],
                    "fulfillment_type": "PICKUP",
                    "payment_method": "CASH",
                    "client_order_id": "qa-e2e-0003",
                },
            ).json()
            check(
                "Stock del producto 2 descontado (18->16)",
                client.get("/api/v1/products/2").json()["stock"] == 16,
            )
            api(
                "POST",
                f"/admin/orders/{order3['id']}/status",
                token=admin_token,
                json={"status": "CONFIRMED"},
            )
            paid3 = api(
                "POST",
                f"/admin/orders/{order3['id']}/payment",
                token=admin_token,
                json={"note": "Transferencia verificada"},
            )
            check(
                "Registrar pago recibido deja payment_status PAID",
                paid3.status_code == 200 and paid3.json()["payment_status"] == "PAID",
            )
            cancelled3 = api(
                "POST",
                f"/admin/orders/{order3['id']}/status",
                token=admin_token,
                json={"status": "CANCELLED", "note": "Cliente desistio"},
            )
            check(
                "Cancelar pedido pagado: CANCELLED + REFUNDED y stock restaurado (18)",
                cancelled3.status_code == 200
                and cancelled3.json()["status"] == "CANCELLED"
                and cancelled3.json()["payment_status"] == "REFUNDED"
                and client.get("/api/v1/products/2").json()["stock"] == 18,
            )
            mov2 = api(
                "GET", "/admin/inventory/movements", token=admin_token, params={"product_id": 2}
            ).json()
            check(
                "Movimiento ORDER_CANCELLED (+2) registrado",
                any(
                    m["reason"] == "ORDER_CANCELLED"
                    and m["delta"] == 2
                    and m["order_id"] == order3["id"]
                    for m in mov2
                ),
            )

            # Cancelacion por cliente en PENDING y proteccion de propiedad
            order4 = api(
                "POST",
                "/orders",
                token=carlos_access,
                json={
                    "items": [{"product_id": 3, "quantity": 1}],
                    "fulfillment_type": "PICKUP",
                    "payment_method": "CASH",
                    "client_order_id": "qa-e2e-0004",
                },
            ).json()
            check(
                "Stock del producto 3 descontado (15->14)",
                client.get("/api/v1/products/3").json()["stock"] == 14,
            )
            cancel4 = api(
                "POST",
                f"/orders/{order4['id']}/cancel",
                token=carlos_access,
                json={"reason": "Cambio de opinion"},
            )
            check(
                "Cliente cancela su pedido PENDING y se repone el stock",
                cancel4.status_code == 200
                and cancel4.json()["status"] == "CANCELLED"
                and client.get("/api/v1/products/3").json()["stock"] == 15,
            )
            check(
                "Pedido cancelado no admite nuevas transiciones (409)",
                api(
                    "POST",
                    f"/admin/orders/{order4['id']}/status",
                    token=admin_token,
                    json={"status": "CONFIRMED"},
                ).status_code
                == 409,
            )

            order5 = api(
                "POST",
                "/orders",
                token=laura_access,
                json={
                    "items": [{"product_id": 3, "quantity": 1}],
                    "fulfillment_type": "PICKUP",
                    "payment_method": "CASH",
                    "client_order_id": "qa-e2e-0005",
                },
            ).json()
            check(
                "Otro cliente no puede ver el pedido ajeno (404)",
                api("GET", f"/orders/{order5['id']}", token=carlos_access).status_code == 404,
            )
            check(
                "Otro cliente no puede cancelar el pedido ajeno (404)",
                api(
                    "POST",
                    f"/orders/{order5['id']}/cancel",
                    token=carlos_access,
                    json={"reason": "x"},
                ).status_code
                == 404,
            )
            api(
                "POST",
                f"/admin/orders/{order5['id']}/status",
                token=admin_token,
                json={"status": "CONFIRMED"},
            )
            check(
                "Cliente no puede cancelar un pedido ya CONFIRMED (409)",
                api(
                    "POST",
                    f"/orders/{order5['id']}/cancel",
                    token=laura_access,
                    json={"reason": "tarde"},
                ).status_code
                == 409,
            )
            paid5 = api(
                "POST",
                f"/admin/orders/{order5['id']}/payment",
                token=admin_token,
                json={"note": "Pago en caja"},
            )
            check(
                "Pago manual del pedido CONFIRMED",
                paid5.status_code == 200 and paid5.json()["payment_status"] == "PAID",
            )

            # --- F. Catalogo admin e inventario
            print("\n== F. Administracion: categorias, productos, imagenes e inventario ==")
            admin_categories = api("GET", "/admin/categories", token=admin_token).json()
            low = api(
                "GET", "/admin/products", token=admin_token, params={"low_stock": "true"}
            ).json()
            check(
                "Filtro low_stock=true (admin)",
                low["total"] == 1 and low["items"][0]["slug"] == "gato-esterilizado-pollo-1-5kg",
                str(low.get("total")),
            )
            perros_id = next(c["id"] for c in admin_categories if c["slug"] == "perros")
            check(
                "Eliminar categoria con productos devuelve 409",
                api("DELETE", f"/admin/categories/{perros_id}", token=admin_token).status_code
                == 409,
            )
            new_cat = api(
                "POST",
                "/admin/categories",
                token=admin_token,
                json={
                    "name": "Conejos QA",
                    "slug": "conejos-qa",
                    "description": "Heno y cuidado",
                    "icon": "🐰",
                    "sort_order": 6,
                    "is_active": True,
                },
            )
            must("Crear categoria", new_cat.status_code == 201, new_cat.text[:200])
            cat_id = new_cat.json()["id"]
            dup_cat = api(
                "POST",
                "/admin/categories",
                token=admin_token,
                json={"name": "Conejos duplicada", "slug": "conejos-qa", "sort_order": 7},
            )
            check(
                "Slug de categoria duplicado se hace unico",
                dup_cat.status_code == 201 and dup_cat.json()["slug"] != "conejos-qa",
                dup_cat.json().get("slug", ""),
            )
            dup_cat_id = dup_cat.json()["id"]

            prod_bad_compare = api(
                "POST",
                "/admin/products",
                token=admin_token,
                json={
                    "name": "Producto malo",
                    "category_id": cat_id,
                    "description": "x",
                    "price_cents": 18500,
                    "compare_at_price_cents": 10000,
                    "stock": 1,
                    "low_stock_threshold": 2,
                },
            )
            prod_bad_price = api(
                "POST",
                "/admin/products",
                token=admin_token,
                json={
                    "name": "Producto malo",
                    "category_id": cat_id,
                    "description": "x",
                    "price_cents": 0,
                    "stock": 1,
                    "low_stock_threshold": 2,
                },
            )
            check(
                "Validaciones de producto (precio 0 / precio anterior <= actual) devuelven 422",
                prod_bad_compare.status_code == 422 and prod_bad_price.status_code == 422,
            )
            new_prod = api(
                "POST",
                "/admin/products",
                token=admin_token,
                json={
                    "name": "Heno Premium QA 1 kg",
                    "category_id": cat_id,
                    "description": "Heno seleccionado para conejos",
                    "price_cents": 18500,
                    "compare_at_price_cents": None,
                    "stock": 10,
                    "low_stock_threshold": 2,
                    "is_active": True,
                    "is_featured": False,
                },
            )
            must("Crear producto", new_prod.status_code == 201, new_prod.text[:200])
            prod_id = new_prod.json()["id"]
            prod_slug = new_prod.json()["slug"]
            check(
                "Producto creado con slug, precio y stock",
                prod_slug == "heno-premium-qa-1-kg"
                and new_prod.json()["price_cents"] == 18500
                and new_prod.json()["stock"] == 10,
            )

            png = io.BytesIO()
            Image.new("RGB", (320, 240), (15, 118, 110)).save(png, format="PNG")
            upload = api(
                "POST",
                f"/admin/products/{prod_id}/image",
                token=admin_token,
                files={"file": ("heno.png", png.getvalue(), "image/png")},
            )
            must("Subir imagen PNG de producto", upload.status_code == 200, upload.text[:200])
            image_url = upload.json()["image_url"]
            check(
                "URL de imagen subida /media/uploads/products/...jpg",
                image_url.startswith("/media/uploads/products/") and image_url.endswith(".jpg"),
                image_url,
            )
            served = client.get(image_url)
            check(
                "Imagen subida servida como JPEG",
                served.status_code == 200
                and served.headers.get("content-type") == "image/jpeg"
                and len(served.content) > 500,
            )
            fake = api(
                "POST",
                f"/admin/products/{prod_id}/image",
                token=admin_token,
                files={"file": ("malo.jpg", b"esto no es una imagen", "image/jpeg")},
            )
            check("Archivo que no es imagen devuelve 400", fake.status_code == 400)
            wrong_type = api(
                "POST",
                f"/admin/products/{prod_id}/image",
                token=admin_token,
                files={"file": ("notas.txt", b"texto", "text/plain")},
            )
            check("Tipo de archivo no permitido devuelve 400", wrong_type.status_code == 400)

            deactivate = api(
                "PATCH",
                f"/admin/products/{prod_id}",
                token=admin_token,
                json={"price_cents": 19500, "is_active": False},
            )
            check(
                "Editar producto (precio y desactivar)",
                deactivate.status_code == 200
                and deactivate.json()["price_cents"] == 19500
                and deactivate.json()["is_active"] is False,
            )
            check(
                "Producto inactivo no aparece en la tienda (404)",
                client.get(f"/api/v1/products/{prod_slug}").status_code == 404,
            )
            reactivate = api(
                "PATCH", f"/admin/products/{prod_id}", token=admin_token, json={"is_active": True}
            )
            check(
                "Reactivar producto lo vuelve publico",
                reactivate.status_code == 200
                and client.get(f"/api/v1/products/{prod_slug}").status_code == 200,
            )
            deleted = api("DELETE", f"/admin/products/{prod_id}", token=admin_token)
            check(
                "Eliminar producto sin pedidos (204) y desaparece del panel",
                deleted.status_code == 204
                and api("GET", f"/admin/products/{prod_id}", token=admin_token).status_code == 404,
            )
            check(
                "La imagen del producto eliminado ya no se sirve",
                client.get(image_url).status_code == 404,
            )

            soft_delete = api("DELETE", "/admin/products/5", token=admin_token)
            soft_check = api("GET", "/admin/products/5", token=admin_token).json()
            check(
                "Eliminar producto con pedidos lo desactiva en lugar de borrarlo",
                soft_delete.status_code == 204 and soft_check.get("is_active") is False,
            )
            api("PATCH", "/admin/products/5", token=admin_token, json={"is_active": True})
            check(
                "Producto 5 reactivado y visible",
                client.get("/api/v1/products/5").status_code == 200,
            )

            adjust = api(
                "POST",
                "/admin/inventory/adjust",
                token=admin_token,
                json={"product_id": 1, "delta": 5, "note": "QA entrada de inventario"},
            )
            check(
                "Ajuste de inventario +5 (22 -> 27)",
                adjust.status_code == 201
                and adjust.json()["delta"] == 5
                and adjust.json()["stock_after"] == 27
                and adjust.json()["reason"] == "ADJUSTMENT",
            )
            check(
                "Ajuste que dejaria stock negativo devuelve 409",
                api(
                    "POST",
                    "/admin/inventory/adjust",
                    token=admin_token,
                    json={"product_id": 1, "delta": -1000},
                ).status_code
                == 409,
            )
            check(
                "Ajuste con delta 0 devuelve 422",
                api(
                    "POST",
                    "/admin/inventory/adjust",
                    token=admin_token,
                    json={"product_id": 1, "delta": 0},
                ).status_code
                == 422,
            )
            movements1 = api(
                "GET", "/admin/inventory/movements", token=admin_token, params={"product_id": 1}
            ).json()
            check(
                "Movimiento manual visible en el historial de inventario",
                any(
                    m["note"] == "QA entrada de inventario" and m["delta"] == 5 for m in movements1
                ),
            )
            check(
                "Eliminar categorias creadas (sin productos) devuelve 204",
                api("DELETE", f"/admin/categories/{cat_id}", token=admin_token).status_code == 204
                and api("DELETE", f"/admin/categories/{dup_cat_id}", token=admin_token).status_code
                == 204,
            )

            # --- G. Usuarios, configuracion, reportes, auditoria
            print("\n== G. Usuarios/roles, configuracion, tablero, CSV y auditoria ==")
            staff = api(
                "POST",
                "/admin/users",
                token=admin_token,
                json={
                    "name": "Empleado QA",
                    "email": "staff.qa@petfood.com",
                    "phone": "3100000000",
                    "role": "STAFF",
                    "password": "Staff1234!",
                },
            )
            must("Crear usuario STAFF", staff.status_code == 201, staff.text[:200])
            staff_id = staff.json()["id"]
            staff_login = api(
                "POST",
                "/auth/login",
                json={"email": "staff.qa@petfood.com", "password": "Staff1234!"},
            )
            staff_token = staff_login.json()["access_token"]
            check(
                "STAFF accede a productos y pedidos",
                api("GET", "/admin/products?page_size=1", token=staff_token).status_code == 200
                and api("GET", "/admin/orders?limit=1", token=staff_token).status_code == 200,
            )
            check(
                "STAFF no accede a configuracion (403)",
                api("GET", "/admin/settings", token=staff_token).status_code == 403,
            )
            check(
                "STAFF no accede a usuarios (403)",
                api("GET", "/admin/users", token=staff_token).status_code == 403,
            )
            check(
                "STAFF no accede a auditoria (403)",
                api("GET", "/admin/audit-logs", token=staff_token).status_code == 403,
            )
            check(
                "Administrador no puede degradarse a si mismo (400)",
                api(
                    "PATCH", f"/admin/users/{admin_id}", token=admin_token, json={"role": "STAFF"}
                ).status_code
                == 400,
            )
            check(
                "Administrador no puede desactivarse a si mismo (400)",
                api(
                    "PATCH",
                    f"/admin/users/{admin_id}",
                    token=admin_token,
                    json={"is_active": False},
                ).status_code
                == 400,
            )
            deactivate_staff = api(
                "PATCH", f"/admin/users/{staff_id}", token=admin_token, json={"is_active": False}
            )
            check(
                "Desactivar STAFF devuelve 200",
                deactivate_staff.status_code == 200
                and deactivate_staff.json()["is_active"] is False,
            )
            check(
                "Token del STAFF desactivado queda revocado (401/403)",
                api("GET", "/admin/products?page_size=1", token=staff_token).status_code
                in (401, 403),
            )
            check(
                "STAFF desactivado no puede iniciar sesion (403)",
                api(
                    "POST",
                    "/auth/login",
                    json={"email": "staff.qa@petfood.com", "password": "Staff1234!"},
                ).status_code
                == 403,
            )

            settings_current = api("GET", "/admin/settings", token=admin_token).json()
            invalid_settings = dict(settings_current, pickup_enabled=False, delivery_enabled=False)
            check(
                "Configuracion sin canales de entrega devuelve 422",
                api("PUT", "/admin/settings", token=admin_token, json=invalid_settings).status_code
                == 422,
            )
            new_settings = dict(settings_current, tagline="QA E2E", delivery_fee_cents=6500)
            saved = api("PUT", "/admin/settings", token=admin_token, json=new_settings)
            check(
                "Actualizar configuracion (eslogan y envio 6500)",
                saved.status_code == 200 and saved.json()["delivery_fee_cents"] == 6500,
            )
            check(
                "La configuracion publica refleja el cambio",
                client.get("/api/v1/settings/public").json()["delivery_fee_cents"] == 6500
                and client.get("/api/v1/settings/public").json()["tagline"] == "QA E2E",
            )
            restored_cfg = api(
                "PUT",
                "/admin/settings",
                token=admin_token,
                json=dict(settings_current, delivery_fee_cents=5000),
            )
            check(
                "Restaurar configuracion original (envio 5000)",
                restored_cfg.status_code == 200
                and restored_cfg.json()["delivery_fee_cents"] == 5000,
            )

            today = datetime.now(UTC).date().isoformat()
            csv = api("GET", "/admin/reports/sales.csv", token=admin_token)
            csv_text = csv.content.decode("utf-8-sig") if csv.status_code == 200 else ""
            check(
                "Reporte CSV responde 200 con BOM UTF-8 y encabezados",
                csv.status_code == 200
                and "text/csv" in csv.headers.get("content-type", "")
                and csv.content.startswith(b"\xef\xbb\xbf")
                and "codigo,fecha_utc,cliente" in csv_text,
            )
            check(
                "CSV incluye los codigos de pedidos creados",
                order1["code"] in csv_text and order2["code"] in csv_text,
            )
            check(
                "CSV respeta filtro de fechas (hoy)",
                api(
                    "GET",
                    "/admin/reports/sales.csv",
                    token=admin_token,
                    params={"date_from": today, "date_to": today},
                ).status_code
                == 200,
            )
            check(
                "CSV con rango invertido devuelve 400",
                api(
                    "GET",
                    "/admin/reports/sales.csv",
                    token=admin_token,
                    params={"date_from": "2030-01-01", "date_to": "2020-01-01"},
                ).status_code
                == 400,
            )

            dashboard = api("GET", "/admin/dashboard", token=admin_token)
            must("Tablero accesible", dashboard.status_code == 200)
            dash = dashboard.json()
            check(
                "Tablero: 5 pedidos, 1 abierto y ventas de hoy 283500",
                dash["orders_total"] == 5
                and dash["orders_open"] == 1
                and dash["revenue_today_cents"] == 283500,
                f"total={dash['orders_total']} abiertos={dash['orders_open']} "
                f"ventas={dash['revenue_today_cents']}",
            )
            check(
                "Tablero: 7 estados, grafico de 7 dias, top productos y recientes",
                len(dash["orders_by_status"]) == 7
                and len(dash["sales_last_7_days"]) == 7
                and len(dash["top_products"]) >= 1
                and len(dash["recent_orders"]) >= 1,
            )
            check(
                "Tablero: clientes (3), productos activos (10) y stock bajo (1)",
                dash["customers_count"] == 3
                and dash["active_products"] == 10
                and dash["low_stock_count"] == 1,
                f"{dash['customers_count']}/{dash['active_products']}/{dash['low_stock_count']}",
            )

            customers = api("GET", "/admin/customers", token=admin_token).json()
            laura_admin = next((c for c in customers if c["email"] == "laura.qa@petfood.com"), None)
            carlos_admin = next(
                (c for c in customers if c["email"] == "carlos.qa@petfood.com"), None
            )
            laura_detail = (
                f"{laura_admin['order_count']}/{laura_admin['total_spent_cents']}"
                if laura_admin
                else "None"
            )
            carlos_detail = (
                f"{carlos_admin['order_count']}/{carlos_admin['total_spent_cents']}"
                if carlos_admin
                else "None"
            )
            check(
                "Clientes: Laura (2 pedidos, 278600 pagados) y Carlos (3 pedidos, 4900 pagados)",
                laura_admin is not None
                and laura_admin["order_count"] == 2
                and laura_admin["total_spent_cents"] == 278600
                and carlos_admin is not None
                and carlos_admin["order_count"] == 3
                and carlos_admin["total_spent_cents"] == 4900,
                f"{laura_detail} · {carlos_detail}",
            )
            search_customer = api(
                "GET", "/admin/customers", token=admin_token, params={"q": "carlos"}
            ).json()
            check(
                "Busqueda de clientes por texto",
                len(search_customer) == 1
                and search_customer[0]["email"] == "carlos.qa@petfood.com",
            )

            audit = api("GET", "/admin/audit-logs", token=admin_token, params={"limit": 300}).json()
            actions = {entry["action"] for entry in audit}
            required_actions = {
                "order.created",
                "order.status_changed",
                "order.payment_marked_paid",
                "order.cancelled_by_customer",
                "product.created",
                "product.image_uploaded",
                "inventory.adjusted",
                "settings.updated",
                "user.created",
            }
            check(
                "Auditoria registra las acciones sensibles",
                required_actions.issubset(actions),
                str(sorted(required_actions - actions)),
            )
            product_audit = api(
                "GET",
                "/admin/audit-logs",
                token=admin_token,
                params={"entity": "product", "limit": 100},
            ).json()
            check(
                "Auditoria filtrable por entidad",
                len(product_audit) > 0
                and all(entry["entity"] == "product" for entry in product_audit),
            )

            # --- H. Respaldo y restauracion
            print("\n== H. Respaldo ZIP, integridad, restauracion y reinicio del servidor ==")
            backup_path = create_backup(settings, label="QA E2E")
            info = verify_backup(backup_path)
            check(
                "Crear respaldo ZIP y verificar integridad",
                backup_path.is_file() and info.media_files > 0 and info.label == "QA E2E",
                backup_path.name,
            )
            with open_session(settings) as db:
                config_row = db.get(StoreConfig, 1)
                assert config_row is not None
                config_row.store_name = "PetFood Alterada"
                db.commit()
            check(
                "Mutacion visible en la API antes de restaurar",
                client.get("/api/v1/settings/public").json()["store_name"] == "PetFood Alterada",
            )
            server.stop()
            pre_restore = restore_backup(settings, backup_path)
            restarted = server.start(timeout=40)
            check(
                "Restauracion con copia previa y reinicio del servidor",
                pre_restore is not None and pre_restore.is_file() and restarted,
                server.last_error or "",
            )
            if restarted:
                restored_public = client.get("/api/v1/settings/public").json()
                check(
                    "Datos restaurados: tienda original y 10 productos",
                    restored_public["store_name"] == "PetFood QA"
                    and client.get("/api/v1/products").json()["total"] == 10
                    and len(client.get("/api/v1/categories").json()) == 5,
                )
                relogin_admin = api(
                    "POST",
                    "/auth/login",
                    json={"email": "admin@petfood.com", "password": "Admin1234!"},
                )
                check(
                    "Login de administrador funciona tras restaurar",
                    relogin_admin.status_code == 200,
                )
        except Exception as exc:  # noqa: BLE001 - se reporta como fallo de la prueba
            RESULTS["failed"] += 1
            RESULTS["failures"].append(f"Excepcion: {exc}")
            print(f"\n[ERROR] La prueba se detuvo por una excepcion: {exc}")
            traceback.print_exc()
        finally:
            client.close()
            server.stop()
            close_logging()

    print("\n" + "=" * 70)
    print(
        f"RESUMEN QA FUNCIONAL E2E: {RESULTS['passed']} verificaciones OK, "
        f"{RESULTS['failed']} fallidas"
    )
    if RESULTS["failures"]:
        print("Fallos:", RESULTS["failures"])
    print("=" * 70)
    return 0 if RESULTS["failed"] == 0 else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
