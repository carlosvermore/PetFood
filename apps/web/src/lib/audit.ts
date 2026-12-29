import type { OrderStatus, Role, StoreConfig } from "../types";
import { DEFAULT_STORE, ORDER_STATUS_LABELS, ROLE_LABELS, formatMoney } from "./format";

export const AUDIT_ACTION_LABELS: Record<string, string> = {
  "order.created": "Pedido creado",
  "order.status_changed": "Cambio de estado",
  "order.cancelled_by_customer": "Pedido cancelado por cliente",
  "order.payment_marked_paid": "Pago registrado",
  "product.created": "Producto creado",
  "product.updated": "Producto actualizado",
  "product.image_uploaded": "Imagen actualizada",
  "product.deleted": "Producto eliminado",
  "product.deactivated": "Producto desactivado",
  "category.created": "Categoría creada",
  "category.updated": "Categoría actualizada",
  "category.deleted": "Categoría eliminada",
  "inventory.adjusted": "Ajuste de inventario",
  "settings.updated": "Configuración actualizada",
  "user.created": "Usuario creado",
  "user.updated": "Usuario actualizado",
  "auth.login": "Inicio de sesión",
  "auth.registered": "Registro de usuario",
  "auth.profile_updated": "Perfil actualizado",
  "auth.password_changed": "Contraseña cambiada",
  "address.created": "Dirección creada",
  "address.updated": "Dirección actualizada",
  "address.deleted": "Dirección eliminada",
  "demo.seeded": "Datos demo cargados",
};

export const AUDIT_ENTITY_LABELS: Record<string, string> = {
  order: "Pedido",
  product: "Producto",
  category: "Categoría",
  user: "Usuario",
  address: "Dirección",
  store_config: "Configuración",
  system: "Sistema",
};

const FIELD_LABELS: Record<string, string> = {
  name: "nombre",
  slug: "slug",
  description: "descripción",
  icon: "icono",
  sort_order: "orden",
  is_active: "activo",
  category_id: "categoría",
  price_cents: "precio",
  compare_at_price_cents: "precio anterior",
  low_stock_threshold: "umbral de stock bajo",
  image_url: "imagen",
  is_featured: "destacado",
  email: "correo",
  phone: "teléfono",
  role: "rol",
  password: "contraseña",
  store_name: "nombre de la tienda",
  tagline: "eslogan",
  address: "dirección",
  currency: "moneda",
  currency_symbol: "símbolo de moneda",
  currency_decimals: "decimales de moneda",
  locale: "idioma",
  delivery_fee_cents: "costo de envío",
  pickup_enabled: "recoger en tienda",
  delivery_enabled: "entrega a domicilio",
  fields: "campos",
  code: "código",
  total_cents: "total",
  from: "desde",
  to: "hasta",
  note: "nota",
  delta: "ajuste",
  stock_after: "stock final",
  reason: "motivo",
  demo: "demo",
  customers: "clientes",
  staff: "empleados",
  orders: "pedidos",
};

const REASON_LABELS: Record<string, string> = {
  referenced_by_orders: "Referenciado por pedidos",
};

type MoneySettings = Pick<StoreConfig, "currency" | "currency_decimals" | "locale">;

export function auditActionLabel(action: string): string {
  return AUDIT_ACTION_LABELS[action] ?? action;
}

export function auditEntityLabel(entity: string): string {
  return AUDIT_ENTITY_LABELS[entity] ?? entity;
}

function textValue(value: unknown): string | null {
  return typeof value === "string" && value.trim() ? value.trim() : null;
}

function numberValue(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function joinParts(parts: Array<string | null | undefined>): string | null {
  const present = parts.filter((part): part is string => Boolean(part));
  return present.length > 0 ? present.join(" · ") : null;
}

function fieldsText(value: unknown): string | null {
  if (!Array.isArray(value)) return null;
  const labels = value.map((field) => FIELD_LABELS[String(field)] ?? String(field));
  return labels.length > 0 ? labels.join(", ") : null;
}

function valueText(value: unknown): string {
  if (typeof value === "boolean") return value ? "Sí" : "No";
  if (value === null || value === undefined) return "—";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function genericDetail(detail: Record<string, unknown>, store: MoneySettings): string {
  return Object.entries(detail)
    .map(([key, value]) => {
      const label = FIELD_LABELS[key] ?? key;
      const cents = numberValue(value);
      if (key.endsWith("_cents") && cents !== null) {
        return `${label}: ${formatMoney(cents, store)}`;
      }
      return `${label}: ${valueText(value)}`;
    })
    .join(" · ");
}

function countText(value: unknown, singular: string, plural: string): string | null {
  const count = numberValue(value);
  if (count === null) return null;
  return `${count} ${count === 1 ? singular : plural}`;
}

function orderStatusLabel(status: string): string {
  return ORDER_STATUS_LABELS[status as OrderStatus] ?? status;
}

function roleLabel(role: string): string {
  return ROLE_LABELS[role as Role] ?? role;
}

/** Resumen legible del detalle; el JSON original se conserva en el tooltip. */
export function formatAuditDetail(
  action: string,
  detail: Record<string, unknown> | null | undefined,
  store: MoneySettings = DEFAULT_STORE,
): string {
  if (!detail || Object.keys(detail).length === 0) return "—";
  const code = textValue(detail.code);
  const note = textValue(detail.note);
  const money = (key: string): string | null => {
    const cents = numberValue(detail[key]);
    return cents === null ? null : formatMoney(cents, store);
  };

  let formatted: string | null = null;
  switch (action) {
    case "order.created": {
      const total = money("total_cents");
      formatted = joinParts([
        code ? `Pedido ${code}` : null,
        total ? `Total ${total}` : null,
      ]);
      break;
    }
    case "order.status_changed": {
      const from = textValue(detail.from);
      const to = textValue(detail.to);
      if (from && to) {
        formatted = joinParts([
          code ? `Pedido ${code}` : null,
          `${orderStatusLabel(from)} → ${orderStatusLabel(to)}`,
        ]);
      }
      break;
    }
    case "order.cancelled_by_customer":
      formatted = code ? `Pedido ${code}` : null;
      break;
    case "order.payment_marked_paid":
      formatted = joinParts([
        code ? `Pedido ${code}` : null,
        note ? `Nota: ${note}` : null,
      ]);
      break;
    case "product.created": {
      const price = money("price_cents");
      const stock = numberValue(detail.stock);
      formatted = joinParts([
        textValue(detail.name),
        price ? `Precio ${price}` : null,
        stock !== null ? `Stock: ${stock}` : null,
      ]);
      break;
    }
    case "product.updated":
    case "category.updated":
    case "user.updated":
    case "settings.updated": {
      const fields = fieldsText(detail.fields);
      formatted = fields ? `Campos: ${fields}` : null;
      break;
    }
    case "product.deactivated": {
      const reason = textValue(detail.reason);
      formatted = reason ? `Motivo: ${REASON_LABELS[reason] ?? reason}` : null;
      break;
    }
    case "category.created": {
      const slug = textValue(detail.slug);
      formatted = joinParts([
        textValue(detail.name),
        slug ? `slug: ${slug}` : null,
      ]);
      break;
    }
    case "category.deleted":
      formatted = textValue(detail.name);
      break;
    case "inventory.adjusted": {
      const delta = numberValue(detail.delta);
      const stockAfter = numberValue(detail.stock_after);
      const signedDelta = delta === null ? null : `${delta > 0 ? "+" : ""}${delta}`;
      formatted = joinParts([
        signedDelta ? `${signedDelta} unidades` : null,
        stockAfter !== null ? `Stock final: ${stockAfter}` : null,
        note ? `Nota: ${note}` : null,
      ]);
      break;
    }
    case "user.created": {
      const role = textValue(detail.role);
      formatted = joinParts([
        textValue(detail.email),
        role ? `Rol: ${roleLabel(role)}` : null,
      ]);
      break;
    }
    case "auth.registered":
      formatted = joinParts([
        textValue(detail.email),
        detail.demo === true ? "Cuenta demo" : null,
      ]);
      break;
    case "demo.seeded":
      formatted = joinParts([
        countText(detail.customers, "cliente", "clientes"),
        countText(detail.staff, "empleado", "empleados"),
        countText(detail.orders, "pedido", "pedidos"),
      ]);
      break;
    default:
      formatted = null;
  }
  return formatted ?? genericDetail(detail, store);
}
