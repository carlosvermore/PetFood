import { useCallback, useEffect, useMemo, useState } from "react";
import { useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { ChevronLeft, ChevronRight, FilterX, Search, SlidersHorizontal } from "lucide-react";
import { ProductCard } from "../components/ProductCard";
import { EmptyState, ErrorState } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { api, errorMessage } from "../lib/api";
import type { Category, Product, ProductPage } from "../types";

const PAGE_SIZE = 12;

const SORT_OPTIONS = [
  { value: "newest", label: "Más recientes" },
  { value: "price_asc", label: "Precio: menor a mayor" },
  { value: "price_desc", label: "Precio: mayor a menor" },
  { value: "name", label: "Nombre A–Z" },
];

export function CatalogPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const { user } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const location = useLocation();

  const [categories, setCategories] = useState<Category[]>([]);
  const [pageData, setPageData] = useState<ProductPage | null>(null);
  const [favorites, setFavorites] = useState<Set<number>>(new Set());
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const q = searchParams.get("q") ?? "";
  const category = searchParams.get("category") ?? "";
  const onSale = searchParams.get("on_sale") === "1";
  const sort = searchParams.get("sort") ?? "newest";
  const page = Math.max(1, Number(searchParams.get("page") ?? "1") || 1);

  const queryString = useMemo(() => {
    const params = new URLSearchParams();
    params.set("page", String(page));
    params.set("page_size", String(PAGE_SIZE));
    params.set("sort", sort);
    if (q) params.set("q", q);
    if (category) params.set("category", category);
    if (onSale) params.set("on_sale", "true");
    return params.toString();
  }, [page, sort, q, category, onSale]);

  useEffect(() => {
    api<Category[]>("/categories", { auth: false })
      .then(setCategories)
      .catch(() => setCategories([]));
  }, []);

  useEffect(() => {
    if (!user) {
      setFavorites(new Set());
      return;
    }
    api<Product[]>("/favorites")
      .then((items) => setFavorites(new Set(items.map((item) => item.id))))
      .catch(() => setFavorites(new Set()));
  }, [user]);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api<ProductPage>(`/products?${queryString}`, { auth: false });
      setPageData(data);
    } catch (err) {
      setError(errorMessage(err, "No se pudo cargar el catálogo."));
    } finally {
      setLoading(false);
    }
  }, [queryString]);

  useEffect(() => {
    void load();
  }, [load]);

  const updateParams = (changes: Record<string, string | null>) => {
    const next = new URLSearchParams(searchParams);
    for (const [key, value] of Object.entries(changes)) {
      if (value === null || value === "") next.delete(key);
      else next.set(key, value);
    }
    if (!("page" in changes)) next.delete("page");
    setSearchParams(next);
  };

  const toggleFavorite = async (product: Product) => {
    if (!user) {
      toast.info("Inicia sesión para guardar tus productos favoritos.");
      navigate("/ingresar", { state: { from: `${location.pathname}${location.search}` } });
      return;
    }
    const isFavorite = favorites.has(product.id);
    try {
      await api(`/favorites/${product.id}`, { method: isFavorite ? "DELETE" : "POST" });
      setFavorites((current) => {
        const next = new Set(current);
        if (isFavorite) next.delete(product.id);
        else next.add(product.id);
        return next;
      });
      toast.success(isFavorite ? "Producto quitado de favoritos." : "Producto guardado en favoritos.");
    } catch (err) {
      toast.error(errorMessage(err));
    }
  };

  const clearFilters = () => setSearchParams({});
  const hasFilters = Boolean(q || category || onSale || sort !== "newest");
  const activeCategory = categories.find((item) => item.slug === category);

  return (
    <div className="container-page py-8">
      <div className="flex flex-col gap-2">
        <span className="eyebrow w-fit">Catálogo PetFood</span>
        <h1 className="text-3xl font-black tracking-tight text-ink sm:text-4xl">
          {onSale && !activeCategory && !q
            ? "Ofertas de la semana"
            : activeCategory
              ? `Productos para ${activeCategory.name.toLowerCase()}`
              : "Todo para tu mascota"}
        </h1>
        <p className="max-w-2xl text-sm text-ink-soft sm:text-base">
          Encuentra alimentos, premios y cuidado seleccionados para cada especie. Agrega al
          carrito y elige entrega a domicilio o recogida en tienda.
        </p>
      </div>

      {/* Filtros de categoría */}
      <div className="scrollbar-thin mt-6 flex items-center gap-2 overflow-x-auto pb-2">
        <button
          type="button"
          onClick={() => updateParams({ category: null })}
          className={`shrink-0 rounded-full border px-4 py-2 text-sm font-semibold transition ${
            !category
              ? "border-brand-700 bg-brand-700 text-white"
              : "border-brand-100 bg-white text-ink-soft hover:border-brand-300 hover:text-brand-800"
          }`}
        >
          Todos
        </button>
        {categories.map((item) => (
          <button
            key={item.id}
            type="button"
            onClick={() => updateParams({ category: item.slug })}
            className={`shrink-0 rounded-full border px-4 py-2 text-sm font-semibold transition ${
              category === item.slug
                ? "border-brand-700 bg-brand-700 text-white"
                : "border-brand-100 bg-white text-ink-soft hover:border-brand-300 hover:text-brand-800"
            }`}
          >
            {item.icon ? `${item.icon} ` : ""}
            {item.name}
          </button>
        ))}
      </div>

      {/* Barra de herramientas */}
      <div className="mt-4 flex flex-col gap-3 rounded-3xl border border-brand-100/80 bg-white p-4 shadow-card sm:flex-row sm:items-center">
        <form
          className="relative flex-1"
          onSubmit={(event) => {
            event.preventDefault();
            const value = new FormData(event.currentTarget).get("q");
            updateParams({ q: typeof value === "string" ? value.trim() : null });
          }}
        >
          <Search className="pointer-events-none absolute top-1/2 left-4 size-4 -translate-y-1/2 text-ink-soft/60" />
          <input
            key={q}
            name="q"
            type="search"
            defaultValue={q}
            placeholder="Buscar por nombre o descripción…"
            aria-label="Buscar en el catálogo"
            className="input rounded-full py-2.5 pr-24 pl-10"
          />
          <button type="submit" className="btn-primary btn-sm absolute top-1/2 right-1.5 -translate-y-1/2">
            Buscar
          </button>
        </form>

        <div className="flex flex-wrap items-center gap-2">
          <label className="inline-flex cursor-pointer items-center gap-2 rounded-full border border-brand-100 bg-brand-50/50 px-3.5 py-2 text-sm font-semibold text-ink">
            <input
              type="checkbox"
              checked={onSale}
              onChange={(event) => updateParams({ on_sale: event.target.checked ? "1" : null })}
              className="size-4 accent-brand-700"
            />
            Solo ofertas
          </label>
          <div className="relative">
            <SlidersHorizontal className="pointer-events-none absolute top-1/2 left-3.5 size-4 -translate-y-1/2 text-ink-soft/70" />
            <select
              aria-label="Ordenar productos"
              value={sort}
              onChange={(event) => updateParams({ sort: event.target.value === "newest" ? null : event.target.value })}
              className="input w-full rounded-full py-2 pr-8 pl-9 text-sm font-semibold sm:w-auto"
            >
              {SORT_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>
          {hasFilters ? (
            <button type="button" onClick={clearFilters} className="btn-ghost btn-sm">
              <FilterX className="size-4" /> Limpiar
            </button>
          ) : null}
        </div>
      </div>

      {/* Resultados */}
      <div className="mt-6 flex items-center justify-between gap-4 text-sm text-ink-soft">
        <span>
          {pageData ? (
            <>
              <strong className="font-bold text-ink">{pageData.total}</strong>{" "}
              {pageData.total === 1 ? "producto encontrado" : "productos encontrados"}
              {q ? (
                <>
                  {" "}para <span className="font-semibold text-brand-800">“{q}”</span>
                </>
              ) : null}
            </>
          ) : (
            "Cargando resultados…"
          )}
        </span>
        {pageData && pageData.pages > 1 ? (
          <span>
            Página {pageData.page} de {pageData.pages}
          </span>
        ) : null}
      </div>

      <div className="mt-5">
        {error ? (
          <ErrorState message={error} onRetry={() => void load()} />
        ) : loading ? (
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {Array.from({ length: 8 }).map((_, index) => (
              <div key={index} className="h-96 animate-pulse rounded-3xl bg-white/70" />
            ))}
          </div>
        ) : pageData && pageData.items.length > 0 ? (
          <>
            <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
              {pageData.items.map((product) => (
                <ProductCard
                  key={product.id}
                  product={product}
                  favorite={favorites.has(product.id)}
                  onToggleFavorite={(item) => void toggleFavorite(item)}
                />
              ))}
            </div>

            {pageData.pages > 1 ? (
              <nav className="mt-10 flex items-center justify-center gap-2" aria-label="Paginación">
                <button
                  type="button"
                  disabled={page <= 1}
                  onClick={() => updateParams({ page: String(page - 1) })}
                  className="btn-secondary btn-sm"
                >
                  <ChevronLeft className="size-4" /> Anterior
                </button>
                {Array.from({ length: pageData.pages }, (_, index) => index + 1).map((number) => (
                  <button
                    key={number}
                    type="button"
                    onClick={() => updateParams({ page: String(number) })}
                    aria-current={number === page ? "page" : undefined}
                    className={`size-9 rounded-full text-sm font-bold transition ${
                      number === page
                        ? "bg-brand-700 text-white"
                        : "bg-white text-ink-soft hover:bg-brand-50"
                    }`}
                  >
                    {number}
                  </button>
                ))}
                <button
                  type="button"
                  disabled={page >= pageData.pages}
                  onClick={() => updateParams({ page: String(page + 1) })}
                  className="btn-secondary btn-sm"
                >
                  Siguiente <ChevronRight className="size-4" />
                </button>
              </nav>
            ) : null}
          </>
        ) : (
          <EmptyState
            title="No encontramos productos con esos filtros"
            description="Prueba con otras palabras, revisa la ortografía o limpia los filtros para ver todo el catálogo."
            icon={<Search className="size-7" />}
            action={
              <button type="button" className="btn-primary" onClick={clearFilters}>
                Ver todo el catálogo
              </button>
            }
          />
        )}
      </div>
    </div>
  );
}
