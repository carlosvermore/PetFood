import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { StoreProvider } from "../../context/StoreContext";
import { AdminAudit } from "./AdminAudit";

const LOGS = [
  {
    id: 1,
    user_id: 3,
    actor_email: "carlos.ramirez@petfood.com",
    action: "order.created",
    entity: "order",
    entity_id: "12",
    detail: { code: "PF-2026-000012", total_cents: 42800 },
    created_at: "2026-12-29T10:22:00Z",
  },
  {
    id: 2,
    user_id: 1,
    actor_email: "carlosvermore@gmail.com",
    action: "auth.login",
    entity: "user",
    entity_id: "1",
    detail: {},
    created_at: "2026-12-29T10:58:00Z",
  },
];

function jsonResponse(payload: unknown): Response {
  return new Response(JSON.stringify(payload), {
    status: 200,
    headers: { "Content-Type": "application/json" },
  });
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("AdminAudit", () => {
  it("muestra etiquetas legibles y conserva el JSON original en el tooltip", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn((input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/settings/public")) {
          return Promise.resolve(
            jsonResponse({
              store_name: "PetFood",
              currency: "USD",
              currency_decimals: 2,
              locale: "en-US",
            }),
          );
        }
        if (url.includes("/admin/audit-logs")) {
          return Promise.resolve(jsonResponse(LOGS));
        }
        return Promise.resolve(jsonResponse({}));
      }),
    );

    render(
      <StoreProvider>
        <AdminAudit />
      </StoreProvider>,
    );

    await waitFor(() => {
      expect(screen.getByText("Pedido creado")).toBeInTheDocument();
    });
    expect(screen.getByText("Inicio de sesión")).toBeInTheDocument();
    expect(screen.getByText("Pedido", { selector: "span[title='order']" })).toBeInTheDocument();
    expect(screen.getByText("#12")).toBeInTheDocument();

    const action = screen.getByText("Pedido creado");
    expect(action).toHaveAttribute("title", "order.created");
    const detail = screen.getByText("Pedido PF-2026-000012 · Total $428.00");
    expect(detail).toHaveAttribute(
      "title",
      JSON.stringify({ code: "PF-2026-000012", total_cents: 42800 }),
    );
  });
});
