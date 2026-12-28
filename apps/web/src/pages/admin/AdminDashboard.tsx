import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowRight,
  CircleDollarSign,
  Clock,
  Package,
  ShoppingCart,
  TrendingUp,
  Users,
} from "lucide-react";
import { AdminPageHeader, AdminSection, InlineLoader, TableWrap } from "../../components/admin";
import { ErrorState, PaymentBadge, StatusBadge } from "../../components/ui";
import { useStore } from "../../context/StoreContext";
import { api, errorMessage } from "../../lib/api";
import {
  formatDay,
  formatMoney,
  formatShortDate,
  ORDER_STATUS_LABELS,
  ORDER_STATUS_STYLES,
} from "../../lib/format";
import type { Dashboard } from "../../types";

export function AdminDashboard() {
  const { settings } = useStore();
  const [data, setData] = useState<Dashboard | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setData(await api<Dashboard>("/admin/dashboard"));
    } catch (err) {
      setError(errorMessage(err, "No se pudo cargar el tablero."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading && !data) return <InlineLoader label="Cargando indicadores…" />;
  if (error && !data) return <ErrorState message={error} onRetry={() => void load()} />;
  if (!data) return null;

  const kpis = [
    {
      label: "Ventas de hoy",
      value: formatMoney(data.revenue_today_cents, settings),
      hint: `${data.orders_today} ${data.orders_today === 1 ? "pedido" : "pedidos"} hoy`,
      icon: CircleDollarSign,
      tone: "bg-emerald-100 text-emerald-700",
    },
    {
      label: "Ventas últimos 30 días",
      value: formatMoney(data.revenue_30d_cents, settings),
      hint: `${data.orders_total} pedidos históricos`,
      icon: TrendingUp,
      tone: "bg-brand-100 text-brand-700",
    },
    {
      label: "Pedidos abiertos",
      value: String(data.orders_open),
      hint: "Pendientes de entrega o cancelación",
      icon: Clock,
      tone: "bg-sun-100 text-sun-600",
    },
    {
      label: "Clientes registrados",
      value: String(data.customers_count),
      hint: `${data.active_products} productos activos`,
      icon: Users,
      tone: "bg-sky-100 text-sky-700",
    },
  ];

  const maxRevenue = Math.max(1, ...data.sales_last_7_days.map((day) => day.revenue_cents));
  const todayLabel = new Date().toISOString().slice(0, 10);

  return (
    <div className="space-y-6">
      <AdminPageHeader
        title="Tablero"
        description="Resumen en tiempo real de la operación de tu tienda: ventas, pedidos, inventario y clientes."
        actions={
          <Link to="/admin/pedidos" className="btn-primary btn-sm">
            Ver pedidos <ArrowRight className="size-4" />
          </Link>
        }
      />

      {data.low_stock_count > 0 ? (
        <Link
          to="/admin/inventario"
          className="flex items-center gap-3 rounded-2xl border border-sun-200 bg-sun-50 px-4 py-3 text-sm font-semibold text-sun-600 transition hover:bg-sun-100"
        >
          <AlertTriangle className="size-5 shrink-0" />
          <span className="flex-1">
            Hay {data.low_stock_count} {data.low_stock_count === 1 ? "producto" : "productos"} con
            stock bajo. Revisa el inventario para reponerlos.
          </span>
          <ArrowRight className="size-4" />
        </Link>
      ) : null}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {kpis.map(({ label, value, hint, icon: Icon, tone }) => (
          <div key={label} className="card p-5">
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-xs font-bold tracking-wide text-ink-soft uppercase">{label}</p>
                <p className="mt-2 text-2xl font-black tracking-tight text-ink">{value}</p>
              </div>
              <span className={`flex size-11 shrink-0 items-center justify-center rounded-2xl ${tone}`}>
                <Icon className="size-5.5" />
              </span>
            </div>
            <p className="mt-3 text-xs font-medium text-ink-soft">{hint}</p>
          </div>
        ))}
      </div>

      <div className="grid items-start gap-6 xl:grid-cols-[1.4fr_1fr]">
        <AdminSection
          title="Ventas de los últimos 7 días"
          description="Ingresos de pedidos pagados por día (UTC)"
        >
          {data.sales_last_7_days.every((day) => day.revenue_cents === 0) ? (
            <div className="flex flex-col items-center gap-1 py-10 text-center text-sm text-ink-soft">
              <span className="text-3xl">📊</span>
              Aún no hay ventas pagadas en los últimos 7 días.
            </div>
          ) : (
            <div className="flex h-56 items-end justify-between gap-2 sm:gap-4">
              {data.sales_last_7_days.map((day) => {
                const height = Math.max(4, Math.round((day.revenue_cents / maxRevenue) * 100));
                const isToday = day.date === todayLabel;
                return (
                  <div key={day.date} className="flex h-full flex-1 flex-col items-center justify-end gap-2">
                    <span className="text-[10px] font-bold text-ink-soft sm:text-[11px]">
                      {day.revenue_cents > 0
                        ? formatMoney(day.revenue_cents, settings).replace(/\s/g, "")
                        : "—"}
                    </span>
                    <div
                      className={`w-full max-w-12 rounded-t-xl transition-all ${
                        isToday ? "bg-sun-500" : "bg-brand-500"
                      }`}
                      style={{ height: `${height}%` }}
                      title={`${day.date}: ${formatMoney(day.revenue_cents, settings)} · ${day.orders} pedidos`}
                    />
                    <div className="text-center">
                      <p className="text-[11px] font-bold text-ink capitalize">{formatDay(day.date)}</p>
                      <p className="text-[10px] text-ink-soft">{day.orders} ped.</p>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </AdminSection>

        <AdminSection title="Pedidos por estado" description="Distribución actual de todos los pedidos">
          <ul className="space-y-2.5">
            {data.orders_by_status.map((item) => (
              <li key={item.status}>
                <Link
                  to={`/admin/pedidos?status=${item.status}`}
                  className="flex items-center justify-between gap-3 rounded-2xl px-3 py-2 transition hover:bg-brand-50"
                >
                  <span className={`pill ${ORDER_STATUS_STYLES[item.status]}`}>
                    {ORDER_STATUS_LABELS[item.status]}
                  </span>
                  <span className="text-sm font-black text-ink">{item.count}</span>
                </Link>
              </li>
            ))}
          </ul>
        </AdminSection>
      </div>

      <div className="grid items-start gap-6 xl:grid-cols-2">
        <AdminSection title="Productos más vendidos" description="Sin incluir pedidos cancelados">
          {data.top_products.length === 0 ? (
            <p className="py-8 text-center text-sm text-ink-soft">Todavía no hay ventas registradas.</p>
          ) : (
            <ol className="space-y-3">
              {data.top_products.map((product, index) => (
                <li key={product.product_id} className="flex items-center gap-3">
                  <span
                    className={`flex size-8 shrink-0 items-center justify-center rounded-full text-xs font-black ${
                      index === 0 ? "bg-sun-500 text-white" : "bg-brand-50 text-brand-800"
                    }`}
                  >
                    {index + 1}
                  </span>
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-bold text-ink">{product.name}</p>
                    <p className="text-xs text-ink-soft">{product.units_sold} unidades vendidas</p>
                  </div>
                  <span className="text-sm font-extrabold text-brand-800">
                    {formatMoney(product.revenue_cents, settings)}
                  </span>
                </li>
              ))}
            </ol>
          )}
        </AdminSection>

        <AdminSection
          title="Pedidos recientes"
          bodyClassName="p-0"
          actions={
            <Link to="/admin/pedidos" className="link text-xs">
              Ver todos
            </Link>
          }
        >
          {data.recent_orders.length === 0 ? (
            <p className="flex flex-col items-center gap-1 px-5 py-10 text-center text-sm text-ink-soft">
              <Package className="size-7 text-brand-300" />
              Aún no han ingresado pedidos.
            </p>
          ) : (
            <TableWrap>
              <thead className="bg-brand-50/60">
                <tr>
                  <th className="table-th">Pedido</th>
                  <th className="table-th">Cliente</th>
                  <th className="table-th">Total</th>
                  <th className="table-th">Estado</th>
                  <th className="table-th">Pago</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-brand-50">
                {data.recent_orders.map((order) => (
                  <tr key={order.id} className="hover:bg-brand-50/40">
                    <td className="table-td">
                      <Link to={`/admin/pedidos?order=${order.id}`} className="font-bold text-brand-700 hover:underline">
                        {order.code}
                      </Link>
                      <p className="text-[11px] text-ink-soft">{formatShortDate(order.created_at)}</p>
                    </td>
                    <td className="table-td text-sm">{order.customer_name}</td>
                    <td className="table-td font-bold">{formatMoney(order.total_cents, settings)}</td>
                    <td className="table-td">
                      <StatusBadge status={order.status} />
                    </td>
                    <td className="table-td">
                      <PaymentBadge status={order.payment_status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </TableWrap>
          )}
        </AdminSection>
      </div>

      <div className="flex flex-wrap gap-3">
        <Link to="/admin/productos" className="btn-secondary btn-sm">
          <Package className="size-4" /> Gestionar productos
        </Link>
        <Link to="/admin/pedidos" className="btn-secondary btn-sm">
          <ShoppingCart className="size-4" /> Bandeja de pedidos
        </Link>
      </div>
    </div>
  );
}
