import { useCallback, useEffect, useMemo, useState } from "react";
import type { FormEvent } from "react";
import { useSearchParams } from "react-router-dom";
import {
  Banknote,
  CheckCircle2,
  Clock,
  Eye,
  MapPin,
  Package,
  RefreshCw,
  Search,
  Store,
  Truck,
  UserRound,
  XCircle,
} from "lucide-react";
import { AdminPageHeader, AdminSection, AdminTabs, InlineLoader, TableWrap } from "../../components/admin";
import { EmptyState, ErrorState, Modal, PaymentBadge, StatusBadge } from "../../components/ui";
import { useStore } from "../../context/StoreContext";
import { useToast } from "../../context/ToastContext";
import { api, errorMessage } from "../../lib/api";
import {
  adminNextStatuses,
  formatDate,
  formatMoney,
  FULFILLMENT_LABELS,
  ORDER_STATUS_LABELS,
  PAYMENT_METHOD_LABELS,
} from "../../lib/format";
import type { Order, OrderStatus } from "../../types";

const STATUS_TABS: { value: OrderStatus | ""; label: string }[] = [
  { value: "", label: "Todos" },
  { value: "PENDING", label: "Pendientes" },
  { value: "CONFIRMED", label: "Confirmados" },
  { value: "PREPARING", label: "En preparación" },
  { value: "READY", label: "Listos" },
  { value: "OUT_FOR_DELIVERY", label: "En camino" },
  { value: "DELIVERED", label: "Entregados" },
  { value: "CANCELLED", label: "Cancelados" },
];

const NEXT_ACTION_LABELS: Record<OrderStatus, string> = {
  PENDING: "Volver a pendiente",
  CONFIRMED: "Confirmar pedido",
  PREPARING: "Iniciar preparación",
  READY: "Marcar como listo",
  OUT_FOR_DELIVERY: "Enviar a domicilio",
  DELIVERED: "Marcar como entregado",
  CANCELLED: "Cancelar pedido",
};

export function AdminOrders() {
  const { settings } = useStore();
  const toast = useToast();
  const [searchParams, setSearchParams] = useSearchParams();

  const statusFilter = (searchParams.get("status") ?? "") as OrderStatus | "";
  const selectedOrderParam = searchParams.get("order");
  const selectedId = selectedOrderParam ? Number(selectedOrderParam) : null;

  const [orders, setOrders] = useState<Order[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [searchInput, setSearchInput] = useState(searchParams.get("q") ?? "");
  const q = searchParams.get("q") ?? "";

  const [detail, setDetail] = useState<Order | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState<string | null>(null);
  const [note, setNote] = useState("");
  const [acting, setActing] = useState(false);

  const updateParams = useCallback(
    (changes: Record<string, string | null>) => {
      const next = new URLSearchParams(searchParams);
      for (const [key, value] of Object.entries(changes)) {
        if (value === null || value === "") next.delete(key);
        else next.set(key, value);
      }
      setSearchParams(next, { replace: true });
    },
    [searchParams, setSearchParams],
  );

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams({ limit: "200" });
      if (statusFilter) params.set("status", statusFilter);
      if (q) params.set("q", q);
      setOrders(await api<Order[]>(`/admin/orders?${params.toString()}`));
    } catch (err) {
      setError(errorMessage(err, "No se pudieron cargar los pedidos."));
    } finally {
      setLoading(false);
    }
  }, [statusFilter, q]);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    setSearchInput(q);
  }, [q]);

  const loadDetail = useCallback(async (id: number) => {
    setDetailLoading(true);
    setDetailError(null);
    setDetail(null);
    setNote("");
    try {
      setDetail(await api<Order>(`/admin/orders/${id}`));
    } catch (err) {
      setDetailError(errorMessage(err, "No se pudo cargar el pedido."));
    } finally {
      setDetailLoading(false);
    }
  }, []);

  useEffect(() => {
    if (selectedId && Number.isFinite(selectedId)) {
      void loadDetail(selectedId);
    } else {
      setDetail(null);
    }
  }, [selectedId, loadDetail]);

  const openOrder = (order: Order) => updateParams({ order: String(order.id) });
  const closeOrder = () => updateParams({ order: null });

  const submitSearch = (event: FormEvent) => {
    event.preventDefault();
    updateParams({ q: searchInput.trim() || null });
  };

  const transition = async (nextStatus: OrderStatus) => {
    if (!detail) return;
    if (nextStatus === "CANCELLED" && !window.confirm("¿Confirmas la cancelación de este pedido? El stock se devolverá al inventario.")) {
      return;
    }
    setActing(true);
    try {
      const updated = await api<Order>(`/admin/orders/${detail.id}/status`, {
        method: "POST",
        body: { status: nextStatus, note: note.trim() || null },
      });
      setDetail(updated);
      setNote("");
      toast.success(`Pedido ${updated.code}: ${ORDER_STATUS_LABELS[updated.status].toLowerCase()}.`);
      void load();
    } catch (err) {
      toast.error(errorMessage(err, "No se pudo cambiar el estado del pedido."));
    } finally {
      setActing(false);
    }
  };

  const markPaid = async () => {
    if (!detail) return;
    setActing(true);
    try {
      const updated = await api<Order>(`/admin/orders/${detail.id}/payment`, {
        method: "POST",
        body: { note: note.trim() || null },
      });
      setDetail(updated);
      setNote("");
      toast.success(`Pago del pedido ${updated.code} registrado.`);
      void load();
    } catch (err) {
      toast.error(errorMessage(err, "No se pudo registrar el pago."));
    } finally {
      setActing(false);
    }
  };

  const statusCounts = useMemo(() => {
    const counts: Record<string, number> = { "": orders.length };
    for (const order of orders) counts[order.status] = (counts[order.status] ?? 0) + 1;
    return counts;
  }, [orders]);

  const nextStatuses = detail ? adminNextStatuses(detail) : [];
  const canMarkPaid = detail && detail.payment_status === "PENDING" && detail.status !== "CANCELLED";

  return (
    <div className="space-y-5">
      <AdminPageHeader
        title="Pedidos"
        description="Revisa los pedidos entrantes, avanza su estado y registra pagos en efectivo o transferencia."
        actions={
          <button type="button" className="btn-secondary btn-sm" onClick={() => void load()}>
            <RefreshCw className={`size-4 ${loading ? "animate-spin" : ""}`} /> Actualizar
          </button>
        }
      />

      <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <AdminTabs
          tabs={STATUS_TABS.map((tab) => ({
            ...tab,
            count: statusFilter === "" && !q ? statusCounts[tab.value] : undefined,
          }))}
          value={statusFilter}
          onChange={(value) => updateParams({ status: value || null, order: null })}
        />
        <form onSubmit={submitSearch} className="relative w-full lg:max-w-xs">
          <Search className="pointer-events-none absolute top-1/2 left-3.5 size-4 -translate-y-1/2 text-ink-soft/60" />
          <input
            type="search"
            value={searchInput}
            onChange={(event) => setSearchInput(event.target.value)}
            placeholder="Buscar por código, cliente o correo…"
            aria-label="Buscar pedidos"
            className="input rounded-full py-2 pr-20 pl-9 text-sm"
          />
          <button type="submit" className="btn-primary btn-sm absolute top-1/2 right-1 -translate-y-1/2">
            Buscar
          </button>
        </form>
      </div>

      <AdminSection bodyClassName="p-0">
        {error ? (
          <div className="p-5">
            <ErrorState message={error} onRetry={() => void load()} />
          </div>
        ) : loading ? (
          <InlineLoader label="Cargando pedidos…" />
        ) : orders.length === 0 ? (
          <EmptyState
            icon={<Package className="size-7" />}
            title="No hay pedidos para mostrar"
            description={
              q || statusFilter
                ? "Prueba con otro filtro o término de búsqueda."
                : "Cuando tus clientes hagan su primer pedido aparecerá aquí."
            }
          />
        ) : (
          <TableWrap>
            <thead className="bg-brand-50/60">
              <tr>
                <th className="table-th">Pedido</th>
                <th className="table-th">Cliente</th>
                <th className="table-th">Entrega</th>
                <th className="table-th">Total</th>
                <th className="table-th">Estado</th>
                <th className="table-th">Pago</th>
                <th className="table-th text-right">Acción</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-brand-50">
              {orders.map((order) => (
                <tr key={order.id} className="hover:bg-brand-50/40">
                  <td className="table-td">
                    <p className="font-extrabold text-ink">{order.code}</p>
                    <p className="text-[11px] text-ink-soft">{formatDate(order.created_at)}</p>
                  </td>
                  <td className="table-td">
                    <p className="font-semibold text-ink">{order.customer.name}</p>
                    <p className="text-[11px] text-ink-soft">{order.customer.email}</p>
                  </td>
                  <td className="table-td">
                    <span className="text-xs font-medium text-ink-soft">
                      {order.fulfillment_type === "DELIVERY" ? "🛵 Domicilio" : "🏪 Recogida"} ·{" "}
                      {order.item_count} {order.item_count === 1 ? "ítem" : "ítems"}
                    </span>
                  </td>
                  <td className="table-td font-extrabold text-brand-800">
                    {formatMoney(order.total_cents, settings)}
                  </td>
                  <td className="table-td">
                    <StatusBadge status={order.status} />
                  </td>
                  <td className="table-td">
                    <PaymentBadge status={order.payment_status} />
                  </td>
                  <td className="table-td text-right">
                    <button type="button" className="btn-secondary btn-sm" onClick={() => openOrder(order)}>
                      <Eye className="size-3.5" /> Gestionar
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </TableWrap>
        )}
      </AdminSection>

      <Modal
        open={Boolean(selectedId)}
        onClose={closeOrder}
        title={detail ? `Pedido ${detail.code}` : "Detalle del pedido"}
        size="xl"
      >
        {detailLoading ? (
          <InlineLoader label="Cargando pedido…" />
        ) : detailError ? (
          <ErrorState message={detailError} onRetry={() => selectedId && void loadDetail(selectedId)} />
        ) : detail ? (
          <div className="space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-brand-50/70 p-4">
              <div className="flex flex-wrap items-center gap-2">
                <StatusBadge status={detail.status} />
                <PaymentBadge status={detail.payment_status} />
                <span className="pill bg-white text-ink-soft">
                  {FULFILLMENT_LABELS[detail.fulfillment_type]}
                </span>
              </div>
              <span className="text-xl font-black text-brand-800">
                {formatMoney(detail.total_cents, settings)}
              </span>
            </div>

            <div className="grid gap-4 md:grid-cols-3">
              <div className="rounded-2xl border border-brand-100 p-4">
                <p className="flex items-center gap-1.5 text-[11px] font-bold tracking-wide text-ink-soft uppercase">
                  <UserRound className="size-3.5" /> Cliente
                </p>
                <p className="mt-2 text-sm font-bold text-ink">{detail.customer.name}</p>
                <p className="text-xs text-ink-soft">{detail.customer.email}</p>
                {detail.customer.phone ? (
                  <p className="text-xs text-ink-soft">Tel. {detail.customer.phone}</p>
                ) : null}
              </div>

              <div className="rounded-2xl border border-brand-100 p-4">
                <p className="flex items-center gap-1.5 text-[11px] font-bold tracking-wide text-ink-soft uppercase">
                  {detail.fulfillment_type === "DELIVERY" ? (
                    <Truck className="size-3.5" />
                  ) : (
                    <Store className="size-3.5" />
                  )}
                  {detail.fulfillment_type === "DELIVERY" ? "Entrega" : "Recogida"}
                </p>
                {detail.fulfillment_type === "DELIVERY" ? (
                  <>
                    <p className="mt-2 text-sm font-bold text-ink">{detail.address_recipient}</p>
                    <p className="flex items-start gap-1 text-xs text-ink-soft">
                      <MapPin className="mt-0.5 size-3.5 shrink-0" />
                      <span>
                        {detail.address_line1}, {detail.address_city}
                      </span>
                    </p>
                    <p className="text-xs text-ink-soft">Tel. {detail.address_phone}</p>
                    {detail.address_notes ? (
                      <p className="mt-1 text-xs text-ink-soft italic">{detail.address_notes}</p>
                    ) : null}
                  </>
                ) : (
                  <p className="mt-2 text-sm text-ink-soft">
                    El cliente recoge en tienda. Avisa cuando el pedido esté listo.
                  </p>
                )}
              </div>

              <div className="rounded-2xl border border-brand-100 p-4">
                <p className="flex items-center gap-1.5 text-[11px] font-bold tracking-wide text-ink-soft uppercase">
                  <Banknote className="size-3.5" /> Pago
                </p>
                <p className="mt-2 text-sm font-bold text-ink">
                  {PAYMENT_METHOD_LABELS[detail.payment_method]}
                </p>
                <p className="text-xs text-ink-soft">
                  Creado el {formatDate(detail.created_at)}
                </p>
                {detail.delivered_at ? (
                  <p className="text-xs text-ink-soft">Entregado el {formatDate(detail.delivered_at)}</p>
                ) : null}
              </div>
            </div>

            {detail.notes ? (
              <div className="rounded-2xl border border-sun-200 bg-sun-50 p-4 text-sm text-ink">
                <span className="font-bold">Notas del cliente: </span>
                {detail.notes}
              </div>
            ) : null}

            {detail.status === "CANCELLED" ? (
              <div className="flex items-start gap-2.5 rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
                <XCircle className="mt-0.5 size-5 shrink-0" />
                <div>
                  <p className="font-bold">Pedido cancelado</p>
                  <p className="text-xs">
                    {detail.cancellation_reason ?? "Sin motivo registrado"} ·{" "}
                    {formatDate(detail.cancelled_at)}
                  </p>
                </div>
              </div>
            ) : null}

            <div className="grid gap-5 lg:grid-cols-[1.25fr_1fr]">
              <div className="rounded-2xl border border-brand-100 p-4">
                <p className="text-sm font-extrabold text-ink">Productos</p>
                <ul className="mt-3 divide-y divide-brand-50">
                  {detail.items.map((item) => (
                    <li key={item.id} className="flex items-center justify-between gap-3 py-2 text-sm">
                      <div className="min-w-0">
                        <p className="truncate font-semibold text-ink">{item.product_name}</p>
                        <p className="text-xs text-ink-soft">
                          {item.quantity} × {formatMoney(item.unit_price_cents, settings)}
                        </p>
                      </div>
                      <span className="font-bold text-ink">
                        {formatMoney(item.line_total_cents, settings)}
                      </span>
                    </li>
                  ))}
                </ul>
                <dl className="mt-3 space-y-1.5 border-t border-brand-100 pt-3 text-sm">
                  <div className="flex justify-between">
                    <dt className="text-ink-soft">Subtotal</dt>
                    <dd className="font-semibold">{formatMoney(detail.subtotal_cents, settings)}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-ink-soft">Envío</dt>
                    <dd className="font-semibold">{formatMoney(detail.delivery_fee_cents, settings)}</dd>
                  </div>
                  <div className="flex justify-between border-t border-brand-100 pt-2 text-base font-extrabold">
                    <dt>Total</dt>
                    <dd className="text-brand-800">{formatMoney(detail.total_cents, settings)}</dd>
                  </div>
                </dl>
              </div>

              <div className="rounded-2xl border border-brand-100 p-4">
                <p className="flex items-center gap-1.5 text-sm font-extrabold text-ink">
                  <Clock className="size-4 text-brand-600" /> Historial
                </p>
                <ol className="mt-3 space-y-3">
                  {detail.history.map((event) => (
                    <li key={event.id} className="relative border-l-2 border-brand-100 pl-4">
                      <span className="absolute top-1 -left-[5px] size-2 rounded-full bg-brand-500" />
                      <p className="text-xs font-bold text-ink">
                        {event.from_status
                          ? `${ORDER_STATUS_LABELS[event.from_status]} → ${ORDER_STATUS_LABELS[event.to_status]}`
                          : `Creado como ${ORDER_STATUS_LABELS[event.to_status]}`}
                      </p>
                      <p className="text-[11px] text-ink-soft">{formatDate(event.created_at)}</p>
                      {event.note ? (
                        <p className="mt-0.5 text-xs text-ink-soft italic">“{event.note}”</p>
                      ) : null}
                    </li>
                  ))}
                </ol>
              </div>
            </div>

            {detail.status !== "CANCELLED" && detail.status !== "DELIVERED" ? (
              <div className="rounded-2xl border border-brand-100 bg-brand-50/40 p-4">
                <label htmlFor="order-note" className="label">
                  Nota para el historial (opcional)
                </label>
                <input
                  id="order-note"
                  className="input"
                  value={note}
                  maxLength={300}
                  onChange={(event) => setNote(event.target.value)}
                  placeholder="Ej.: cliente confirmó por teléfono, pago verificado…"
                />
                <div className="mt-3 flex flex-wrap items-center gap-2">
                  {nextStatuses.map((status) => (
                    <button
                      key={status}
                      type="button"
                      disabled={acting}
                      onClick={() => void transition(status)}
                      className={
                        status === "CANCELLED"
                          ? "btn-danger btn-sm"
                          : status === "CONFIRMED" || status === "OUT_FOR_DELIVERY" || status === "DELIVERED"
                            ? "btn-primary btn-sm"
                            : "btn-orange btn-sm"
                      }
                    >
                      {status === "DELIVERED" ? (
                        <CheckCircle2 className="size-4" />
                      ) : status === "CANCELLED" ? (
                        <XCircle className="size-4" />
                      ) : null}
                      {NEXT_ACTION_LABELS[status]}
                    </button>
                  ))}
                  {canMarkPaid ? (
                    <button
                      type="button"
                      disabled={acting}
                      onClick={() => void markPaid()}
                      className="btn-secondary btn-sm"
                    >
                      <Banknote className="size-4" /> Registrar pago recibido
                    </button>
                  ) : null}
                </div>
              </div>
            ) : detail.status === "DELIVERED" && detail.payment_status === "PENDING" ? (
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-sun-200 bg-sun-50 p-4">
                <p className="text-sm font-medium text-sun-600">
                  El pedido fue entregado pero el pago sigue pendiente. Regístralo cuando lo recibas.
                </p>
                <button
                  type="button"
                  disabled={acting}
                  onClick={() => void markPaid()}
                  className="btn-primary btn-sm"
                >
                  <Banknote className="size-4" /> Registrar pago recibido
                </button>
              </div>
            ) : null}
          </div>
        ) : null}
      </Modal>
    </div>
  );
}
