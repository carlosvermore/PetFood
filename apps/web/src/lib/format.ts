import type {
  FulfillmentType,
  InventoryReason,
  Order,
  OrderStatus,
  PaymentMethod,
  PaymentStatus,
  Role,
  StoreConfig,
} from "../types";

export const DEFAULT_STORE: StoreConfig = {
  store_name: "PetFood",
  tagline: "Todo para consentir a tu mascota",
  phone: "+57 300 123 4567",
  email: "hola@petfood.com",
  address: "Calle 10 # 20-30, Bogotá",
  currency: "COP",
  currency_symbol: "$",
  currency_decimals: 0,
  locale: "es-CO",
  delivery_fee_cents: 5000,
  pickup_enabled: true,
  delivery_enabled: true,
};

export const ORDER_STATUS_LABELS: Record<OrderStatus, string> = {
  PENDING: "Pendiente",
  CONFIRMED: "Confirmado",
  PREPARING: "En preparación",
  READY: "Listo",
  OUT_FOR_DELIVERY: "En camino",
  DELIVERED: "Entregado",
  CANCELLED: "Cancelado",
};

export const ORDER_STATUS_STYLES: Record<OrderStatus, string> = {
  PENDING: "bg-amber-100 text-amber-800",
  CONFIRMED: "bg-sky-100 text-sky-800",
  PREPARING: "bg-violet-100 text-violet-800",
  READY: "bg-teal-100 text-teal-800",
  OUT_FOR_DELIVERY: "bg-indigo-100 text-indigo-800",
  DELIVERED: "bg-emerald-100 text-emerald-800",
  CANCELLED: "bg-rose-100 text-rose-700",
};

export const PAYMENT_STATUS_LABELS: Record<PaymentStatus, string> = {
  PENDING: "Pago pendiente",
  PAID: "Pagado",
  REFUNDED: "Reembolsado",
};

export const PAYMENT_STATUS_STYLES: Record<PaymentStatus, string> = {
  PENDING: "bg-amber-100 text-amber-800",
  PAID: "bg-emerald-100 text-emerald-800",
  REFUNDED: "bg-slate-200 text-slate-700",
};

export const PAYMENT_METHOD_LABELS: Record<PaymentMethod, string> = {
  CASH: "Efectivo",
  TRANSFER: "Transferencia",
};

export const FULFILLMENT_LABELS: Record<FulfillmentType, string> = {
  DELIVERY: "Entrega a domicilio",
  PICKUP: "Recoger en tienda",
};

export const ROLE_LABELS: Record<Role, string> = {
  ADMIN: "Administrador",
  STAFF: "Empleado",
  CUSTOMER: "Cliente",
};

export const INVENTORY_REASON_LABELS: Record<InventoryReason, string> = {
  SEED: "Inventario inicial",
  ORDER_CREATED: "Pedido creado",
  ORDER_CANCELLED: "Pedido cancelado",
  ADJUSTMENT: "Ajuste manual",
};

export function formatMoney(
  cents: number,
  store: Pick<StoreConfig, "currency" | "currency_decimals" | "locale"> = DEFAULT_STORE,
): string {
  const decimals = store.currency_decimals ?? 0;
  const value = cents / 10 ** decimals;
  try {
    return new Intl.NumberFormat(store.locale || "es-CO", {
      style: "currency",
      currency: store.currency || "COP",
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    }).format(value);
  } catch {
    return `$ ${value.toLocaleString("es-CO")}`;
  }
}

export function formatDate(value: string | null | undefined, withTime = true): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return new Intl.DateTimeFormat("es-CO", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    ...(withTime ? { hour: "2-digit", minute: "2-digit" } : {}),
  }).format(date);
}

export function formatDay(value: string): string {
  const date = new Date(`${value}T12:00:00`);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat("es-CO", { weekday: "short", day: "numeric" }).format(date);
}

export function formatShortDate(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat("es-CO", { day: "2-digit", month: "short" }).format(date);
}

/** Transiciones permitidas para el personal, alineadas con la máquina de estados del backend. */
export function adminNextStatuses(order: Pick<Order, "status" | "fulfillment_type">): OrderStatus[] {
  switch (order.status) {
    case "PENDING":
      return ["CONFIRMED", "CANCELLED"];
    case "CONFIRMED":
      return ["PREPARING", "CANCELLED"];
    case "PREPARING":
      return ["READY", "CANCELLED"];
    case "READY": {
      const next: OrderStatus[] =
        order.fulfillment_type === "DELIVERY" ? ["OUT_FOR_DELIVERY"] : ["DELIVERED"];
      return [...next, "CANCELLED"];
    }
    case "OUT_FOR_DELIVERY":
      return ["DELIVERED"];
    default:
      return [];
  }
}

/** Convierte un valor escrito por el usuario (p. ej. "45000" o "12,50") a unidades menores. */
export function toMinorUnits(input: string, decimals: number): number | null {
  const raw = input.trim().replace(/\s/g, "");
  if (!raw) return null;
  let normalized: string;
  if (decimals === 0) {
    normalized = raw.replace(/[.,]/g, "");
  } else {
    const lastComma = raw.lastIndexOf(",");
    const lastDot = raw.lastIndexOf(".");
    if (lastComma !== -1 && lastDot !== -1) {
      // El separador que aparece de último es el decimal (1.234,56 o 1,234.56).
      normalized =
        lastComma > lastDot ? raw.replace(/\./g, "").replace(",", ".") : raw.replace(/,/g, "");
    } else if (lastComma !== -1) {
      normalized = raw.replace(",", ".");
    } else {
      normalized = raw;
    }
  }
  if (!/^\d+(\.\d+)?$/.test(normalized)) return null;
  const value = Number(normalized);
  if (!Number.isFinite(value) || value < 0) return null;
  return Math.round(value * 10 ** decimals);
}

/** Convierte unidades menores a un texto editable sin separadores de miles. */
export function fromMinorUnits(cents: number | null | undefined, decimals: number): string {
  if (cents === null || cents === undefined) return "";
  return (cents / 10 ** decimals).toFixed(decimals);
}

export function normalizeSearch(value: string): string {
  return value
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .trim();
}
