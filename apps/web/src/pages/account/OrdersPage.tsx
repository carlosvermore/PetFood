import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Package } from "lucide-react";
import { EmptyState, ErrorState, PageLoader, PaymentBadge, StatusBadge } from "../../components/ui";
import { useStore } from "../../context/StoreContext";
import { api, errorMessage } from "../../lib/api";
import { formatDate, formatMoney, FULFILLMENT_LABELS } from "../../lib/format";
import type { Order } from "../../types";

export function OrdersPage() {
  const { settings } = useStore();
  const [orders, setOrders] = useState<Order[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setOrders(await api<Order[]>("/orders"));
    } catch (err) {
      setError(errorMessage(err, "No se pudieron cargar tus pedidos."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <div>
      <span className="eyebrow">Historial</span>
      <h1 className="mt-3 text-2xl font-black tracking-tight text-ink sm:text-3xl">Mis pedidos</h1>
      <p className="mt-1 text-sm text-ink-soft">
        Revisa el estado de tus compras, su historial y vuelve a pedir cuando quieras.
      </p>

      <div className="mt-6">
        {error ? (
          <ErrorState message={error} onRetry={() => void load()} />
        ) : loading ? (
          <PageLoader label="Cargando tus pedidos…" />
        ) : orders.length === 0 ? (
          <EmptyState
            title="Aún no tienes pedidos"
            description="Cuando hagas tu primera compra aparecerá aquí con su estado actualizado."
            icon={<Package className="size-7" />}
            action={
              <Link to="/tienda" className="btn-primary">
                Explorar productos <ArrowRight className="size-4" />
              </Link>
            }
          />
        ) : (
          <ul className="space-y-4">
            {orders.map((order) => (
              <li key={order.id}>
                <Link
                  to={`/cuenta/pedidos/${order.id}`}
                  className="card block p-5 transition hover:-translate-y-0.5 hover:border-brand-300 hover:shadow-soft"
                >
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <p className="text-base font-extrabold text-ink">{order.code}</p>
                      <p className="mt-0.5 text-xs text-ink-soft">
                        {formatDate(order.created_at)} · {FULFILLMENT_LABELS[order.fulfillment_type]}
                      </p>
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      <StatusBadge status={order.status} />
                      <PaymentBadge status={order.payment_status} />
                    </div>
                  </div>
                  <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-brand-50 pt-4">
                    <div className="flex flex-wrap gap-1.5 text-xs text-ink-soft">
                      {order.items.slice(0, 2).map((item) => (
                        <span key={item.id} className="rounded-full bg-brand-50 px-2.5 py-1 font-medium">
                          {item.quantity} × {item.product_name}
                        </span>
                      ))}
                      {order.items.length > 2 ? (
                        <span className="rounded-full bg-brand-50 px-2.5 py-1 font-medium">
                          +{order.items.length - 2} más
                        </span>
                      ) : null}
                    </div>
                    <div className="flex items-center gap-3">
                      <span className="text-lg font-black text-brand-800">
                        {formatMoney(order.total_cents, settings)}
                      </span>
                      <ArrowRight className="size-4 text-brand-600" />
                    </div>
                  </div>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
