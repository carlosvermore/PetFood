import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  BadgeCheck,
  HeartHandshake,
  ShieldCheck,
  Sparkles,
  Truck,
  Wallet,
} from "lucide-react";
import { ProductCard } from "../components/ProductCard";
import { EmptyState, ErrorState, Spinner } from "../components/ui";
import { api, errorMessage } from "../lib/api";
import { formatMoney } from "../lib/format";
import { useStore } from "../context/StoreContext";
import type { Category, Product, ProductPage } from "../types";

export function HomePage() {
  const { settings } = useStore();
  const [categories, setCategories] = useState<Category[]>([]);
  const [featured, setFeatured] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const [cats, products] = await Promise.all([
        api<Category[]>("/categories", { auth: false }),
        api<ProductPage>("/products?featured=true&page_size=8", { auth: false }),
      ]);
      setCategories(cats);
      setFeatured(products.items);
    } catch (err) {
      setError(errorMessage(err, "No se pudo cargar el catálogo."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const cheapest = featured.length
    ? Math.min(...featured.map((product) => product.price_cents))
    : null;

  return (
    <div>
      {/* Hero */}
      <section className="container-page pt-6">
        <div className="relative isolate overflow-hidden rounded-4xl bg-brand-900 shadow-soft">
          <img
            src="/media/seed/brand/hero-pets.jpg"
            alt="Perro y gato felices esperando su comida"
            className="absolute inset-0 h-full w-full object-cover object-right"
          />
          <div className="absolute inset-0 bg-gradient-to-r from-brand-950 via-brand-950/90 to-brand-900/20 sm:via-brand-950/75 sm:to-transparent" />
          <div className="relative z-10 flex min-h-[500px] max-w-2xl flex-col justify-center px-6 py-12 sm:px-12 lg:py-16">
            <span className="inline-flex w-fit items-center gap-2 rounded-full bg-white/10 px-4 py-1.5 text-xs font-bold tracking-wider text-brand-100 uppercase backdrop-blur">
              <Sparkles className="size-3.5 text-sun-200" /> Tu pet shop de barrio, ahora en línea
            </span>
            <h1 className="mt-5 text-4xl leading-[1.08] font-black tracking-tight text-white sm:text-5xl lg:text-6xl">
              Todo lo que tu mascota ama,{" "}
              <span className="text-brand-300">a un clic.</span>
            </h1>
            <p className="mt-5 max-w-lg text-base leading-relaxed text-brand-50/85 sm:text-lg">
              Alimentos, premios y cuidado para perros, gatos, peces, aves y roedores. Pide desde
              cualquier dispositivo y recibe en casa o recoge en tienda.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <Link to="/tienda" className="btn-orange btn-lg">
                Explorar tienda <ArrowRight className="size-5" />
              </Link>
              <Link
                to="/tienda?on_sale=1"
                className="btn btn-lg border border-white/25 bg-white/10 text-white backdrop-blur hover:bg-white/20"
              >
                Ver ofertas
              </Link>
            </div>
            <div className="mt-9 flex flex-wrap gap-x-6 gap-y-3 text-xs font-semibold text-brand-50/85 sm:text-sm">
              <span className="inline-flex items-center gap-2">
                <Truck className="size-4 text-brand-300" />
                {settings.delivery_enabled
                  ? `Domicilio desde ${formatMoney(settings.delivery_fee_cents, settings)}`
                  : "Recogida en tienda"}
              </span>
              <span className="inline-flex items-center gap-2">
                <Wallet className="size-4 text-brand-300" /> Efectivo o transferencia
              </span>
              {cheapest !== null ? (
                <span className="inline-flex items-center gap-2">
                  <BadgeCheck className="size-4 text-brand-300" /> Desde{" "}
                  {formatMoney(cheapest, settings)}
                </span>
              ) : null}
            </div>
          </div>
        </div>
      </section>

      {/* Beneficios */}
      <section className="container-page mt-8 grid gap-4 sm:grid-cols-3">
        {[
          {
            icon: Truck,
            title: settings.delivery_enabled ? "Entrega local rápida" : "Recogida en tienda",
            text: settings.delivery_enabled
              ? "Llevamos tu pedido a tu puerta o lo tienes listo para recoger."
              : "Preparamos tu pedido para que lo recojas sin filas.",
          },
          {
            icon: Wallet,
            title: "Pago sencillo y seguro",
            text: "Paga en efectivo al recibir o por transferencia verificada. Sin pasarelas externas.",
          },
          {
            icon: HeartHandshake,
            title: "Cuidado con amor",
            text: "Asesoría para elegir la mejor nutrición para cada etapa y especie.",
          },
        ].map(({ icon: Icon, title, text }) => (
          <div key={title} className="flex items-start gap-4 rounded-3xl border border-brand-100/80 bg-white p-5 shadow-card">
            <span className="flex size-11 shrink-0 items-center justify-center rounded-2xl bg-brand-100 text-brand-700">
              <Icon className="size-5.5" />
            </span>
            <div>
              <h3 className="font-bold text-ink">{title}</h3>
              <p className="mt-1 text-sm leading-relaxed text-ink-soft">{text}</p>
            </div>
          </div>
        ))}
      </section>

      {/* Categorías */}
      <section className="container-page mt-16">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <span className="eyebrow">Compra por mascota</span>
            <h2 className="mt-3 text-3xl font-black tracking-tight text-ink sm:text-4xl">
              ¿Quién es el consentido de hoy?
            </h2>
          </div>
          <Link to="/tienda" className="link inline-flex items-center gap-1 text-sm">
            Ver todo el catálogo <ArrowRight className="size-4" />
          </Link>
        </div>

        <div className="mt-7 grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-5">
          {loading
            ? Array.from({ length: 5 }).map((_, index) => (
                <div key={index} className="h-44 animate-pulse rounded-3xl bg-brand-50" />
              ))
            : categories.map((category) => (
                <Link
                  key={category.id}
                  to={`/tienda?category=${category.slug}`}
                  className="group relative flex flex-col items-center overflow-hidden rounded-3xl border border-brand-100/80 bg-gradient-to-b from-white to-brand-50/70 p-6 text-center shadow-card transition duration-200 hover:-translate-y-1 hover:border-brand-300 hover:shadow-soft"
                >
                  <span className="flex size-18 items-center justify-center rounded-full bg-brand-100/80 text-4xl transition group-hover:scale-110 group-hover:bg-sun-100">
                    {category.icon ?? "🐾"}
                  </span>
                  <h3 className="mt-4 text-base font-extrabold text-ink">{category.name}</h3>
                  <p className="mt-0.5 text-xs font-medium text-ink-soft">
                    {category.product_count} {category.product_count === 1 ? "producto" : "productos"}
                  </p>
                  <span className="mt-3 inline-flex items-center gap-1 text-xs font-bold text-brand-700 opacity-0 transition group-hover:opacity-100">
                    Explorar <ArrowRight className="size-3.5" />
                  </span>
                </Link>
              ))}
        </div>
        {!loading && categories.length === 0 ? (
          <div className="mt-6">
            <EmptyState title="Aún no hay categorías" description="Muy pronto tendremos productos disponibles." />
          </div>
        ) : null}
      </section>

      {/* Destacados */}
      <section className="container-page mt-16">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <span className="eyebrow">Los favoritos de la casa</span>
            <h2 className="mt-3 text-3xl font-black tracking-tight text-ink sm:text-4xl">
              Productos destacados
            </h2>
          </div>
          <Link to="/tienda" className="link inline-flex items-center gap-1 text-sm">
            Ver más productos <ArrowRight className="size-4" />
          </Link>
        </div>

        {error ? (
          <div className="mt-7">
            <ErrorState message={error} onRetry={() => void load()} />
          </div>
        ) : loading ? (
          <div className="mt-7 flex justify-center py-10">
            <Spinner className="size-8" />
          </div>
        ) : (
          <div className="mt-7 grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {featured.map((product) => (
              <ProductCard key={product.id} product={product} />
            ))}
          </div>
        )}
      </section>

      {/* Beneficios con imagen */}
      <section className="container-page mt-20">
        <div className="grid items-center gap-10 rounded-4xl border border-brand-100 bg-white p-6 shadow-card sm:p-10 lg:grid-cols-2">
          <div className="relative">
            <img
              src="/media/seed/brand/dog-treat.jpg"
              alt="Cachorro feliz recibiendo un premio"
              className="aspect-square w-full rounded-3xl object-cover"
            />
            <div className="absolute -right-3 -bottom-4 hidden items-center gap-3 rounded-2xl border border-brand-100 bg-white px-4 py-3 shadow-soft sm:flex">
              <span className="flex size-10 items-center justify-center rounded-full bg-emerald-100 text-emerald-700">
                <ShieldCheck className="size-5" />
              </span>
              <div>
                <p className="text-xs font-semibold text-ink-soft">Compra protegida</p>
                <p className="text-sm font-extrabold text-ink">Cancelación sin costo</p>
              </div>
            </div>
          </div>
          <div>
            <span className="eyebrow">Pensado para ellos, fácil para ti</span>
            <h2 className="mt-4 text-3xl font-black tracking-tight text-ink sm:text-4xl">
              Consentir a tu mascota nunca fue tan fácil
            </h2>
            <p className="mt-4 leading-relaxed text-ink-soft">
              Sabemos que cada mascota es única. Por eso reunimos alimentos completos, premios
              naturales y opciones para todas las especies en un solo lugar, con información clara
              y precios justos.
            </p>
            <ul className="mt-6 space-y-4">
              {[
                "Catálogo completo para perros, gatos, peces, aves y roedores.",
                "Sigue tu pedido en tiempo real: confirmado, en preparación, listo y entregado.",
                "Recibe recordatorios y guarda tus direcciones y productos favoritos.",
              ].map((item) => (
                <li key={item} className="flex items-start gap-3 text-sm font-medium text-ink">
                  <span className="mt-0.5 flex size-5 shrink-0 items-center justify-center rounded-full bg-brand-100 text-brand-700">
                    <BadgeCheck className="size-3.5" />
                  </span>
                  {item}
                </li>
              ))}
            </ul>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to="/tienda" className="btn-primary">
                Empezar a comprar <ArrowRight className="size-4" />
              </Link>
              <Link to="/registro" className="btn-secondary">
                Crear mi cuenta
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* CTA final */}
      <section className="container-page mt-16">
        <div className="relative overflow-hidden rounded-4xl bg-gradient-to-r from-brand-800 to-brand-600 px-6 py-12 text-center shadow-soft sm:px-12">
          <div className="pointer-events-none absolute -top-24 -right-16 size-64 rounded-full bg-white/10" />
          <div className="pointer-events-none absolute -bottom-24 -left-10 size-56 rounded-full bg-sun-500/25" />
          <p className="text-sm font-bold tracking-wider text-brand-100 uppercase">
            {settings.store_name} · {settings.address}
          </p>
          <h2 className="mx-auto mt-3 max-w-2xl text-3xl font-black tracking-tight text-white sm:text-4xl">
            ¿Listo para alegrarle el día a tu mascota?
          </h2>
          <p className="mx-auto mt-3 max-w-xl text-brand-50/85">
            Haz tu pedido en minutos y nosotros nos encargamos del resto. Atención también desde tu
            celular Android.
          </p>
          <div className="mt-7 flex flex-wrap justify-center gap-3">
            <Link to="/tienda" className="btn-orange btn-lg">
              Ver productos <ArrowRight className="size-5" />
            </Link>
            {!settings.delivery_enabled ? (
              <span className="pill bg-white/15 text-white">Solo recogida en tienda</span>
            ) : null}
          </div>
        </div>
      </section>
    </div>
  );
}
