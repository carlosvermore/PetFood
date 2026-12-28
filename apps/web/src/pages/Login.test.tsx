import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AuthProvider } from "../context/AuthContext";
import { ToastProvider } from "../context/ToastContext";
import { LoginPage } from "./Login";

function renderLogin() {
  return render(
    <MemoryRouter initialEntries={["/ingresar"]}>
      <ToastProvider>
        <AuthProvider>
          <Routes>
            <Route path="/ingresar" element={<LoginPage />} />
          </Routes>
        </AuthProvider>
      </ToastProvider>
    </MemoryRouter>,
  );
}

afterEach(() => {
  vi.unstubAllGlobals();
  window.localStorage.clear();
});

describe("LoginPage", () => {
  it("muestra el error del backend cuando las credenciales no son válidas", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({ error: { code: "invalid_credentials", message: "Credenciales invalidas" } }),
          { status: 401, headers: { "Content-Type": "application/json" } },
        ),
      ),
    );

    renderLogin();
    fireEvent.change(screen.getByLabelText("Correo electrónico"), {
      target: { value: "cliente@petfood.com" },
    });
    fireEvent.change(screen.getByLabelText("Contraseña"), {
      target: { value: "Incorrecta123" },
    });
    fireEvent.click(screen.getByRole("button", { name: /ingresar a mi cuenta/i }));

    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent("Credenciales invalidas");
    });
  });

  it("redirige al panel administrativo cuando inicia sesión un administrador", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(() =>
        Promise.resolve(
          new Response(
            JSON.stringify({
              access_token: "access",
              refresh_token: "refresh-token-de-prueba-123",
              token_type: "bearer",
              expires_in: 900,
              user: {
                id: 1,
                name: "Admin PetFood",
                email: "admin@petfood.com",
                phone: null,
                role: "ADMIN",
                is_active: true,
                created_at: new Date().toISOString(),
                last_login_at: new Date().toISOString(),
              },
            }),
            { status: 200, headers: { "Content-Type": "application/json" } },
          ),
        ),
      ),
    );

    render(
      <MemoryRouter initialEntries={["/ingresar"]}>
        <ToastProvider>
          <AuthProvider>
            <Routes>
              <Route path="/ingresar" element={<LoginPage />} />
              <Route path="/admin" element={<p>Panel de administración</p>} />
            </Routes>
          </AuthProvider>
        </ToastProvider>
      </MemoryRouter>,
    );

    fireEvent.change(screen.getByLabelText("Correo electrónico"), {
      target: { value: "admin@petfood.com" },
    });
    fireEvent.change(screen.getByLabelText("Contraseña"), {
      target: { value: "Admin1234!" },
    });
    fireEvent.click(screen.getByRole("button", { name: /ingresar a mi cuenta/i }));

    await waitFor(() => {
      expect(screen.getByText("Panel de administración")).toBeInTheDocument();
    });
    expect(window.localStorage.getItem("petfood.refresh")).toBe("refresh-token-de-prueba-123");
  });
});
