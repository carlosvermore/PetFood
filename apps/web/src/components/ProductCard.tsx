import { Link } from "react-router-dom";
import { Heart, Plus } from "lucide-react";
import { useCart } from "../context/CartContext";
import { useStore } from "../context/StoreContext";
import { formatMoney } from "../lib/format";
import type { Product } from "../types";

interface ProductCardProps {
  product: Product;
  favorite?: boolean;
  onToggleFavorite?: (product: Product) => void;
}

export function ProductCard({ product, favorite, onToggleFavorite }: ProductCardProps) {
  const { add } = useCart();
  const { settings } = useStore();
  const soldOut = product.stock <= 0 || !product.is_active;

  return (
    <article className="group relative flex h-full flex-col overflow-hidden rounded-3xl border border-brand-100/80 bg-white shadow-card transition duration-200 hover:-translate-y-1 hover:shadow-soft">
      <div className="relative aspect-square overflow-hidden bg-brand-50">
        <Link to={`/producto/${product.slug}`} aria-label={product.name} className="block h-full w-full">
          {product.image_url ? (
            <img
              src={product.image_url}
              alt={product.name}
              loading="lazy"
              className="h-full w-full object-cover transition duration-500 group-hover:scale-105"
            />
          ) : (
            <div className="flex h-full w-full items-center justify-center text-6xl">🐾</div>
          )}
        </Link>
        <div className="absolute top-3 left-3 flex flex-col items-start gap-1.5">
          {product.is_on_sale && product.discount_percent ? (
            <span className="pill bg-sun-500 text-white shadow-sm">-{product.discount_percent}%</span>
          ) : null}
          {soldOut ? (
            <span className="pill bg-ink/80 text-white">Agotado</span>
          ) : product.is_low_stock ? (
            <span className="pill bg-white/95 text-sun-600 shadow-sm">Últimas unidades</span>
          ) : null}
        </div>
        {onToggleFavorite ? (
          <button
            type="button"
            onClick={() => onToggleFavorite(product)}
            aria-label={favorite ? "Quitar de favoritos" : "Agregar a favoritos"}
            aria-pressed={favorite}
            className="absolute top-3 right-3 flex size-9 items-center justify-center rounded-full bg-white/95 text-ink-soft shadow-sm transition hover:scale-105 hover:text-rose-500"
          >
            <Heart className={`size-4.5 ${favorite ? "fill-rose-500 text-rose-500" : ""}`} />
          </button>
        ) : null}
      </div>

      <div className="flex flex-1 flex-col p-4">
        <span className="text-[11px] font-bold tracking-wider text-brand-600 uppercase">
          {product.category.icon ? `${product.category.icon} ` : ""}
          {product.category.name}
        </span>
        <Link
          to={`/producto/${product.slug}`}
          className="mt-1 line-clamp-2 text-[15px] leading-snug font-bold text-ink transition hover:text-brand-700"
        >
          {product.name}
        </Link>

        <div className="mt-3 flex flex-wrap items-baseline gap-x-2 gap-y-0.5">
          <span className="text-lg font-extrabold text-brand-800">
            {formatMoney(product.price_cents, settings)}
          </span>
          {product.compare_at_price_cents && product.is_on_sale ? (
            <span className="text-xs font-medium text-ink-soft line-through">
              {formatMoney(product.compare_at_price_cents, settings)}
            </span>
          ) : null}
        </div>

        <div className="mt-4 flex items-center gap-2">
          <button
            type="button"
            disabled={soldOut}
            onClick={() => add(product)}
            className="btn-primary flex-1 px-3 py-2 text-xs"
          >
            <Plus className="size-4" />
            {soldOut ? "Agotado" : "Agregar"}
          </button>
          <Link
            to={`/producto/${product.slug}`}
            className="btn-secondary px-3 py-2 text-xs"
            aria-label={`Ver detalle de ${product.name}`}
          >
            Ver
          </Link>
        </div>
      </div>
    </article>
  );
}
