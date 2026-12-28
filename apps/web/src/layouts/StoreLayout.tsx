import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  ChevronDown,
  Clock,
  Heart,
  LayoutDashboard,
  LogOut,
  MapPin,
  Menu,
  Package,
  Phone,
  Search,
  ShoppingBag,
  UserRound,
  X,
} from "lucide-react";
import { Logo } from "../components/Logo";
import { useAuth } from "../context/AuthContext";
import { useCart } from "../context/CartContext";
import { useStore } from "../context/StoreContext";
import { useToast } from "../context/ToastContext";

function ScrollToTop() {
  const { pathname } = useLocation();
  useEffect(() => {
    window.scrollTo({ top: 0, behavior: "instant" as ScrollBehavior });
  }, [pathname]);
  return null;
}

const NAV_LINKS = [
  { to: "/", label: "Inicio", end: true },
  { to: "/tienda", label: "Tienda", end: false },
  { to: "/tienda?on_sale=1", label: "Ofertas", end: true, special: true },
];

export function StoreLayout() {
  const { user, isStaff, logout } = useAuth();
  const { count } = useCart();
  const { settings } = useStore();
  const toast = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const [term, setTerm] = useState("");
  const [menuOpen, setMenuOpen] = useState(false);
  const [userMenuOpen, setUserMenuOpen] = useState(false);
  const userMenuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setMenuOpen(false);
    setUserMenuOpen(false);
  }, [location.pathname, location.search]);

  useEffect(() => {
    const onClick = (event: MouseEvent) => {
      if (userMenuRef.current && !userMenuRef.current.contains(event.target as Node)) {
        setUserMenuOpen(false);
      }
    };
    document.addEventListener("mousedown", onClick);
    return () => document.removeEventListener("mousedown", onClick);
  }, []);

  useEffect(() => {
    const params = new URLSearchParams(location.search);
    setTerm(params.get("q") ?? "");
  }, [location.search]);

  const submitSearch = (event: FormEvent) => {
    event.preventDefault();
    const query = term.trim();
    navigate(query ? `/tienda?q=${encodeURIComponent(query)}` : "/tienda");
  };

  const handleLogout = async () => {
    await logout();
    toast.info("Sesión cerrada. ¡Vuelve pronto!");
    navigate("/");
  };

  return (
    <div className="flex min-h-screen flex-col">
      <ScrollToTop />
      <div className="bg-brand-800 text-brand-50">
        <div className="container-page flex h-9 items-center justify-between gap-4 text-[11px] font-medium sm:text-xs">
          <span className="truncate">🐾 {settings.tagline || "Todo para consentir a tu mascota"}</span>
          <span className="hidden items-center gap-4 sm:flex">
            <span className="inline-flex items-center gap-1.5">
              <Phone className="size-3.5" /> {settings.phone}
            </span>
            <span className="inline-flex items-center gap-1.5">
              <MapPin className="size-3.5" /> {settings.address}
            </span>
          </span>
        </div>
      </div>

      <header className="sticky top-0 z-40 border-b border-brand-100/80 bg-cream/90 backdrop-blur-md">
        <div className="container-page flex h-18 items-center gap-4 py-3">
          <button
            type="button"
            className="btn-ghost -ml-2 px-2 py-2 lg:hidden"
            aria-label="Abrir menú"
            onClick={() => setMenuOpen(true)}
          >
            <Menu className="size-6" />
          </button>

          <Logo />

          <nav className="ml-4 hidden items-center gap-1 lg:flex" aria-label="Navegación principal">
            {NAV_LINKS.map((link) => (
              <NavLink
                key={link.label}
                to={link.to}
                end={link.end}
                className={({ isActive }) =>
                  `rounded-full px-4 py-2 text-sm font-semibold transition ${
                    isActive && !link.special
                      ? "bg-brand-100 text-brand-900"
                      : link.special
                        ? "text-sun-600 hover:bg-sun-50"
                        : "text-ink-soft hover:bg-brand-50 hover:text-brand-800"
                  }`
                }
              >
                {link.label}
              </NavLink>
            ))}
          </nav>

          <form onSubmit={submitSearch} className="relative ml-auto hidden max-w-sm flex-1 md:block">
            <Search className="pointer-events-none absolute top-1/2 left-4 size-4 -translate-y-1/2 text-ink-soft/70" />
            <input
              type="search"
              value={term}
              onChange={(event) => setTerm(event.target.value)}
              placeholder="Busca alimento, premios, marcas…"
              aria-label="Buscar productos"
              className="input rounded-full border-brand-100 bg-white/90 py-2.5 pr-4 pl-10"
            />
          </form>

          <div className="ml-auto flex items-center gap-1.5 md:ml-0">
            {isStaff ? (
              <Link
                to="/admin"
                className="btn-ghost hidden px-3 py-2 text-xs xl:inline-flex"
                title="Panel administrativo"
              >
                <LayoutDashboard className="size-4" /> Administrar
              </Link>
            ) : null}

            {user ? (
              <div className="relative" ref={userMenuRef}>
                <button
                  type="button"
                  onClick={() => setUserMenuOpen((open) => !open)}
                  aria-expanded={userMenuOpen}
                  className="btn-ghost px-3 py-2 text-sm"
                >
                  <span className="flex size-7 items-center justify-center rounded-full bg-brand-700 text-xs font-bold text-white">
                    {user.name.trim().charAt(0).toUpperCase()}
                  </span>
                  <span className="hidden max-w-24 truncate sm:inline">{user.name.split(" ")[0]}</span>
                  <ChevronDown className="size-4" />
                </button>
                {userMenuOpen ? (
                  <div className="animate-pop-in absolute right-0 mt-2 w-56 overflow-hidden rounded-2xl border border-brand-100 bg-white p-1.5 shadow-soft">
                    <div className="px-3 py-2">
                      <p className="truncate text-sm font-bold text-ink">{user.name}</p>
                      <p className="truncate text-xs text-ink-soft">{user.email}</p>
                    </div>
                    <div className="my-1 h-px bg-brand-50" />
                    <Link to="/cuenta" className="flex items-center gap-2 rounded-xl px-3 py-2 text-sm font-medium text-ink hover:bg-brand-50">
                      <UserRound className="size-4 text-brand-600" /> Mi perfil
                    </Link>
                    <Link to="/cuenta/pedidos" className="flex items-center gap-2 rounded-xl px-3 py-2 text-sm font-medium text-ink hover:bg-brand-50">
                      <Package className="size-4 text-brand-600" /> Mis pedidos
                    </Link>
                    <Link to="/cuenta/favoritos" className="flex items-center gap-2 rounded-xl px-3 py-2 text-sm font-medium text-ink hover:bg-brand-50">
                      <Heart className="size-4 text-brand-600" /> Favoritos
                    </Link>
                    {isStaff ? (
                      <Link to="/admin" className="flex items-center gap-2 rounded-xl px-3 py-2 text-sm font-medium text-ink hover:bg-brand-50">
                        <LayoutDashboard className="size-4 text-brand-600" /> Administración
                      </Link>
                    ) : null}
                    <div className="my-1 h-px bg-brand-50" />
                    <button
                      type="button"
                      onClick={handleLogout}
                      className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-left text-sm font-medium text-rose-600 hover:bg-rose-50"
                    >
                      <LogOut className="size-4" /> Cerrar sesión
                    </button>
                  </div>
                ) : null}
              </div>
            ) : (
              <Link to="/ingresar" className="btn-ghost px-3 py-2 text-sm">
                <UserRound className="size-5" />
                <span className="hidden sm:inline">Ingresar</span>
              </Link>
            )}

            <Link
              to="/carrito"
              className="relative inline-flex items-center gap-2 rounded-full bg-brand-700 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-800"
              aria-label={`Carrito de compras, ${count} productos`}
            >
              <ShoppingBag className="size-4.5" />
              <span className="hidden sm:inline">Carrito</span>
              {count > 0 ? (
                <span className="absolute -top-1.5 -right-1.5 flex size-5 items-center justify-center rounded-full bg-sun-500 text-[10px] font-bold text-white shadow">
                  {count > 99 ? "99+" : count}
                </span>
              ) : null}
            </Link>
          </div>
        </div>

        <form onSubmit={submitSearch} className="container-page pb-3 md:hidden">
          <div className="relative">
            <Search className="pointer-events-none absolute top-1/2 left-4 size-4 -translate-y-1/2 text-ink-soft/70" />
            <input
              type="search"
              value={term}
              onChange={(event) => setTerm(event.target.value)}
              placeholder="Buscar productos…"
              aria-label="Buscar productos"
              className="input rounded-full py-2.5 pr-4 pl-10"
            />
          </div>
        </form>
      </header>

      {menuOpen ? (
        <div className="fixed inset-0 z-50 lg:hidden">
          <button
            type="button"
            className="absolute inset-0 bg-ink/40 backdrop-blur-sm"
            aria-label="Cerrar menú"
            onClick={() => setMenuOpen(false)}
          />
          <aside className="animate-pop-in absolute inset-y-0 left-0 flex w-80 max-w-[85vw] flex-col bg-cream p-5 shadow-soft">
            <div className="flex items-center justify-between">
              <Logo />
              <button
                type="button"
                className="btn-ghost px-2 py-2"
                aria-label="Cerrar menú"
                onClick={() => setMenuOpen(false)}
              >
                <X className="size-5" />
              </button>
            </div>
            <nav className="mt-6 flex flex-col gap-1" aria-label="Menú móvil">
              {NAV_LINKS.map((link) => (
                <NavLink
                  key={link.label}
                  to={link.to}
                  end={link.end}
                  onClick={() => setMenuOpen(false)}
                  className={({ isActive }) =>
                    `rounded-2xl px-4 py-3 text-sm font-semibold ${
                      isActive && !link.special
                        ? "bg-brand-100 text-brand-900"
                        : link.special
                          ? "text-sun-600"
                          : "text-ink hover:bg-brand-50"
                    }`
                  }
                >
                  {link.label}
                </NavLink>
              ))}
              <div className="my-2 h-px bg-brand-100" />
              {user ? (
                <>
                  <Link to="/cuenta" className="rounded-2xl px-4 py-3 text-sm font-semibold text-ink hover:bg-brand-50" onClick={() => setMenuOpen(false)}>
                    Mi cuenta
                  </Link>
                  <Link to="/cuenta/pedidos" className="rounded-2xl px-4 py-3 text-sm font-semibold text-ink hover:bg-brand-50" onClick={() => setMenuOpen(false)}>
                    Mis pedidos
                  </Link>
                  <Link to="/cuenta/favoritos" className="rounded-2xl px-4 py-3 text-sm font-semibold text-ink hover:bg-brand-50" onClick={() => setMenuOpen(false)}>
                    Favoritos
                  </Link>
                  {isStaff ? (
                    <Link to="/admin" className="rounded-2xl px-4 py-3 text-sm font-semibold text-brand-700 hover:bg-brand-50" onClick={() => setMenuOpen(false)}>
                      Panel administrativo
                    </Link>
                  ) : null}
                  <button
                    type="button"
                    className="rounded-2xl px-4 py-3 text-left text-sm font-semibold text-rose-600 hover:bg-rose-50"
                    onClick={() => {
                      setMenuOpen(false);
                      void handleLogout();
                    }}
                  >
                    Cerrar sesión
                  </button>
                </>
              ) : (
                <>
                  <Link to="/ingresar" className="btn-primary" onClick={() => setMenuOpen(false)}>
                    Ingresar
                  </Link>
                  <Link to="/registro" className="btn-secondary mt-2" onClick={() => setMenuOpen(false)}>
                    Crear cuenta
                  </Link>
                </>
              )}
            </nav>
            <div className="mt-auto rounded-2xl bg-brand-50 p-4 text-xs text-ink-soft">
              <p className="font-bold text-brand-800">{settings.store_name}</p>
              <p className="mt-1">{settings.address}</p>
              <p>{settings.phone}</p>
            </div>
          </aside>
        </div>
      ) : null}

      <main className="flex-1">
        <Outlet />
      </main>

      <footer className="mt-16 bg-brand-950 text-brand-100">
        <div className="container-page grid gap-10 py-12 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <div className="rounded-2xl bg-white/95 px-4 py-2.5 inline-block">
              <span className="text-2xl font-black tracking-tight">
                <span className="text-brand-800">petf</span>
                <span className="text-sun-500">🐾</span>
                <span className="text-brand-700">d</span>
              </span>
            </div>
            <p className="mt-4 max-w-xs text-sm leading-relaxed text-brand-100/80">
              {settings.tagline}. Alimento, premios y cuidado para perros, gatos, peces, aves y
              roedores, con entrega local o recogida en tienda.
            </p>
            <div className="mt-5 flex flex-wrap gap-2 text-[11px] font-semibold">
              <span className="rounded-full bg-white/10 px-3 py-1">💵 Efectivo</span>
              <span className="rounded-full bg-white/10 px-3 py-1">🏦 Transferencia</span>
            </div>
          </div>

          <div>
            <h3 className="text-sm font-bold tracking-wider text-white uppercase">Tienda</h3>
            <ul className="mt-4 space-y-2.5 text-sm text-brand-100/80">
              <li><Link className="hover:text-white" to="/tienda">Todos los productos</Link></li>
              <li><Link className="hover:text-white" to="/tienda?on_sale=1">Ofertas de la semana</Link></li>
              <li><Link className="hover:text-white" to="/tienda?category=perros">Para perros</Link></li>
              <li><Link className="hover:text-white" to="/tienda?category=gatos">Para gatos</Link></li>
              <li><Link className="hover:text-white" to="/cuenta/favoritos">Mis favoritos</Link></li>
            </ul>
          </div>

          <div>
            <h3 className="text-sm font-bold tracking-wider text-white uppercase">Atención</h3>
            <ul className="mt-4 space-y-3 text-sm text-brand-100/80">
              <li className="flex items-start gap-2.5">
                <MapPin className="mt-0.5 size-4 shrink-0 text-brand-300" /> {settings.address}
              </li>
              <li className="flex items-start gap-2.5">
                <Phone className="mt-0.5 size-4 shrink-0 text-brand-300" /> {settings.phone}
              </li>
              <li className="flex items-start gap-2.5">
                <Clock className="mt-0.5 size-4 shrink-0 text-brand-300" /> Lun a sáb 8:00 a.m. – 7:00 p.m.
              </li>
            </ul>
          </div>

          <div>
            <h3 className="text-sm font-bold tracking-wider text-white uppercase">Compra segura</h3>
            <ul className="mt-4 space-y-2.5 text-sm text-brand-100/80">
              <li>✅ Confirmación inmediata de tu pedido</li>
              <li>🚚 Entrega a domicilio o recogida</li>
              <li>↩️ Cancelación sin costo mientras esté pendiente</li>
              <li>🔒 Contraseñas cifradas y sesiones protegidas</li>
            </ul>
          </div>
        </div>
        <div className="border-t border-white/10">
          <div className="container-page flex flex-col items-center justify-between gap-2 py-5 text-xs text-brand-100/60 sm:flex-row">
            <span>© {new Date().getFullYear()} {settings.store_name}. Todos los derechos reservados.</span>
            <span>Proyecto académico de Calidad de Software · v1.0.0</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
