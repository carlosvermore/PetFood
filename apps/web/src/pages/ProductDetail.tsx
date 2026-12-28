import { useCallback, useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import {
  ArrowLeft,
  Check,
  Heart,
  Minus,
  Plus,
  RotateCcw,
  ShieldCheck,
  ShoppingBag,
  Truck,
} from "lucide-react";
import { ProductCard } from "../components/ProductCard";
import { EmptyState, ErrorState, PageLoader } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { useCart } from "../context/CartContext";
import { useStore } from "../context/StoreContext";
import { useToast } from "../context/ToastContext";
import { api, ApiError, errorMessage } from "../lib/api";
import { formatMoney } from "../lib/format";
import type { Product, ProductPage } from "../types";

export function ProductDetailPage() {
  const { slug = "" } = useParams();
  const navigate = useNavigate();
  const location = useLocation();
  const { user } = useAuth();
  const { add } = useCart();
  const { settings } = useStore();
  const toast = useToast();

  const [product, setProduct] = useState<Product | null>(null);
  const [related, setRelated] = useState<Product[]>([]);
  const [quantity, setQuantity] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notFound, setNotFound] = useState(false);
  const [isFavorite, setIsFavorite] = useState(false);
  const [savingFavorite, setSavingFavorite] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    setNotFound(false);
    try {
      const data = await api<Product>(`/products/${encodeURIComponent(slug)}`, { auth: false });
      setProduct(data);
      setQuantity(1);
      try {
        const page = await api<ProductPage>(
          `/products?category=${encodeURIComponent(data.category.slug)}&page_size=5&sort=newest`,
          { auth: false },
        );
        setRelated(page.items.filter((item) => item.id !== data.id).slice(0, 4));
      } catch {
        setRelated([]);
      }
    } catch (err) {
      if (err instanceof ApiError && err.status === 404) setNotFound(true);
      else setError(errorMessage(err, "No se pudo cargar el producto."));
    } finally {
      setLoading(false);
    }
  }, [slug]);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    if (!user || !product) {
      setIsFavorite(false);
      return;
    }
    api<Product[]>("/favorites")
      .then((items) => setIsFavorite(items.some((item) => item.id === product.id)))
      .catch(() => setIsFavorite(false));
  }, [user, product]);

  const toggleFavorite = async () => {
    if (!product) return;
    if (!user) {
      toast.info("Inicia sesión para guardar tus favoritos.");
      navigate("/ingresar", { state: { from: `${location.pathname}${location.search}` } });
      return;
    }
    setSavingFavorite(true);
    try {
      await api(`/favorites/${product.id}`, { method: isFavorite ? "DELETE" : "POST" });
      setIsFavorite((current) => !current);
      toast.success(isFavorite ? "Quitado de favoritos." : "Guardado en tus favoritos.");
    } catch (err) {
      toast.error(errorMessage(err));
    } finally {
      setSavingFavorite(false);
    }
  };

  const addToCart = (goToCart = false) => {
    if (!product) return;
    add(product, quantity);
    if (goToCart) navigate("/carrito");
  };

  if (loading) return <PageLoader label="Cargando producto…" />;

  if (notFound) {
    return (
      <div className="container-page py-16">
        <EmptyState
          title="Este producto ya no está disponible"
          description="Puede que se haya agotado o retirado del catálogo. Explora otros productos similares."
          action={
            <Link to="/tienda" className="btn-primary">
              Volver a la tienda
            </Link>
          }
        />
      </div>
    );
  }

  if (error || !product) {
    return (
      <div className="container-page py-16">
        <ErrorState message={error ?? "Producto no encontrado"} onRetry={() => void load()} />
      </div>
    );
  }

  const soldOut = product.stock <= 0;
  const maxQuantity = Math.min(product.stock, 99);
  const savings =
    product.compare_at_price_cents && product.is_on_sale
      ? product.compare_at_price_cents - product.price_cents
      : 0;

  return (
    <div className="container-page py-8">
      <nav className="flex flex-wrap items-center gap-2 text-xs font-medium text-ink-soft" aria-label="Ruta de navegación">
        <Link to="/" className="hover:text-brand-700">Inicio</Link>
        <span>/</span>
        <Link to="/tienda" className="hover:text-brand-700">Tienda</Link>
        <span>/</span>
        <Link to={`/tienda?category=${product.category.slug}`} className="hover:text-brand-700">
          {product.category.name}
        </Link>
        <span>/</span>
        <span className="truncate text-ink">{product.name}</span>
      </nav>

      <div className="mt-6 grid gap-8 lg:grid-cols-2">
        <div className="relative overflow-hidden rounded-4xl border border-brand-100 bg-white shadow-card">
          <div className="aspect-square w-full bg-brand-50">
            {product.image_url ? (
              <img
                src={product.image_url}
                alt={product.name}
                className="h-full w-full object-cover"
              />
            ) : (
              <div className="flex h-full w-full items-center justify-center text-8xl">🐾</div>
            )}
          </div>
          <div className="absolute top-5 left-5 flex flex-col gap-2">
            {product.is_on_sale && product.discount_percent ? (
              <span className="pill bg-sun-500 text-white shadow-sm">
                -{product.discount_percent}% de descuento
              </span>
            ) : null}
            {product.is_featured ? (
              <span className="pill bg-white/95 text-brand-800 shadow-sm">⭐ Destacado</span>
            ) : null}
          </div>
        </div>

        <div className="flex flex-col">
          <div className="flex items-center justify-between gap-3">
            <Link
              to={`/tienda?category=${product.category.slug}`}
              className="eyebrow hover:bg-brand-200"
            >
              {product.category.icon ? `${product.category.icon} ` : ""}
              {product.category.name}
            </Link>
            <button
              type="button"
              onClick={() => void toggleFavorite()}
              disabled={savingFavorite}
              className={`btn-secondary btn-sm ${isFavorite ? "border-rose-200 bg-rose-50 text-rose-600" : ""}`}
            >
              <Heart className={`size-4 ${isFavorite ? "fill-rose-500 text-rose-500" : ""}`} />
              {isFavorite ? "En favoritos" : "Guardar"}
            </button>
          </div>

          <h1 className="mt-4 text-3xl leading-tight font-black tracking-tight text-ink sm:text-4xl">
            {product.name}
          </h1>

          <div className="mt-5 flex flex-wrap items-end gap-x-3 gap-y-1">
            <span className="text-4xl font-black text-brand-800">
              {formatMoney(product.price_cents, settings)}
            </span>
            {product.compare_at_price_cents && product.is_on_sale ? (
              <span className="pb-1 text-base font-medium text-ink-soft line-through">
                {formatMoney(product.compare_at_price_cents, settings)}
              </span>
            ) : null}
          </div>
          {savings > 0 ? (
            <p className="mt-1 text-sm font-bold text-emerald-700">
              Ahorras {formatMoney(savings, settings)} en este producto
            </p>
          ) : null}

          <p className="mt-5 leading-relaxed text-ink-soft">{product.description}</p>

          <div className="mt-6 flex flex-wrap items-center gap-3 text-sm">
            {soldOut ? (
              <span className="pill bg-rose-100 text-rose-700">Agotado temporalmente</span>
            ) : product.is_low_stock ? (
              <span className="pill bg-sun-100 text-sun-600">
                ¡Apúrate! Solo quedan {product.stock} unidades
              </span>
            ) : (
              <span className="pill bg-emerald-100 text-emerald-800">
                <Check className="size-3.5" /> Disponible ({product.stock} en stock)
              </span>
            )}
            {product.units_sold > 0 ? (
              <span className="text-xs font-medium text-ink-soft">
                {product.units_sold} vendidos
              </span>
            ) : null}
          </div>

          <div className="mt-7 rounded-3xl border border-brand-100 bg-white p-5 shadow-card">
            <div className="flex flex-wrap items-center gap-4">
              <div className="inline-flex items-center rounded-full border border-brand-100 bg-brand-50/60">
                <button
                  type="button"
                  aria-label="Disminuir cantidad"
                  disabled={soldOut || quantity <= 1}
                  onClick={() => setQuantity((value) => Math.max(1, value - 1))}
                  className="p-3 text-brand-800 transition hover:text-brand-600 disabled:opacity-40"
                >
                  <Minus className="size-4" />
                </button>
                <span className="w-10 text-center text-base font-bold" aria-live="polite">
                  {quantity}
                </span>
                <button
                  type="button"
                  aria-label="Aumentar cantidad"
                  disabled={soldOut || quantity >= maxQuantity}
                  onClick={() => setQuantity((value) => Math.min(maxQuantity, value + 1))}
                  className="p-3 text-brand-800 transition hover:text-brand-600 disabled:opacity-40"
                >
                  <Plus className="size-4" />
                </button>
              </div>
              <button
                type="button"
                disabled={soldOut}
                onClick={() => addToCart(false)}
                className="btn-primary flex-1 py-3"
              >
                <ShoppingBag className="size-4.5" /> Agregar al carrito
              </button>
              <button
                type="button"
                disabled={soldOut}
                onClick={() => addToCart(true)}
                className="btn-orange w-full py-3 sm:w-auto"
              >
                Comprar ahora
              </button>
            </div>
            {!soldOut && maxQuantity < 99 ? (
              <p className="mt-3 text-xs text-ink-soft">
                Máximo {maxQuantity} {maxQuantity === 1 ? "unidad" : "unidades"} por pedido según el stock disponible.
              </p>
            ) : null}
          </div>

          <ul className="mt-6 grid gap-3 text-sm text-ink-soft sm:grid-cols-2">
            <li className="flex items-start gap-3 rounded-2xl bg-brand-50/60 p-3.5">
              <Truck className="mt-0.5 size-5 shrink-0 text-brand-600" />
              <span>
                <strong className="block text-ink">
                  {settings.delivery_enabled ? "Entrega a domicilio" : "Solo recogida en tienda"}
                </strong>
                {settings.delivery_enabled
                  ? `Envío de ${formatMoney(settings.delivery_fee_cents, settings)} en la ciudad.`
                  : "Te avisamos cuando esté listo para recoger."}
                {settings.pickup_enabled && settings.delivery_enabled ? " También puedes recogerlo en tienda." : ""}
              </span>
            </li>
            <li className="flex items-start gap-3 rounded-2xl bg-brand-50/60 p-3.5">
              <RotateCcw className="mt-0.5 size-5 shrink-0 text-brand-600" />
              <span>
                <strong className="block text-ink">Cancelación sencilla</strong>
                Puedes cancelar sin costo mientras el pedido esté pendiente.
              </span>
            </li>
            <li className="flex items-start gap-3 rounded-2xl bg-brand-50/60 p-3.5">
              <ShieldCheck className="mt-0.5 size-5 shrink-0 text-brand-600" />
              <span>
                <strong className="block text-ink">Pago seguro</strong>
                Efectivo contra entrega o transferencia verificada por el equipo.
              </span>
            </li>
          </ul>

          <Link to="/tienda" className="link mt-6 inline-flex w-fit items-center gap-1.5 text-sm">
            <ArrowLeft className="size-4" /> Seguir comprando
          </Link>
        </div>
      </div>

      {related.length > 0 ? (
        <section className="mt-16">
          <div className="flex items-end justify-between gap-4">
            <div>
              <span className="eyebrow">También te puede gustar</span>
              <h2 className="mt-3 text-2xl font-black tracking-tight text-ink sm:text-3xl">
                Más para {product.category.name.toLowerCase()}
              </h2>
            </div>
            <Link to={`/tienda?category=${product.category.slug}`} className="link text-sm">
              Ver categoría
            </Link>
          </div>
          <div className="mt-6 grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {related.map((item) => (
              <ProductCard key={item.id} product={item} />
            ))}
          </div>
        </section>
      ) : null}
    </div>
  );
}
