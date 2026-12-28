import type { TokenPair } from "../types";

const API_PREFIX = "/api/v1";
const REFRESH_KEY = "petfood.refresh";

export class ApiError extends Error {
  status: number;
  code: string;
  details: unknown;
  fieldErrors: Record<string, string>;

  constructor(status: number, code: string, message: string, details?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
    this.fieldErrors = {};

    if (Array.isArray(details)) {
      for (const item of details) {
        if (item && typeof item === "object") {
          const entry = item as { field?: unknown; message?: unknown };
          if (typeof entry.field === "string" && typeof entry.message === "string") {
            this.fieldErrors[entry.field] = entry.message;
          }
        }
      }
    }
  }
}

let accessToken: string | null = null;
let refreshToken: string | null = readRefreshToken();
let refreshPromise: Promise<TokenPair | null> | null = null;

function readRefreshToken(): string | null {
  try {
    return window.localStorage.getItem(REFRESH_KEY);
  } catch {
    return null;
  }
}

function writeRefreshToken(value: string | null): void {
  try {
    if (value) window.localStorage.setItem(REFRESH_KEY, value);
    else window.localStorage.removeItem(REFRESH_KEY);
  } catch {
    // almacenamiento no disponible (modo privado)
  }
}

export function getAccessToken(): string | null {
  return accessToken;
}

export function hasRefreshToken(): boolean {
  return Boolean(refreshToken);
}

export function setSession(tokens: Pick<TokenPair, "access_token" | "refresh_token"> | null): void {
  accessToken = tokens?.access_token ?? null;
  refreshToken = tokens?.refresh_token ?? null;
  writeRefreshToken(refreshToken);
}

export function clearSession(): void {
  setSession(null);
}

export function errorMessage(error: unknown, fallback = "Ocurrió un error inesperado"): string {
  if (error instanceof ApiError) return error.message;
  if (error instanceof Error && error.message) return error.message;
  return fallback;
}

async function parseResponse<T>(response: Response): Promise<T> {
  if (response.status === 204) return undefined as T;
  const contentType = response.headers.get("content-type") ?? "";
  const payload: unknown = contentType.includes("application/json")
    ? await response.json().catch(() => null)
    : await response.text().catch(() => "");

  if (!response.ok) {
    const envelope =
      payload && typeof payload === "object" && "error" in payload
        ? (payload as { error?: { code?: string; message?: string; details?: unknown } }).error
        : undefined;
    throw new ApiError(
      response.status,
      envelope?.code ?? "http_error",
      envelope?.message ?? `Error ${response.status}`,
      envelope?.details,
    );
  }
  return payload as T;
}

async function rawFetch(path: string, init: RequestInit): Promise<Response> {
  try {
    return await fetch(`${API_PREFIX}${path}`, init);
  } catch {
    throw new ApiError(
      0,
      "network_error",
      "No se pudo conectar con el servidor PetFood. Verifica que el equipo anfitrión esté encendido y en la misma red.",
    );
  }
}

export async function refreshSession(): Promise<TokenPair | null> {
  if (!refreshToken) return null;
  if (!refreshPromise) {
    const tokenToUse = refreshToken;
    refreshPromise = (async () => {
      try {
        const response = await rawFetch("/auth/refresh", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ refresh_token: tokenToUse }),
        });
        if (!response.ok) {
          setSession(null);
          return null;
        }
        const pair = (await response.json()) as TokenPair;
        setSession(pair);
        return pair;
      } catch {
        return null;
      } finally {
        refreshPromise = null;
      }
    })();
  }
  return refreshPromise;
}

export interface RequestOptions {
  method?: string;
  body?: unknown;
  formData?: FormData;
  auth?: boolean;
}

export async function api<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", body, formData, auth = true } = options;

  const send = async (): Promise<Response> => {
    const headers: Record<string, string> = {};
    if (auth && accessToken) headers.Authorization = `Bearer ${accessToken}`;
    let payload: BodyInit | undefined;
    if (formData) {
      payload = formData;
    } else if (body !== undefined) {
      headers["Content-Type"] = "application/json";
      payload = JSON.stringify(body);
    }
    return rawFetch(path, { method, headers, body: payload });
  };

  let response = await send();

  if (response.status === 401 && auth && refreshToken && !path.startsWith("/auth/login")) {
    const refreshed = await refreshSession();
    if (refreshed) {
      response = await send();
    } else if (!path.startsWith("/auth/refresh")) {
      window.dispatchEvent(new CustomEvent("petfood:session-expired"));
    }
  }

  return parseResponse<T>(response);
}

export async function apiDownload(path: string): Promise<{ blob: Blob; filename: string }> {
  const send = async (): Promise<Response> => {
    const headers: Record<string, string> = {};
    if (accessToken) headers.Authorization = `Bearer ${accessToken}`;
    return rawFetch(path, { headers });
  };

  let response = await send();
  if (response.status === 401 && refreshToken) {
    const refreshed = await refreshSession();
    if (refreshed) response = await send();
  }
  if (!response.ok) {
    await parseResponse<unknown>(response);
  }
  const blob = await response.blob();
  const disposition = response.headers.get("content-disposition") ?? "";
  const match = /filename="?([^";]+)"?/i.exec(disposition);
  return { blob, filename: match?.[1] ?? "petfood-reporte.csv" };
}

export const apiClient = {
  get: <T>(path: string) => api<T>(path),
  post: <T>(path: string, body?: unknown) => api<T>(path, { method: "POST", body }),
  put: <T>(path: string, body?: unknown) => api<T>(path, { method: "PUT", body }),
  patch: <T>(path: string, body?: unknown) => api<T>(path, { method: "PATCH", body }),
  delete: <T = void>(path: string) => api<T>(path, { method: "DELETE" }),
};
