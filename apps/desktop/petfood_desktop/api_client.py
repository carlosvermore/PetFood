"""Cliente HTTP de la aplicación de escritorio contra la API local."""

from __future__ import annotations

import contextlib
import mimetypes
import re
from pathlib import Path
from typing import Any

import httpx

DISPOSITION_PATTERN = re.compile(r'filename="?([^";]+)"?', re.IGNORECASE)


class ApiClientError(Exception):
    """Error normalizado de la API con mensaje en español y errores por campo."""

    def __init__(
        self,
        status: int,
        code: str,
        message: str,
        details: Any = None,
        field_errors: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.details = details
        self.field_errors = field_errors or {}


def _error_from_response(response: httpx.Response) -> ApiClientError:
    payload: Any = None
    try:
        payload = response.json()
    except ValueError:
        payload = None
    envelope = payload.get("error") if isinstance(payload, dict) else None
    message = "Error inesperado del servidor"
    code = "http_error"
    details: Any = None
    field_errors: dict[str, str] = {}
    if isinstance(envelope, dict):
        code = str(envelope.get("code") or code)
        message = str(envelope.get("message") or message)
        details = envelope.get("details")
        if isinstance(details, list):
            for item in details:
                if isinstance(item, dict):
                    field = item.get("field")
                    text = item.get("message")
                    if isinstance(field, str) and isinstance(text, str):
                        field_errors[field] = text
    elif response.status_code >= 500:
        message = "El servidor local presentó un error interno."
    return ApiClientError(response.status_code, code, message, details, field_errors)


class DesktopApi:
    """Envoltorio síncrono de httpx con manejo de tokens y reintento tras 401."""

    def __init__(
        self,
        base_url: str,
        *,
        timeout: float = 20.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self._http = httpx.Client(
            base_url=f"{self.base_url}/api/v1",
            timeout=timeout,
            transport=transport,
        )
        self._access_token: str | None = None
        self._refresh_token: str | None = None
        self.user: dict[str, Any] | None = None

    # -- ciclo de vida -----------------------------------------------------
    def close(self) -> None:
        with contextlib.suppress(RuntimeError):  # pragma: no cover
            self._http.close()

    @property
    def is_authenticated(self) -> bool:
        return bool(self._access_token and self.user)

    @property
    def is_admin(self) -> bool:
        return bool(self.user and self.user.get("role") == "ADMIN")

    def clear_session(self) -> None:
        self._access_token = None
        self._refresh_token = None
        self.user = None

    def _store_tokens(self, pair: dict[str, Any]) -> None:
        self._access_token = str(pair.get("access_token") or "")
        self._refresh_token = str(pair.get("refresh_token") or "")
        user = pair.get("user")
        self.user = user if isinstance(user, dict) else None

    # -- autenticación -----------------------------------------------------
    def login(self, email: str, password: str) -> dict[str, Any]:
        pair = self._request(
            "POST",
            "/auth/login",
            json_body={"email": email.strip(), "password": password},
            auth=False,
        )
        self._store_tokens(pair)
        return self.user or {}

    def refresh(self) -> bool:
        if not self._refresh_token:
            return False
        try:
            response = self._http.post("/auth/refresh", json={"refresh_token": self._refresh_token})
        except httpx.HTTPError:
            return False
        if not response.is_success:
            self.clear_session()
            return False
        self._store_tokens(response.json())
        return True

    def logout(self) -> None:
        token = self._refresh_token
        try:
            if token:
                self._request(
                    "POST", "/auth/logout", json_body={"refresh_token": token}, auth=False
                )
        except ApiClientError:
            pass
        finally:
            self.clear_session()

    # -- peticiones --------------------------------------------------------
    def _headers(self, auth: bool) -> dict[str, str]:
        if auth and self._access_token:
            return {"Authorization": f"Bearer {self._access_token}"}
        return {}

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: Any = None,
        files: dict[str, Any] | None = None,
        auth: bool = True,
        retry: bool = True,
    ) -> Any:
        clean_params = (
            {key: value for key, value in params.items() if value is not None} if params else None
        )
        try:
            response = self._http.request(
                method,
                path,
                params=clean_params,
                json=json_body,
                files=files,
                headers=self._headers(auth),
            )
        except httpx.HTTPError as exc:
            raise ApiClientError(
                0,
                "network_error",
                "No se pudo conectar con el servidor local de PetFood. "
                "Verifica que el servidor esté iniciado en la pestaña Servidor.",
            ) from exc

        if response.status_code == 401 and auth and not path.startswith("/auth/login"):
            if retry and self._refresh_token and self.refresh():
                return self._request(
                    method,
                    path,
                    params=params,
                    json_body=json_body,
                    files=files,
                    auth=auth,
                    retry=False,
                )
            self.clear_session()

        if not response.is_success:
            raise _error_from_response(response)
        if response.status_code == 204 or not response.content:
            return None
        content_type = response.headers.get("content-type", "")
        if "application/json" in content_type:
            return response.json()
        return response.text

    def get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        return self._request("GET", path, params=params)

    def post(self, path: str, json_body: Any = None) -> Any:
        return self._request("POST", path, json_body=json_body)

    def put(self, path: str, json_body: Any = None) -> Any:
        return self._request("PUT", path, json_body=json_body)

    def patch(self, path: str, json_body: Any = None) -> Any:
        return self._request("PATCH", path, json_body=json_body)

    def delete(self, path: str) -> Any:
        return self._request("DELETE", path)

    # -- casos especiales --------------------------------------------------
    def upload_product_image(self, product_id: int, file_path: str | Path) -> dict[str, Any]:
        path = Path(file_path)
        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        with path.open("rb") as handle:
            files = {"file": (path.name, handle.read(), content_type)}
        return self._request("POST", f"/admin/products/{product_id}/image", files=files)

    def download(self, path: str, params: dict[str, Any] | None = None) -> tuple[bytes, str]:
        clean_params = (
            {key: value for key, value in params.items() if value is not None} if params else None
        )
        response = self._http.get(path, params=clean_params, headers=self._headers(True))
        if response.status_code == 401 and self._refresh_token and self.refresh():
            response = self._http.get(path, params=clean_params, headers=self._headers(True))
        if not response.is_success:
            raise _error_from_response(response)
        disposition = response.headers.get("content-disposition", "")
        match = DISPOSITION_PATTERN.search(disposition)
        filename = match.group(1) if match else "petfood-reporte.csv"
        return response.content, filename

    def download_sales_csv(self, date_from: str | None, date_to: str | None) -> tuple[bytes, str]:
        return self.download(
            "/admin/reports/sales.csv", {"date_from": date_from, "date_to": date_to}
        )
