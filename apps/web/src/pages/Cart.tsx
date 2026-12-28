import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, Minus, Plus, ShoppingBag, Trash2 } from "lucide-react";
import { EmptyState } from "../components/ui";
import { useCart } from "../context/CartContext";
import { useStore } from "../context/StoreContext";
import { formatMoney } from "../lib/format";

export function CartPage() {
  const { items, subtotalCents, setQuantity, remove, clear } = useCart();
  const { settings } = useStore();
  const navigate = useNavigate();

  if (items.length === 0) {
    return (
      <div className="container-page py-16">
        <EmptyState
          title="Tu carrito está vacío"
          description="Explora el catálogo y agrega los productos favoritos de tu mascota. ¡Seguro encontramos algo delicioso!"
          icon={<ShoppingBag className="size-7" />}
          action={
            <Link to="/tienda" className="btn-primary">
              Ir a la tienda <ArrowRight className="size-4" />
            </Link>
          }
        />
      </div>
    );
  }

  return (
    <div className="container-page py-8">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <span className="eyebrow">Tu compra</span>
          <h1 className="mt-3 text-3xl font-black tracking-tight text-ink sm:text-4xl">
            Carrito de compras
          </h1>
        </div>
        <button type="button" onClick={clear} className="btn-ghost btn-sm text-rose-600 hover:bg-rose-50">
          <Trash2 className="size-4" /> Vaciar carrito
        </button>
      </div>

      <div className="mt-8 grid items-start gap-8 lg:grid-cols-[1fr_380px]">
        <ul className="space-y-4">
          {items.map(({ product, quantity }) => (
            <li
              key={product.id}
              className="flex flex-col gap-4 rounded-3xl border border-brand-100/80 bg-white p-4 shadow-card sm:flex-row sm:items-center"
            >
              <Link
                to={`/producto/${product.slug}`}
                className="h-24 w-24 shrink-0 overflow-hidden rounded-2xl bg-brand-50"
              >
                {product.image_url ? (
                  <img
                    src={product.image_url}
                    alt={product.name}
                    className="h-full w-full object-cover"
                  />
                ) : (
                  <span className="flex h-full w-full items-center justify-center text-4xl">🐾</span>
                )}
              </Link>

              <div className="min-w-0 flex-1">
                <span className="text-[11px] font-bold tracking-wider text-brand-600 uppercase">
                  {product.category.name}
                </span>
                <Link
                  to={`/producto/${product.slug}`}
                  className="mt-0.5 block truncate text-base font-bold text-ink hover:text-brand-700"
                >
                  {product.name}
                </Link>
                <p className="mt-1 text-sm text-ink-soft">
                  {formatMoney(product.price_cents, settings)} c/u
                </p>
                {quantity >= product.stock ? (
                  <p className="mt-1 text-xs font-semibold text-sun-600">
                    Alcanzaste el máximo disponible ({product.stock}).
                  </p>
                ) : null}
              </div>

              <div className="flex items-center justify-between gap-4 sm:flex-col sm:items-end">
                <div className="inline-flex items-center rounded-full border border-brand-100 bg-brand-50/60">
                  <button
                    type="button"
                    aria-label={`Disminuir cantidad de ${product.name}`}
                    onClick={() => setQuantity(product.id, quantity - 1)}
                    className="p-2.5 text-brand-800 hover:text-brand-600"
                  >
                    <Minus className="size-4" />
                  </button>
                  <span className="w-8 text-center text-sm font-bold">{quantity}</span>
                  <button
                    type="button"
                    aria-label={`Aumentar cantidad de ${product.name}`}
                    disabled={quantity >= Math.min(product.stock, 99)}
                    onClick={() => setQuantity(product.id, quantity + 1)}
                    className="p-2.5 text-brand-800 hover:text-brand-600 disabled:opacity-40"
                  >
                    <Plus className="size-4" />
                  </button>
                </div>
                <div className="flex items-center gap-3">
                  <span className="text-base font-extrabold text-brand-800">
                    {formatMoney(product.price_cents * quantity, settings)}
                  </span>
                  <button
                    type="button"
                    aria-label={`Quitar ${product.name} del carrito`}
                    onClick={() => remove(product.id)}
                    className="rounded-full p-2 text-ink-soft transition hover:bg-rose-50 hover:text-rose-600"
                  >
                    <Trash2 className="size-4" />
                  </button>
                </div>
              </div>
            </li>
          ))}
        </ul>

        <aside className="card p-6 lg:sticky lg:top-28">
          <h2 className="text-lg font-extrabold text-ink">Resumen del pedido</h2>
          <dl className="mt-5 space-y-3 text-sm">
            <div className="flex justify-between">
              <dt className="text-ink-soft">Productos ({items.reduce((sum, item) => sum + item.quantity, 0)})</dt>
              <dd className="font-semibold text-ink">{formatMoney(subtotalCents, settings)}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-ink-soft">
                {settings.delivery_enabled ? "Envío a domicilio" : "Recogida en tienda"}
              </dt>
              <dd className="text-right text-xs font-medium text-ink-soft">
                {settings.delivery_enabled
                  ? `Desde ${formatMoney(settings.delivery_fee_cents, settings)} · se elige al pagar`
                  : "Sin costo"}
              </dd>
            </div>
            <div className="h-px bg-brand-100" />
            <div className="flex items-baseline justify-between">
              <dt className="font-bold text-ink">Total estimado</dt>
              <dd className="text-2xl font-black text-brand-800">
                {formatMoney(subtotalCents, settings)}
              </dd>
            </div>
          </dl>
          <p className="mt-2 text-xs text-ink-soft">
            El valor del envío se suma si eliges entrega a domicilio. No se realiza ningún cobro en línea.
          </p>
          <button type="button" className="btn-primary mt-6 w-full py-3" onClick={() => navigate("/checkout")}>
            Continuar con el pedido <ArrowRight className="size-4" />
          </button>
          <Link to="/tienda" className="btn-ghost mt-2 w-full">
            Seguir comprando
          </Link>
        </aside>
      </div>
    </div>
  );
}
