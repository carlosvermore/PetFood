"""Pruebas de carga con Locust para la API de PetFood.

Uso:
    uv run locust -f qa/locustfile.py --headless -u 20 -r 5 -t 30s \
        --host http://127.0.0.1:8000 --html qa/locust-report.html --csv qa/locust
"""

from __future__ import annotations

import uuid

from locust import HttpUser, between, task


class CatalogUser(HttpUser):
    """Cliente que navega el catálogo público (la mayoría del tráfico real)."""

    weight = 4
    wait_time = between(1, 3)

    def on_start(self) -> None:
        self.product_slugs: list[str] = []
        response = self.client.get("/api/v1/products?page_size=20", name="/api/v1/products")
        if response.status_code == 200:
            self.product_slugs = [item["slug"] for item in response.json().get("items", [])]

    @task(4)
    def list_products(self) -> None:
        self.client.get("/api/v1/products?page=1&page_size=12", name="/api/v1/products?page")

    @task(3)
    def search_products(self) -> None:
        self.client.get("/api/v1/products?q=alimento&page_size=10", name="/api/v1/products?q")

    @task(2)
    def browse_category(self) -> None:
        response = self.client.get("/api/v1/categories", name="/api/v1/categories")
        if response.status_code == 200 and response.json():
            slug = response.json()[0]["slug"]
            self.client.get(f"/api/v1/products?category={slug}", name="/api/v1/products?category")

    @task(3)
    def view_product(self) -> None:
        if not self.product_slugs:
            return
        slug = self.product_slugs[uuid.uuid4().int % len(self.product_slugs)]
        self.client.get(f"/api/v1/products/{slug}", name="/api/v1/products/{slug}")

    @task(1)
    def store_settings(self) -> None:
        self.client.get("/api/v1/settings/public", name="/api/v1/settings/public")

    @task(1)
    def health(self) -> None:
        self.client.get("/api/v1/health", name="/api/v1/health")


class BuyerUser(HttpUser):
    """Cliente que se registra, hace un pedido de recogida y consulta su historial."""

    weight = 1
    wait_time = between(2, 4)

    def on_start(self) -> None:
        suffix = uuid.uuid4().hex[:10]
        self.email = f"carga-{suffix}@petfood.com"
        self.headers: dict[str, str] = {}
        with self.client.post(
            "/api/v1/auth/register",
            json={
                "name": "Cliente Carga",
                "email": self.email,
                "phone": "3000000000",
                "password": "Carga1234!",
            },
            name="/api/v1/auth/register",
            catch_response=True,
        ) as response:
            if response.status_code == 201:
                self.headers = {"Authorization": f"Bearer {response.json()['access_token']}"}
                response.success()
            else:
                response.failure(f"Registro falló con {response.status_code}")

    @task(3)
    def create_pickup_order(self) -> None:
        if not self.headers:
            return
        with self.client.post(
            "/api/v1/orders",
            json={
                "items": [{"product_id": 10, "quantity": 1}],
                "fulfillment_type": "PICKUP",
                "payment_method": "CASH",
                "client_order_id": f"locust-{uuid.uuid4().hex[:16]}",
            },
            headers=self.headers,
            name="/api/v1/orders",
            catch_response=True,
        ) as response:
            if response.status_code == 201:
                response.success()
            elif response.status_code == 409:
                # Stock agotado por la demanda de la prueba: respuesta de negocio válida
                response.success()
            else:
                response.failure(f"Pedido falló con {response.status_code}: {response.text[:120]}")

    @task(2)
    def list_my_orders(self) -> None:
        if self.headers:
            self.client.get("/api/v1/orders", headers=self.headers, name="/api/v1/orders (GET)")

    @task(1)
    def favorites_roundtrip(self) -> None:
        if not self.headers:
            return
        self.client.post(
            "/api/v1/favorites/10", headers=self.headers, name="/api/v1/favorites/{id}"
        )
        self.client.get("/api/v1/favorites", headers=self.headers, name="/api/v1/favorites")
        self.client.delete(
            "/api/v1/favorites/10", headers=self.headers, name="/api/v1/favorites/{id}"
        )
