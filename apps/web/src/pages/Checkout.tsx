import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Banknote,
  Building2,
  Check,
  CreditCard,
  Home,
  MapPin,
  PackageCheck,
  Plus,
  ShoppingBag,
  Store,
  Truck,
} from "lucide-react";
import { EmptyState, FieldError, PageLoader } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { useCart } from "../context/CartContext";
import { useStore } from "../context/StoreContext";
import { useToast } from "../context/ToastContext";
import { api, ApiError, errorMessage } from "../lib/api";
import { formatMoney } from "../lib/format";
import type { Address, AddressInput, FulfillmentType, Order, OrderCreateInput, PaymentMethod } from "../types";

const EMPTY_ADDRESS: AddressInput = {
  label: "Casa",
  recipient_name: "",
  phone: "",
  line1: "",
  city: "Bogotá",
  notes: "",
  is_default: false,
};

function newIdempotencyKey(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return `web-${crypto.randomUUID()}`;
  }
  return `web-${Date.now()}-${Math.random().toString(36).slice(2, 12)}`;
}

export function CheckoutPage() {
  const { user } = useAuth();
  const { items, subtotalCents, clear } = useCart();
  const { settings } = useStore();
  const toast = useToast();
  const navigate = useNavigate();

  const [addresses, setAddresses] = useState<Address[]>([]);
  const [loading, setLoading] = useState(true);
  const [fulfillment, setFulfillment] = useState<FulfillmentType>(
    settings.delivery_enabled ? "DELIVERY" : "PICKUP",
  );
  const [paymentMethod, setPaymentMethod] = useState<PaymentMethod>("CASH");
  const [selectedAddressId, setSelectedAddressId] = useState<number | null>(null);
  const [notes, setNotes] = useState("");
  const [showAddressForm, setShowAddressForm] = useState(false);
  const [addressForm, setAddressForm] = useState<AddressInput>({ ...EMPTY_ADDRESS, recipient_name: user?.name ?? "", phone: user?.phone ?? "" });
  const [addressErrors, setAddressErrors] = useState<Record<string, string>>({});
  const [savingAddress, setSavingAddress] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const idempotencyKey = useRef<string>(newIdempotencyKey());

  const loadAddresses = useCallback(async () => {
    try {
      const data = await api<Address[]>("/addresses");
      setAddresses(data);
      const preferred = data.find((item) => item.is_default) ?? data[0];
      setSelectedAddressId((current) => current ?? preferred?.id ?? null);
      if (data.length === 0) setShowAddressForm(true);
    } catch (err) {
      toast.error(errorMessage(err, "No se pudieron cargar tus direcciones."));
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    void loadAddresses();
  }, [loadAddresses]);

  useEffect(() => {
    if (!settings.delivery_enabled) setFulfillment("PICKUP");
    else if (!settings.pickup_enabled) setFulfillment("DELIVERY");
  }, [settings.delivery_enabled, settings.pickup_enabled]);

  const deliveryFee = fulfillment === "DELIVERY" ? settings.delivery_fee_cents : 0;
  const totalCents = subtotalCents + deliveryFee;

  const itemCount = useMemo(() => items.reduce((sum, item) => sum + item.quantity, 0), [items]);

  const saveAddress = async (event: FormEvent) => {
    event.preventDefault();
    setSavingAddress(true);
    setAddressErrors({});
    try {
      const created = await api<Address>("/addresses", {
        method: "POST",
        body: { ...addressForm, notes: addressForm.notes?.trim() || null },
      });
      const refreshed = await api<Address[]>("/addresses");
      setAddresses(refreshed);
      setSelectedAddressId(created.id);
      setShowAddressForm(false);
      setAddressForm({ ...EMPTY_ADDRESS, recipient_name: user?.name ?? "", phone: user?.phone ?? "" });
      toast.success("Dirección guardada correctamente.");
    } catch (err) {
      if (err instanceof ApiError) setAddressErrors(err.fieldErrors);
      toast.error(errorMessage(err, "No se pudo guardar la dirección."));
    } finally {
      setSavingAddress(false);
    }
  };

  const submitOrder = async () => {
    setSubmitError(null);
    if (fulfillment === "DELIVERY" && !selectedAddressId) {
      setSubmitError("Selecciona o agrega una dirección de entrega para continuar.");
      return;
    }
    setSubmitting(true);
    try {
      const payload: OrderCreateInput = {
        items: items.map((item) => ({ product_id: item.product.id, quantity: item.quantity })),
        fulfillment_type: fulfillment,
        payment_method: paymentMethod,
        address_id: fulfillment === "DELIVERY" ? selectedAddressId : null,
        notes: notes.trim() || null,
        client_order_id: idempotencyKey.current,
      };
      const order = await api<Order>("/orders", { method: "POST", body: payload });
      clear();
      toast.success(`¡Pedido ${order.code} creado con éxito!`);
      navigate(`/cuenta/pedidos/${order.id}`, { state: { justCreated: true }, replace: true });
    } catch (err) {
      const message = errorMessage(err, "No se pudo crear el pedido. Intenta de nuevo.");
      setSubmitError(message);
      toast.error(message);
      // Si el error es de validación general (no de stock), permitir reintento con nueva clave
      if (err instanceof ApiError && err.status !== 409 && err.status !== 0) {
        idempotencyKey.current = newIdempotencyKey();
      }
    } finally {
      setSubmitting(false);
    }
  };

  if (!loading && items.length === 0) {
    return (
      <div className="container-page py-16">
        <EmptyState
          title="No hay productos para pagar"
          description="Agrega productos al carrito antes de finalizar tu pedido."
          icon={<ShoppingBag className="size-7" />}
          action={
            <Link to="/tienda" className="btn-primary">
              Ir a la tienda
            </Link>
          }
        />
      </div>
    );
  }

  if (loading) return <PageLoader label="Preparando tu checkout…" />;

  return (
    <div className="container-page py-8">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <span className="eyebrow">Último paso</span>
          <h1 className="mt-3 text-3xl font-black tracking-tight text-ink sm:text-4xl">
            Finalizar pedido
          </h1>
        </div>
        <Link to="/carrito" className="link text-sm">
          Volver al carrito
        </Link>
      </div>

      <div className="mt-8 grid items-start gap-8 lg:grid-cols-[1fr_390px]">
        <div className="space-y-6">
          {/* Entrega */}
          <section className="card p-6">
            <h2 className="flex items-center gap-2 text-lg font-extrabold text-ink">
              <span className="flex size-7 items-center justify-center rounded-full bg-brand-700 text-xs font-bold text-white">1</span>
              ¿Cómo quieres recibir tu pedido?
            </h2>
            <div className="mt-5 grid gap-3 sm:grid-cols-2">
              <button
                type="button"
                disabled={!settings.delivery_enabled}
                onClick={() => setFulfillment("DELIVERY")}
                className={`rounded-2xl border-2 p-4 text-left transition disabled:cursor-not-allowed disabled:opacity-45 ${
                  fulfillment === "DELIVERY"
                    ? "border-brand-600 bg-brand-50"
                    : "border-brand-100 bg-white hover:border-brand-300"
                }`}
              >
                <div className="flex items-center justify-between">
                  <Truck className="size-6 text-brand-700" />
                  {fulfillment === "DELIVERY" ? <Check className="size-5 text-brand-700" /> : null}
                </div>
                <p className="mt-3 font-bold text-ink">Entrega a domicilio</p>
                <p className="mt-0.5 text-xs text-ink-soft">
                  {settings.delivery_enabled
                    ? `Envío de ${formatMoney(settings.delivery_fee_cents, settings)}`
                    : "No disponible por el momento"}
                </p>
              </button>
              <button
                type="button"
                disabled={!settings.pickup_enabled}
                onClick={() => setFulfillment("PICKUP")}
                className={`rounded-2xl border-2 p-4 text-left transition disabled:cursor-not-allowed disabled:opacity-45 ${
                  fulfillment === "PICKUP"
                    ? "border-brand-600 bg-brand-50"
                    : "border-brand-100 bg-white hover:border-brand-300"
                }`}
              >
                <div className="flex items-center justify-between">
                  <Store className="size-6 text-brand-700" />
                  {fulfillment === "PICKUP" ? <Check className="size-5 text-brand-700" /> : null}
                </div>
                <p className="mt-3 font-bold text-ink">Recoger en tienda</p>
                <p className="mt-0.5 text-xs text-ink-soft">
                  {settings.pickup_enabled ? "Sin costo de envío" : "No disponible por el momento"}
                </p>
              </button>
            </div>

            {fulfillment === "PICKUP" ? (
              <div className="mt-4 flex items-start gap-3 rounded-2xl bg-brand-50 p-4 text-sm">
                <MapPin className="mt-0.5 size-5 shrink-0 text-brand-700" />
                <div>
                  <p className="font-bold text-ink">Recoge en {settings.store_name}</p>
                  <p className="text-ink-soft">{settings.address}</p>
                  <p className="text-xs text-ink-soft">Te avisaremos cuando tu pedido esté listo.</p>
                </div>
              </div>
            ) : (
              <div className="mt-5 space-y-3">
                <div className="flex items-center justify-between">
                  <p className="text-sm font-bold text-ink">Dirección de entrega</p>
                  {!showAddressForm ? (
                    <button
                      type="button"
                      onClick={() => {
                        setShowAddressForm(true);
                        setAddressForm({ ...EMPTY_ADDRESS, recipient_name: user?.name ?? "", phone: user?.phone ?? "" });
                      }}
                      className="btn-ghost btn-sm"
                    >
                      <Plus className="size-4" /> Nueva dirección
                    </button>
                  ) : null}
                </div>

                {addresses.length > 0 && !showAddressForm ? (
                  <div className="grid gap-3 sm:grid-cols-2">
                    {addresses.map((address) => (
                      <button
                        key={address.id}
                        type="button"
                        onClick={() => setSelectedAddressId(address.id)}
                        className={`rounded-2xl border-2 p-4 text-left transition ${
                          selectedAddressId === address.id
                            ? "border-brand-600 bg-brand-50"
                            : "border-brand-100 hover:border-brand-300"
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="pill bg-white text-brand-800">
                            <Home className="size-3.5" /> {address.label}
                          </span>
                          {address.is_default ? (
                            <span className="text-[10px] font-bold text-brand-700 uppercase">Principal</span>
                          ) : null}
                        </div>
                        <p className="mt-2 text-sm font-bold text-ink">{address.recipient_name}</p>
                        <p className="text-xs text-ink-soft">{address.line1} · {address.city}</p>
                        <p className="text-xs text-ink-soft">Tel. {address.phone}</p>
                        {address.notes ? <p className="mt-1 text-xs text-ink-soft italic">{address.notes}</p> : null}
                      </button>
                    ))}
                  </div>
                ) : null}

                {showAddressForm || addresses.length === 0 ? (
                  <form onSubmit={saveAddress} className="rounded-2xl border border-brand-100 bg-brand-50/40 p-4">
                    {addresses.length === 0 ? (
                      <p className="mb-4 text-sm text-ink-soft">
                        Aún no tienes direcciones guardadas. Agrega una para recibir tu pedido.
                      </p>
                    ) : null}
                    <div className="grid gap-4 sm:grid-cols-2">
                      <div>
                        <label className="label" htmlFor="addr-label">Nombre corto</label>
                        <input id="addr-label" className="input" value={addressForm.label} onChange={(e) => setAddressForm({ ...addressForm, label: e.target.value })} placeholder="Casa, Trabajo…" required />
                        <FieldError message={addressErrors.label} />
                      </div>
                      <div>
                        <label className="label" htmlFor="addr-recipient">Quién recibe</label>
                        <input id="addr-recipient" className="input" value={addressForm.recipient_name} onChange={(e) => setAddressForm({ ...addressForm, recipient_name: e.target.value })} required />
                        <FieldError message={addressErrors.recipient_name} />
                      </div>
                      <div>
                        <label className="label" htmlFor="addr-phone">Teléfono</label>
                        <input id="addr-phone" className="input" value={addressForm.phone} onChange={(e) => setAddressForm({ ...addressForm, phone: e.target.value })} required />
                        <FieldError message={addressErrors.phone} />
                      </div>
                      <div>
                        <label className="label" htmlFor="addr-city">Ciudad</label>
                        <input id="addr-city" className="input" value={addressForm.city} onChange={(e) => setAddressForm({ ...addressForm, city: e.target.value })} required />
                        <FieldError message={addressErrors.city} />
                      </div>
                      <div className="sm:col-span-2">
                        <label className="label" htmlFor="addr-line1">Dirección</label>
                        <input id="addr-line1" className="input" value={addressForm.line1} onChange={(e) => setAddressForm({ ...addressForm, line1: e.target.value })} placeholder="Carrera 45 # 12-34, apto 302" required />
                        <FieldError message={addressErrors.line1} />
                      </div>
                      <div className="sm:col-span-2">
                        <label className="label" htmlFor="addr-notes">Indicaciones (opcional)</label>
                        <input id="addr-notes" className="input" value={addressForm.notes ?? ""} onChange={(e) => setAddressForm({ ...addressForm, notes: e.target.value })} placeholder="Torre, apartamento, referencias…" />
                      </div>
                    </div>
                    <div className="mt-4 flex flex-wrap gap-2">
                      <button type="submit" className="btn-primary btn-sm" disabled={savingAddress}>
                        {savingAddress ? "Guardando…" : "Guardar y usar dirección"}
                      </button>
                      {addresses.length > 0 ? (
                        <button type="button" className="btn-ghost btn-sm" onClick={() => setShowAddressForm(false)}>
                          Cancelar
                        </button>
                      ) : null}
                    </div>
                  </form>
                ) : null}
              </div>
            )}
          </section>

          {/* Pago */}
          <section className="card p-6">
            <h2 className="flex items-center gap-2 text-lg font-extrabold text-ink">
              <span className="flex size-7 items-center justify-center rounded-full bg-brand-700 text-xs font-bold text-white">2</span>
              Método de pago
            </h2>
            <div className="mt-5 grid gap-3 sm:grid-cols-2">
              <button
                type="button"
                onClick={() => setPaymentMethod("CASH")}
                className={`rounded-2xl border-2 p-4 text-left transition ${
                  paymentMethod === "CASH" ? "border-brand-600 bg-brand-50" : "border-brand-100 hover:border-brand-300"
                }`}
              >
                <div className="flex items-center justify-between">
                  <Banknote className="size-6 text-brand-700" />
                  {paymentMethod === "CASH" && <Check className="size-5 text-brand-700" />}
                </div>
                <p className="mt-3 font-bold text-ink">Efectivo</p>
                <p className="mt-0.5 text-xs text-ink-soft">
                  {fulfillment === "DELIVERY"
                    ? "Pagas al recibir tu pedido en la puerta."
                    : "Pagas cuando recojas en la tienda."}
                </p>
              </button>
              <button
                type="button"
                onClick={() => setPaymentMethod("TRANSFER")}
                className={`rounded-2xl border-2 p-4 text-left transition ${
                  paymentMethod === "TRANSFER" ? "border-brand-600 bg-brand-50" : "border-brand-100 hover:border-brand-300"
                }`}
              >
                <div className="flex items-center justify-between">
                  <Building2 className="size-6 text-brand-700" />
                  {paymentMethod === "TRANSFER" && <Check className="size-5 text-brand-700" />}
                </div>
                <p className="mt-3 font-bold text-ink">Transferencia</p>
                <p className="mt-0.5 text-xs text-ink-soft">
                  Te compartimos los datos y confirmamos el pago al verificarlo.
                </p>
              </button>
            </div>
            <p className="mt-4 flex items-start gap-2 rounded-2xl bg-sand p-3 text-xs text-ink-soft">
              <CreditCard className="mt-0.5 size-4 shrink-0 text-sun-600" />
              No se realiza ningún cobro en línea ni se solicitan datos de tarjetas. El pedido queda
              pendiente hasta que la tienda lo confirme.
            </p>
          </section>

          {/* Notas */}
          <section className="card p-6">
            <h2 className="flex items-center gap-2 text-lg font-extrabold text-ink">
              <span className="flex size-7 items-center justify-center rounded-full bg-brand-700 text-xs font-bold text-white">3</span>
              Notas para tu pedido
            </h2>
            <label className="sr-only" htmlFor="order-notes">Notas del pedido</label>
            <textarea
              id="order-notes"
              className="input mt-4 min-h-24 resize-y"
              maxLength={500}
              value={notes}
              onChange={(event) => setNotes(event.target.value)}
              placeholder="Ej.: llamar al llegar, dejar con el celador, horario preferido…"
            />
            <p className="mt-1 text-right text-xs text-ink-soft">{notes.length}/500</p>
          </section>
        </div>

        {/* Resumen */}
        <aside className="card p-6 lg:sticky lg:top-28">
          <h2 className="flex items-center gap-2 text-lg font-extrabold text-ink">
            <PackageCheck className="size-5 text-brand-700" /> Tu pedido
          </h2>
          <ul className="mt-4 max-h-64 space-y-3 overflow-y-auto pr-1">
            {items.map(({ product, quantity }) => (
              <li key={product.id} className="flex items-center gap-3">
                <div className="size-12 shrink-0 overflow-hidden rounded-xl bg-brand-50">
                  {product.image_url ? (
                    <img src={product.image_url} alt={product.name} className="h-full w-full object-cover" />
                  ) : (
                    <span className="flex h-full w-full items-center justify-center">🐾</span>
                  )}
                </div>
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-semibold text-ink">{product.name}</p>
                  <p className="text-xs text-ink-soft">{quantity} × {formatMoney(product.price_cents, settings)}</p>
                </div>
                <span className="text-sm font-bold text-ink">
                  {formatMoney(product.price_cents * quantity, settings)}
                </span>
              </li>
            ))}
          </ul>

          <div className="mt-5 h-px bg-brand-100" />
          <dl className="mt-4 space-y-2.5 text-sm">
            <div className="flex justify-between">
              <dt className="text-ink-soft">Subtotal ({itemCount} {itemCount === 1 ? "unidad" : "unidades"})</dt>
              <dd className="font-semibold text-ink">{formatMoney(subtotalCents, settings)}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-ink-soft">
                {fulfillment === "DELIVERY" ? "Envío a domicilio" : "Recogida en tienda"}
              </dt>
              <dd className="font-semibold text-ink">
                {deliveryFee === 0 ? "Gratis" : formatMoney(deliveryFee, settings)}
              </dd>
            </div>
            <div className="h-px bg-brand-100" />
            <div className="flex items-baseline justify-between">
              <dt className="font-bold text-ink">Total a pagar</dt>
              <dd className="text-2xl font-black text-brand-800">{formatMoney(totalCents, settings)}</dd>
            </div>
          </dl>

          <div className="mt-4 rounded-2xl bg-brand-50 p-3.5 text-xs text-ink-soft">
            <p className="font-bold text-brand-800">{fulfillment === "DELIVERY" ? "Entrega a domicilio" : "Recogida en tienda"}</p>
            {fulfillment === "DELIVERY"
              ? "Entregamos en la dirección seleccionada dentro de la ciudad."
              : `Recoge en ${settings.address}.`}
          </div>

          {submitError ? (
            <p role="alert" className="mt-4 rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-medium text-rose-700">
              {submitError}
            </p>
          ) : null}

          <button type="button" className="btn-primary mt-5 w-full py-3" disabled={submitting} onClick={() => void submitOrder()}>
            {submitting ? "Creando pedido…" : `Confirmar pedido · ${formatMoney(totalCents, settings)}`}
          </button>
          <p className="mt-3 text-center text-[11px] leading-relaxed text-ink-soft">
            Al confirmar aceptas que la tienda revise y confirme la disponibilidad de los productos.
          </p>
        </aside>
      </div>
    </div>
  );
}
