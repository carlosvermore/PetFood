import { useCallback, useEffect, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import {
  ArrowLeft,
  Banknote,
  Check,
  Clock,
  MapPin,
  MessageSquareText,
  Package,
  Store,
  Truck,
  X,
} from "lucide-react";
import { ErrorState, Modal, PageLoader, PaymentBadge, StatusBadge } from "../../components/ui";
import { useStore } from "../../context/StoreContext";
import { useToast } from "../../context/ToastContext";
import { api, errorMessage } from "../../lib/api";
import {
  formatDate,
  formatMoney,
  FULFILLMENT_LABELS,
  ORDER_STATUS_LABELS,
  PAYMENT_METHOD_LABELS,
} from "../../lib/format";
import type { Order, OrderStatus } from "../../types";

interface LocationState {
  justCreated?: boolean;
}

function timelineSteps(order: Order): OrderStatus[] {
  const base: OrderStatus[] = ["PENDING", "CONFIRMED", "PREPARING", "READY"];
  if (order.fulfillment_type === "DELIVERY") base.push("OUT_FOR_DELIVERY");
  base.push("DELIVERED");
  return base;
}

export function OrderDetailPage() {
  const { orderId = "" } = useParams();
  const location = useLocation();
  const justCreated = Boolean((location.state as LocationState | null)?.justCreated);
  const { settings } = useStore();
  const toast = useToast();

  const [order, setOrder] = useState<Order | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [cancelOpen, setCancelOpen] = useState(false);
  const [reason, setReason] = useState("");
  const [cancelling, setCancelling] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setOrder(await api<Order>(`/orders/${orderId}`));
    } catch (err) {
      setError(errorMessage(err, "No se pudo cargar el pedido."));
    } finally {
      setLoading(false);
    }
  }, [orderId]);

  useEffect(() => {
    void load();
  }, [load]);

  const cancelOrder = async () => {
    setCancelling(true);
    try {
      const updated = await api<Order>(`/orders/${orderId}/cancel`, {
        method: "POST",
        body: { reason: reason.trim() || null },
      });
      setOrder(updated);
      setCancelOpen(false);
      toast.success("Tu pedido fue cancelado y el stock quedó disponible nuevamente.");
    } catch (err) {
      toast.error(errorMessage(err, "No se pudo cancelar el pedido."));
    } finally {
      setCancelling(false);
    }
  };

  if (loading) return <PageLoader label="Cargando pedido…" />;
  if (error || !order) return <ErrorState message={error ?? "Pedido no encontrado"} onRetry={() => void load()} />;

  const steps = timelineSteps(order);
  const cancelled = order.status === "CANCELLED";
  const currentIndex = steps.indexOf(order.status);
  const historyByStatus = new Map<OrderStatus, string>();
  for (const event of order.history) {
    if (!historyByStatus.has(event.to_status)) historyByStatus.set(event.to_status, event.created_at);
  }

  return (
    <div>
      <Link to="/cuenta/pedidos" className="link inline-flex items-center gap-1.5 text-sm">
        <ArrowLeft className="size-4" /> Volver a mis pedidos
      </Link>

      {justCreated ? (
        <div className="mt-4 flex items-start gap-3 rounded-3xl border border-emerald-200 bg-emerald-50 p-5">
          <span className="flex size-10 shrink-0 items-center justify-center rounded-full bg-emerald-500 text-white">
            <Check className="size-5" />
          </span>
          <div>
            <p className="font-extrabold text-emerald-900">¡Gracias por tu pedido!</p>
            <p className="mt-0.5 text-sm text-emerald-800">
              Lo recibimos correctamente. La tienda lo revisará y confirmará en breve; aquí podrás
              seguir cada cambio de estado.
            </p>
          </div>
        </div>
      ) : null}

      <div className="card mt-5 overflow-hidden">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-brand-100 p-6">
          <div>
            <span className="eyebrow">Pedido</span>
            <h1 className="mt-2 text-2xl font-black tracking-tight text-ink">{order.code}</h1>
            <p className="mt-1 flex items-center gap-1.5 text-sm text-ink-soft">
              <Clock className="size-4" /> Creado el {formatDate(order.created_at)}
            </p>
          </div>
          <div className="flex flex-col items-start gap-2 sm:items-end">
            <div className="flex flex-wrap gap-2">
              <StatusBadge status={order.status} />
              <PaymentBadge status={order.payment_status} />
            </div>
            <span className="text-2xl font-black text-brand-800">
              {formatMoney(order.total_cents, settings)}
            </span>
          </div>
        </div>

        {/* Seguimiento */}
        <div className="p-6">
          {cancelled ? (
            <div className="flex items-start gap-3 rounded-2xl border border-rose-200 bg-rose-50 p-4">
              <X className="mt-0.5 size-5 shrink-0 text-rose-600" />
              <div>
                <p className="font-bold text-rose-900">Pedido cancelado</p>
                <p className="mt-0.5 text-sm text-rose-800">
                  {order.cancellation_reason ?? "Cancelado"} · {formatDate(order.cancelled_at)}
                </p>
                <p className="mt-1 text-xs text-rose-700">
                  Las unidades volvieron al inventario de la tienda.
                </p>
              </div>
            </div>
          ) : (
            <ol className="grid gap-4 sm:grid-cols-3 lg:grid-cols-6">
              {steps.map((step, index) => {
                const done = currentIndex >= 0 && index <= currentIndex;
                const active = index === currentIndex;
                return (
                  <li key={step} className="flex gap-3 sm:flex-col sm:gap-2">
                    <div className="flex items-center gap-2 sm:w-full">
                      <span
                        className={`flex size-8 shrink-0 items-center justify-center rounded-full text-xs font-bold ${
                          done ? "bg-brand-600 text-white" : "bg-brand-50 text-ink-soft"
                        } ${active ? "ring-4 ring-brand-100" : ""}`}
                      >
                        {done ? <Check className="size-4" /> : index + 1}
                      </span>
                      {index < steps.length - 1 ? (
                        <span className={`hidden h-1 flex-1 rounded-full sm:block ${index < currentIndex ? "bg-brand-500" : "bg-brand-100"}`} />
                      ) : null}
                    </div>
                    <div>
                      <p className={`text-sm font-bold ${done ? "text-ink" : "text-ink-soft"}`}>
                        {ORDER_STATUS_LABELS[step]}
                      </p>
                      {done && historyByStatus.get(step) ? (
                        <p className="text-[11px] text-ink-soft">{formatDate(historyByStatus.get(step))}</p>
                      ) : (
                        <p className="text-[11px] text-ink-soft/70">Pendiente</p>
                      )}
                    </div>
                  </li>
                );
              })}
            </ol>
          )}

          {order.status === "PENDING" ? (
            <div className="mt-6 flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-brand-50 p-4">
              <p className="text-sm text-ink-soft">
                ¿Cambiaste de opinión? Aún puedes cancelar sin costo mientras el pedido esté pendiente.
              </p>
              <button type="button" className="btn-danger btn-sm" onClick={() => setCancelOpen(true)}>
                Cancelar pedido
              </button>
            </div>
          ) : null}
        </div>
      </div>

      <div className="mt-6 grid items-start gap-6 lg:grid-cols-[1fr_340px]">
        <section className="card p-6">
          <h2 className="flex items-center gap-2 text-lg font-extrabold text-ink">
            <Package className="size-5 text-brand-700" /> Productos
          </h2>
          <ul className="mt-4 divide-y divide-brand-50">
            {order.items.map((item) => (
              <li key={item.id} className="flex items-center justify-between gap-4 py-3">
                <div className="min-w-0">
                  <p className="font-semibold text-ink">{item.product_name}</p>
                  <p className="text-xs text-ink-soft">
                    {item.quantity} × {formatMoney(item.unit_price_cents, settings)}
                  </p>
                </div>
                <span className="font-bold text-ink">{formatMoney(item.line_total_cents, settings)}</span>
              </li>
            ))}
          </ul>
          <dl className="mt-3 space-y-2 border-t border-brand-100 pt-4 text-sm">
            <div className="flex justify-between">
              <dt className="text-ink-soft">Subtotal</dt>
              <dd className="font-semibold">{formatMoney(order.subtotal_cents, settings)}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-ink-soft">Envío</dt>
              <dd className="font-semibold">
                {order.delivery_fee_cents > 0 ? formatMoney(order.delivery_fee_cents, settings) : "Sin costo"}
              </dd>
            </div>
            <div className="flex items-baseline justify-between border-t border-brand-100 pt-3">
              <dt className="text-base font-extrabold text-ink">Total</dt>
              <dd className="text-xl font-black text-brand-800">{formatMoney(order.total_cents, settings)}</dd>
            </div>
          </dl>
        </section>

        <div className="space-y-6">
          <section className="card p-6">
            <h2 className="flex items-center gap-2 text-lg font-extrabold text-ink">
              {order.fulfillment_type === "DELIVERY" ? (
                <Truck className="size-5 text-brand-700" />
              ) : (
                <Store className="size-5 text-brand-700" />
              )}
              {FULFILLMENT_LABELS[order.fulfillment_type]}
            </h2>
            {order.fulfillment_type === "DELIVERY" ? (
              <address className="mt-3 text-sm not-italic">
                <p className="font-bold text-ink">{order.address_recipient}</p>
                <p className="mt-1 flex items-start gap-1.5 text-ink-soft">
                  <MapPin className="mt-0.5 size-4 shrink-0" />
                  <span>
                    {order.address_line1}, {order.address_city}
                  </span>
                </p>
                <p className="text-ink-soft">Tel. {order.address_phone}</p>
                {order.address_notes ? (
                  <p className="mt-1 text-xs text-ink-soft italic">{order.address_notes}</p>
                ) : null}
              </address>
            ) : (
              <div className="mt-3 text-sm text-ink-soft">
                <p className="font-bold text-ink">Recoge en {settings.store_name}</p>
                <p className="mt-1">{settings.address}</p>
                <p className="mt-1">Tel. {settings.phone}</p>
                <p className="mt-2 rounded-2xl bg-brand-50 p-3 text-xs">
                  Te avisaremos cuando tu pedido esté listo para recoger. Presenta tu código de pedido.
                </p>
              </div>
            )}
          </section>

          <section className="card p-6">
            <h2 className="flex items-center gap-2 text-lg font-extrabold text-ink">
              <Banknote className="size-5 text-brand-700" /> Pago
            </h2>
            <dl className="mt-3 space-y-2 text-sm">
              <div className="flex justify-between">
                <dt className="text-ink-soft">Método</dt>
                <dd className="font-semibold text-ink">{PAYMENT_METHOD_LABELS[order.payment_method]}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-ink-soft">Estado</dt>
                <dd><PaymentBadge status={order.payment_status} /></dd>
              </div>
            </dl>
            <p className="mt-3 text-xs text-ink-soft">
              {order.payment_method === "CASH"
                ? order.fulfillment_type === "DELIVERY"
                  ? "Paga en efectivo al recibir tu pedido."
                  : "Paga en efectivo al recoger en tienda."
                : order.payment_status === "PAID"
                  ? "Transferencia verificada por la tienda."
                  : "La tienda te compartirá los datos para realizar la transferencia y confirmará el pago al verificarlo."}
            </p>
          </section>

          {order.notes ? (
            <section className="card p-6">
              <h2 className="flex items-center gap-2 text-sm font-extrabold text-ink">
                <MessageSquareText className="size-4.5 text-brand-700" /> Notas del pedido
              </h2>
              <p className="mt-2 text-sm text-ink-soft">{order.notes}</p>
            </section>
          ) : null}
        </div>
      </div>

      <Modal
        open={cancelOpen}
        onClose={() => setCancelOpen(false)}
        title="Cancelar pedido"
        size="sm"
        footer={
          <>
            <button type="button" className="btn-ghost" onClick={() => setCancelOpen(false)}>
              Conservar pedido
            </button>
            <button type="button" className="btn-danger" disabled={cancelling} onClick={() => void cancelOrder()}>
              {cancelling ? "Cancelando…" : "Sí, cancelar pedido"}
            </button>
          </>
        }
      >
        <p className="text-sm text-ink-soft">
          Esta acción no se puede deshacer. Los productos volverán al inventario y no se realizará
          ningún cobro.
        </p>
        <label htmlFor="cancel-reason" className="label mt-4">
          Motivo (opcional)
        </label>
        <textarea
          id="cancel-reason"
          className="input min-h-24"
          maxLength={300}
          value={reason}
          onChange={(event) => setReason(event.target.value)}
          placeholder="Ej.: hice el pedido por error…"
        />
      </Modal>
    </div>
  );
}
