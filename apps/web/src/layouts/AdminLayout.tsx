import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  Boxes,
  ClipboardList,
  ExternalLink,
  FileBarChart,
  LayoutDashboard,
  LogOut,
  Menu,
  Package,
  ScrollText,
  Settings,
  ShieldCheck,
  Tags,
  Users,
  X,
} from "lucide-react";
import { Logo } from "../components/Logo";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { ROLE_LABELS } from "../lib/format";

interface NavItem {
  to: string;
  label: string;
  icon: typeof LayoutDashboard;
  end?: boolean;
  adminOnly?: boolean;
}

const NAV_SECTIONS: { title: string; items: NavItem[] }[] = [
  {
    title: "Operación",
    items: [
      { to: "/admin", label: "Tablero", icon: LayoutDashboard, end: true },
      { to: "/admin/pedidos", label: "Pedidos", icon: ClipboardList },
      { to: "/admin/inventario", label: "Inventario", icon: Boxes },
      { to: "/admin/clientes", label: "Clientes", icon: Users },
    ],
  },
  {
    title: "Catálogo",
    items: [
      { to: "/admin/productos", label: "Productos", icon: Package },
      { to: "/admin/categorias", label: "Categorías", icon: Tags },
    ],
  },
  {
    title: "Administración",
    items: [
      { to: "/admin/usuarios", label: "Usuarios", icon: ShieldCheck, adminOnly: true },
      { to: "/admin/reportes", label: "Reportes", icon: FileBarChart },
      { to: "/admin/configuracion", label: "Configuración", icon: Settings, adminOnly: true },
      { to: "/admin/auditoria", label: "Auditoría", icon: ScrollText, adminOnly: true },
    ],
  },
];

export function AdminLayout() {
  const { user, isAdmin, logout } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    setMenuOpen(false);
  }, [location.pathname]);

  const handleLogout = async () => {
    await logout();
    toast.info("Sesión cerrada.");
    navigate("/ingresar", { replace: true });
  };

  const renderNav = () => (
    <nav className="flex flex-1 flex-col gap-6 overflow-y-auto px-3 py-4" aria-label="Navegación administrativa">
      {NAV_SECTIONS.map((section) => {
        const items = section.items.filter((item) => !item.adminOnly || isAdmin);
        if (items.length === 0) return null;
        return (
          <div key={section.title}>
            <p className="px-3 pb-2 text-[10px] font-bold tracking-[0.14em] text-brand-100/50 uppercase">
              {section.title}
            </p>
            <div className="space-y-1">
              {items.map(({ to, label, icon: Icon, end }) => (
                <NavLink
                  key={to}
                  to={to}
                  end={end}
                  className={({ isActive }) =>
                    `flex items-center gap-3 rounded-2xl px-3 py-2.5 text-sm font-semibold transition ${
                      isActive
                        ? "bg-white text-brand-900 shadow-sm"
                        : "text-brand-50/80 hover:bg-white/10 hover:text-white"
                    }`
                  }
                >
                  <Icon className="size-4.5 shrink-0" />
                  {label}
                </NavLink>
              ))}
            </div>
          </div>
        );
      })}
    </nav>
  );

  const brandBlock = (
    <div className="flex items-center justify-between gap-2 px-5 pt-5 pb-3">
      <div className="rounded-2xl bg-white/95 px-3 py-1.5">
        <Logo to="/admin" compact />
      </div>
      <span className="rounded-full bg-white/10 px-2.5 py-1 text-[10px] font-bold tracking-wider text-brand-100 uppercase">
        Admin
      </span>
    </div>
  );

  const userBlock = (
    <div className="border-t border-white/10 p-3">
      <div className="flex items-center gap-3 rounded-2xl bg-white/5 px-3 py-2.5">
        <span className="flex size-9 shrink-0 items-center justify-center rounded-full bg-sun-500 text-sm font-black text-white">
          {user?.name.trim().charAt(0).toUpperCase() ?? "?"}
        </span>
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-bold text-white">{user?.name}</p>
          <p className="truncate text-[11px] text-brand-100/70">
            {user ? ROLE_LABELS[user.role] : ""}
          </p>
        </div>
        <button
          type="button"
          onClick={() => void handleLogout()}
          aria-label="Cerrar sesión"
          title="Cerrar sesión"
          className="rounded-full p-2 text-brand-100/70 transition hover:bg-white/10 hover:text-white"
        >
          <LogOut className="size-4" />
        </button>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-cream">
      {/* Sidebar escritorio */}
      <aside className="sticky top-0 hidden h-screen w-64 shrink-0 flex-col bg-brand-950 lg:flex">
        {brandBlock}
        {renderNav()}
        {userBlock}
      </aside>

      {/* Sidebar móvil */}
      {menuOpen ? (
        <div className="fixed inset-0 z-50 lg:hidden">
          <button
            type="button"
            className="absolute inset-0 bg-ink/45 backdrop-blur-sm"
            aria-label="Cerrar menú"
            onClick={() => setMenuOpen(false)}
          />
          <aside className="animate-pop-in absolute inset-y-0 left-0 flex w-72 max-w-[85vw] flex-col bg-brand-950 shadow-soft">
            <div className="flex items-center justify-between">
              {brandBlock}
              <button
                type="button"
                className="mr-3 rounded-full p-2 text-brand-100 hover:bg-white/10"
                aria-label="Cerrar menú"
                onClick={() => setMenuOpen(false)}
              >
                <X className="size-5" />
              </button>
            </div>
            {renderNav()}
            {userBlock}
          </aside>
        </div>
      ) : null}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-15 items-center gap-3 border-b border-brand-100/80 bg-cream/90 px-4 backdrop-blur-md sm:px-6 lg:px-8">
          <button
            type="button"
            className="btn-ghost -ml-2 px-2 py-2 lg:hidden"
            aria-label="Abrir menú administrativo"
            onClick={() => setMenuOpen(true)}
          >
            <Menu className="size-5" />
          </button>
          <div className="min-w-0">
            <p className="truncate text-sm font-extrabold text-ink">Panel administrativo</p>
            <p className="hidden truncate text-[11px] text-ink-soft sm:block">
              Gestiona pedidos, catálogo, inventario y clientes de tu tienda
            </p>
          </div>
          <Link to="/" className="btn-secondary btn-sm ml-auto shrink-0">
            <ExternalLink className="size-3.5" /> Ver tienda
          </Link>
        </header>

        <main className="flex-1 px-4 py-6 sm:px-6 lg:px-8 lg:py-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
