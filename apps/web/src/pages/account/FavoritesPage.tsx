import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Heart } from "lucide-react";
import { ProductCard } from "../../components/ProductCard";
import { EmptyState, ErrorState, PageLoader } from "../../components/ui";
import { useToast } from "../../context/ToastContext";
import { api, errorMessage } from "../../lib/api";
import type { Product } from "../../types";

export function FavoritesPage() {
  const toast = useToast();
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setProducts(await api<Product[]>("/favorites"));
    } catch (err) {
      setError(errorMessage(err, "No se pudieron cargar tus favoritos."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const toggleFavorite = async (product: Product) => {
    try {
      await api(`/favorites/${product.id}`, { method: "DELETE" });
      setProducts((current) => current.filter((item) => item.id !== product.id));
      toast.success("Producto quitado de favoritos.");
    } catch (err) {
      toast.error(errorMessage(err));
    }
  };

  return (
    <div>
      <span className="eyebrow">Tu lista de deseos</span>
      <h1 className="mt-3 text-2xl font-black tracking-tight text-ink sm:text-3xl">Mis favoritos</h1>
      <p className="mt-1 text-sm text-ink-soft">
        Los productos que guardaste para comprar más tarde. El precio y la disponibilidad se
        actualizan automáticamente.
      </p>

      <div className="mt-6">
        {error ? (
          <ErrorState message={error} onRetry={() => void load()} />
        ) : loading ? (
          <PageLoader label="Cargando favoritos…" />
        ) : products.length === 0 ? (
          <EmptyState
            title="Todavía no tienes favoritos"
            description="Toca el corazón en cualquier producto del catálogo para guardarlo aquí."
            icon={<Heart className="size-7" />}
            action={
              <Link to="/tienda" className="btn-primary">
                Explorar la tienda <ArrowRight className="size-4" />
              </Link>
            }
          />
        ) : (
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">
            {products.map((product) => (
              <ProductCard
                key={product.id}
                product={product}
                favorite
                onToggleFavorite={(item) => void toggleFavorite(item)}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
