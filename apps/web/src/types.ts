export type Role = "ADMIN" | "STAFF" | "CUSTOMER";

export type OrderStatus =
  | "PENDING"
  | "CONFIRMED"
  | "PREPARING"
  | "READY"
  | "OUT_FOR_DELIVERY"
  | "DELIVERED"
  | "CANCELLED";

export type PaymentStatus = "PENDING" | "PAID" | "REFUNDED";
export type PaymentMethod = "CASH" | "TRANSFER";
export type FulfillmentType = "DELIVERY" | "PICKUP";
export type InventoryReason = "SEED" | "ADJUSTMENT" | "ORDER_CREATED" | "ORDER_CANCELLED";

export interface User {
  id: number;
  name: string;
  email: string;
  phone: string | null;
  role: Role;
  is_active: boolean;
  created_at: string;
  last_login_at: string | null;
}

export interface CustomerBrief {
  id: number;
  name: string;
  email: string;
  phone: string | null;
}

export interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface Category {
  id: number;
  name: string;
  slug: string;
  description: string | null;
  icon: string | null;
  sort_order: number;
  is_active: boolean;
  product_count: number;
}

export interface CategoryBrief {
  id: number;
  name: string;
  slug: string;
  icon: string | null;
}

export interface Product {
  id: number;
  name: string;
  slug: string;
  description: string;
  price_cents: number;
  compare_at_price_cents: number | null;
  stock: number;
  low_stock_threshold: number;
  category_id: number;
  category: CategoryBrief;
  image_url: string | null;
  is_active: boolean;
  is_featured: boolean;
  is_on_sale: boolean;
  discount_percent: number | null;
  is_low_stock: boolean;
  units_sold: number;
  created_at: string;
  updated_at: string;
}

export interface ProductPage {
  items: Product[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface StoreConfig {
  store_name: string;
  tagline: string;
  phone: string;
  email: string;
  address: string;
  currency: string;
  currency_symbol: string;
  currency_decimals: number;
  locale: string;
  delivery_fee_cents: number;
  pickup_enabled: boolean;
  delivery_enabled: boolean;
}

export interface Address {
  id: number;
  label: string;
  recipient_name: string;
  phone: string;
  line1: string;
  city: string;
  notes: string | null;
  is_default: boolean;
  created_at: string;
  updated_at: string;
}

export interface AddressInput {
  label: string;
  recipient_name: string;
  phone: string;
  line1: string;
  city: string;
  notes?: string | null;
  is_default?: boolean;
}

export interface OrderItem {
  id: number;
  product_id: number;
  product_name: string;
  unit_price_cents: number;
  quantity: number;
  line_total_cents: number;
}

export interface OrderHistory {
  id: number;
  from_status: OrderStatus | null;
  to_status: OrderStatus;
  changed_by: number | null;
  note: string | null;
  created_at: string;
}

export interface Order {
  id: number;
  code: string;
  customer_id: number;
  customer: CustomerBrief;
  status: OrderStatus;
  fulfillment_type: FulfillmentType;
  payment_method: PaymentMethod;
  payment_status: PaymentStatus;
  subtotal_cents: number;
  delivery_fee_cents: number;
  total_cents: number;
  address_recipient: string | null;
  address_phone: string | null;
  address_line1: string | null;
  address_city: string | null;
  address_notes: string | null;
  notes: string | null;
  client_order_id: string | null;
  created_at: string;
  updated_at: string;
  confirmed_at: string | null;
  ready_at: string | null;
  delivered_at: string | null;
  cancelled_at: string | null;
  cancellation_reason: string | null;
  items: OrderItem[];
  history: OrderHistory[];
  item_count: number;
}

export interface OrderCreateInput {
  items: { product_id: number; quantity: number }[];
  fulfillment_type: FulfillmentType;
  payment_method: PaymentMethod;
  address_id?: number | null;
  notes?: string | null;
  client_order_id?: string | null;
}

export interface Customer {
  id: number;
  name: string;
  email: string;
  phone: string | null;
  is_active: boolean;
  created_at: string;
  order_count: number;
  total_spent_cents: number;
}

export interface ProductMini {
  id: number;
  name: string;
  slug: string;
  image_url: string | null;
}

export interface InventoryMovement {
  id: number;
  product: ProductMini;
  delta: number;
  reason: InventoryReason;
  order_id: number | null;
  created_by: number | null;
  note: string | null;
  stock_after: number;
  created_at: string;
}

export interface StatusCount {
  status: OrderStatus;
  count: number;
}

export interface TopProduct {
  product_id: number;
  name: string;
  units_sold: number;
  revenue_cents: number;
}

export interface RecentOrder {
  id: number;
  code: string;
  customer_name: string;
  total_cents: number;
  status: OrderStatus;
  payment_status: PaymentStatus;
  created_at: string;
}

export interface SalesDay {
  date: string;
  revenue_cents: number;
  orders: number;
}

export interface Dashboard {
  revenue_today_cents: number;
  revenue_30d_cents: number;
  orders_today: number;
  orders_total: number;
  orders_open: number;
  customers_count: number;
  active_products: number;
  low_stock_count: number;
  orders_by_status: StatusCount[];
  top_products: TopProduct[];
  recent_orders: RecentOrder[];
  sales_last_7_days: SalesDay[];
}

export interface AuditLog {
  id: number;
  user_id: number | null;
  actor_email: string | null;
  action: string;
  entity: string;
  entity_id: string | null;
  detail: Record<string, unknown> | null;
  created_at: string;
}

export interface ProductInput {
  name: string;
  category_id: number;
  description: string;
  price_cents: number;
  compare_at_price_cents: number | null;
  stock?: number;
  low_stock_threshold: number;
  image_url?: string | null;
  is_active: boolean;
  is_featured: boolean;
}
