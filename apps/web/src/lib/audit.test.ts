import { describe, expect, it } from "vitest";
import {
  auditActionLabel,
  auditEntityLabel,
  formatAuditDetail,
} from "./audit";

const USD = { currency: "USD", currency_decimals: 2, locale: "en-US" };

describe("etiquetas de auditoría", () => {
  it("traduce las acciones conocidas y conserva las desconocidas", () => {
    expect(auditActionLabel("order.created")).toBe("Pedido creado");
    expect(auditActionLabel("auth.login")).toBe("Inicio de sesión");
    expect(auditActionLabel("custom.action")).toBe("custom.action");
  });

  it("traduce las entidades conocidas y conserva las desconocidas", () => {
    expect(auditEntityLabel("order")).toBe("Pedido");
    expect(auditEntityLabel("store_config")).toBe("Configuración");
    expect(auditEntityLabel("system")).toBe("Sistema");
    expect(auditEntityLabel("custom")).toBe("custom");
  });
});

describe("formatAuditDetail", () => {
  it("muestra un guion cuando no hay detalle", () => {
    expect(formatAuditDetail("auth.login", {}, USD)).toBe("—");
    expect(formatAuditDetail("auth.login", null, USD)).toBe("—");
  });

  it("formatea pedidos con código, moneda y estados legibles", () => {
    expect(
      formatAuditDetail(
        "order.created",
        { code: "PF-2026-000012", total_cents: 42800 },
        USD,
      ),
    ).toBe("Pedido PF-2026-000012 · Total $428.00");
    expect(
      formatAuditDetail(
        "order.status_changed",
        { code: "PF-2026-000010", from: "CONFIRMED", to: "CANCELLED" },
        USD,
      ),
    ).toBe("Pedido PF-2026-000010 · Confirmado → Cancelado");
    expect(
      formatAuditDetail("order.cancelled_by_customer", { code: "PF-2026-000011" }, USD),
    ).toBe("Pedido PF-2026-000011");
    expect(
      formatAuditDetail(
        "order.payment_marked_paid",
        { code: "PF-2026-000011", note: "Transferencia verificada" },
        USD,
      ),
    ).toBe("Pedido PF-2026-000011 · Nota: Transferencia verificada");
  });

  it("formatea productos, inventario y usuarios", () => {
    expect(
      formatAuditDetail(
        "product.created",
        { name: "Alimento premium", price_cents: 8990, stock: 24 },
        USD,
      ),
    ).toBe("Alimento premium · Precio $89.90 · Stock: 24");
    expect(
      formatAuditDetail(
        "inventory.adjusted",
        { delta: 10, stock_after: 42, note: "Compra a proveedor" },
        USD,
      ),
    ).toBe("+10 unidades · Stock final: 42 · Nota: Compra a proveedor");
    expect(
      formatAuditDetail("user.created", { email: "staff@petfood.com", role: "STAFF" }, USD),
    ).toBe("staff@petfood.com · Rol: Empleado");
    expect(
      formatAuditDetail("product.updated", { fields: ["price_cents", "is_active"] }, USD),
    ).toBe("Campos: precio, activo");
    expect(
      formatAuditDetail("product.deactivated", { reason: "referenced_by_orders" }, USD),
    ).toBe("Motivo: Referenciado por pedidos");
  });

  it("resume registros, siembra demo y detalles desconocidos", () => {
    expect(
      formatAuditDetail("demo.seeded", { customers: 3, staff: 1, orders: 11 }, USD),
    ).toBe("3 clientes · 1 empleado · 11 pedidos");
    expect(
      formatAuditDetail("auth.registered", { email: "ana@petfood.com", demo: true }, USD),
    ).toBe("ana@petfood.com · Cuenta demo");
    expect(formatAuditDetail("custom.action", { total_cents: 42800, note: "Hola" }, USD)).toBe(
      "total: $428.00 · nota: Hola",
    );
  });
});
