import { afterEach, describe, expect, it, vi } from "vitest";
import { api, apiDownload, ApiError, clearSession, setSession } from "./api";

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

afterEach(() => {
  clearSession();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("cliente api", () => {
  it("convierte los errores del backend en ApiError con errores por campo", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        jsonResponse(
          {
            error: {
              code: "validation_error",
              message: "Los datos enviados no son validos",
              details: [{ field: "email", message: "Correo invalido" }],
            },
          },
          422,
        ),
      ),
    );

    const error = await api("/auth/register", { method: "POST", body: {}, auth: false }).catch(
      (err: unknown) => err,
    );
    expect(error).toBeInstanceOf(ApiError);
    const apiError = error as ApiError;
    expect(apiError.status).toBe(422);
    expect(apiError.code).toBe("validation_error");
    expect(apiError.fieldErrors.email).toBe("Correo invalido");
  });

  it("informa un error de red cuando el servidor no responde", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));

    const error = (await api("/products", { auth: false }).catch((err: unknown) => err)) as ApiError;
    expect(error).toBeInstanceOf(ApiError);
    expect(error.status).toBe(0);
    expect(error.code).toBe("network_error");
  });

  it("renueva el token de acceso y reintenta la petición tras un 401", async () => {
    setSession({ access_token: "token-viejo", refresh_token: "refresh-token-de-prueba-123" });
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(
        jsonResponse({ error: { code: "unauthorized", message: "Token expirado" } }, 401),
      )
      .mockResolvedValueOnce(
        jsonResponse({
          access_token: "token-nuevo",
          refresh_token: "refresh-nuevo-1234567890",
          token_type: "bearer",
          expires_in: 900,
          user: {
            id: 1,
            name: "Admin",
            email: "admin@petfood.com",
            phone: null,
            role: "ADMIN",
            is_active: true,
            created_at: new Date().toISOString(),
            last_login_at: null,
          },
        }),
      )
      .mockResolvedValueOnce(jsonResponse({ ok: true }));
    vi.stubGlobal("fetch", fetchMock);

    const result = await api<{ ok: boolean }>("/orders/mine");
    expect(result).toEqual({ ok: true });
    expect(fetchMock).toHaveBeenCalledTimes(3);
    const retryInit = fetchMock.mock.calls[2][1] as RequestInit;
    expect((retryInit.headers as Record<string, string>).Authorization).toBe("Bearer token-nuevo");
  });

  it("emite un evento de sesión expirada si la renovación falla", async () => {
    setSession({ access_token: "token-viejo", refresh_token: "refresh-token-de-prueba-123" });
    const onExpired = vi.fn();
    window.addEventListener("petfood:session-expired", onExpired);
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(
        jsonResponse({ error: { code: "unauthorized", message: "Token expirado" } }, 401),
      )
      .mockResolvedValueOnce(
        jsonResponse({ error: { code: "unauthorized", message: "Refresh inválido" } }, 401),
      );
    vi.stubGlobal("fetch", fetchMock);

    const error = (await api("/orders/mine").catch((err: unknown) => err)) as ApiError;
    expect(error.status).toBe(401);
    expect(onExpired).toHaveBeenCalledTimes(1);
    window.removeEventListener("petfood:session-expired", onExpired);
  });

  it("descarga archivos y obtiene el nombre desde Content-Disposition", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response("codigo,total\nPF-2026-000001,45000", {
          status: 200,
          headers: {
            "Content-Type": "text/csv; charset=utf-8",
            "Content-Disposition": 'attachment; filename="petfood-ventas-20260101.csv"',
          },
        }),
      ),
    );

    const { blob, filename } = await apiDownload("/admin/reports/sales.csv");
    expect(filename).toBe("petfood-ventas-20260101.csv");
    expect(blob.size).toBeGreaterThan(0);
  });
});
