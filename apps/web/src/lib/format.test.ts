import { describe, expect, it } from "vitest";
import {
  adminNextStatuses,
  DEFAULT_STORE,
  formatMoney,
  fromMinorUnits,
  normalizeSearch,
  toMinorUnits,
} from "./format";

describe("formatMoney", () => {
  it("formatea pesos colombianos sin decimales", () => {
    const text = formatMoney(45900, DEFAULT_STORE);
    expect(text).toContain("45.900");
    expect(text).not.toContain(",00");
  });

  it("respeta monedas con dos decimales", () => {
    const text = formatMoney(1250, {
      currency: "USD",
      currency_decimals: 2,
      locale: "en-US",
    });
    expect(text).toBe("$12.50");
  });

  it("usa un formato de respaldo ante monedas inválidas", () => {
    const text = formatMoney(5000, { currency: "INVALID", currency_decimals: 0, locale: "es-CO" });
    expect(text).toBeTruthy();
  });
});

describe("conversión de unidades menores", () => {
  it("convierte pesos sin decimales ignorando separadores", () => {
    expect(toMinorUnits("45.900", 0)).toBe(45900);
    expect(toMinorUnits("45900", 0)).toBe(45900);
    expect(toMinorUnits(" 12,500 ", 0)).toBe(12500);
  });

  it("convierte valores con decimales en formatos locales y estándar", () => {
    expect(toMinorUnits("12,50", 2)).toBe(1250);
    expect(toMinorUnits("12.50", 2)).toBe(1250);
    expect(toMinorUnits("1.234,56", 2)).toBe(123456);
    expect(toMinorUnits("1,234.56", 2)).toBe(123456);
  });

  it("rechaza entradas vacías o inválidas", () => {
    expect(toMinorUnits("", 0)).toBeNull();
    expect(toMinorUnits("abc", 0)).toBeNull();
    expect(toMinorUnits("-5", 0)).toBeNull();
    expect(toMinorUnits("12.3.4", 2)).toBeNull();
  });

  it("convierte de unidades menores a texto editable", () => {
    expect(fromMinorUnits(45900, 0)).toBe("45900");
    expect(fromMinorUnits(1250, 2)).toBe("12.50");
    expect(fromMinorUnits(null, 0)).toBe("");
  });
});

describe("adminNextStatuses", () => {
  it("permite confirmar o cancelar un pedido pendiente", () => {
    expect(adminNextStatuses({ status: "PENDING", fulfillment_type: "DELIVERY" })).toEqual([
      "CONFIRMED",
      "CANCELLED",
    ]);
  });

  it("envía a domicilio los pedidos de entrega listos", () => {
    expect(adminNextStatuses({ status: "READY", fulfillment_type: "DELIVERY" })).toEqual([
      "OUT_FOR_DELIVERY",
      "CANCELLED",
    ]);
  });

  it("entrega directamente los pedidos de recogida listos", () => {
    expect(adminNextStatuses({ status: "READY", fulfillment_type: "PICKUP" })).toEqual([
      "DELIVERED",
      "CANCELLED",
    ]);
  });

  it("no permite transiciones desde estados finales", () => {
    expect(adminNextStatuses({ status: "DELIVERED", fulfillment_type: "DELIVERY" })).toEqual([]);
    expect(adminNextStatuses({ status: "CANCELLED", fulfillment_type: "PICKUP" })).toEqual([]);
  });
});

describe("normalizeSearch", () => {
  it("ignora mayúsculas y acentos", () => {
    expect(normalizeSearch("  ALIMENTO Aves Cantoras ")).toBe("alimento aves cantoras");
    expect(normalizeSearch("Conejo Ñandú")).toBe("conejo nandu");
  });
});
