import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { Heart, LogOut, MapPin, Package, UserRound } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { ROLE_LABELS } from "../lib/format";

const TABS = [
  { to: "/cuenta", label: "Mi perfil", icon: UserRound, end: true },
  { to: "/cuenta/pedidos", label: "Mis pedidos", icon: Package, end: false },
  { to: "/cuenta/direcciones", label: "Direcciones", icon: MapPin, end: false },
  { to: "/cuenta/favoritos", label: "Favoritos", icon: Heart, end: false },
];

export function AccountLayout() {
  const { user, logout } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();

  if (!user) return null;

  const handleLogout = async () => {
    await logout();
    toast.info("Sesión cerrada.");
    navigate("/");
  };

  return (
    <div className="container-page py-8">
      <div className="grid items-start gap-8 lg:grid-cols-[270px_1fr]">
        <aside className="card p-5 lg:sticky lg:top-28">
          <div className="flex items-center gap-3">
            <span className="flex size-12 shrink-0 items-center justify-center rounded-full bg-brand-700 text-lg font-black text-white">
              {user.name.trim().charAt(0).toUpperCase()}
            </span>
            <div className="min-w-0">
              <p className="truncate font-extrabold text-ink">{user.name}</p>
              <p className="truncate text-xs text-ink-soft">{user.email}</p>
            </div>
          </div>
          <span className="pill mt-3 bg-brand-50 text-brand-800">{ROLE_LABELS[user.role]}</span>

          <nav className="mt-5 flex gap-1 overflow-x-auto lg:flex-col" aria-label="Secciones de mi cuenta">
            {TABS.map(({ to, label, icon: Icon, end }) => (
              <NavLink
                key={to}
                to={to}
                end={end}
                className={({ isActive }) =>
                  `flex shrink-0 items-center gap-2.5 rounded-2xl px-3.5 py-2.5 text-sm font-semibold transition ${
                    isActive
                      ? "bg-brand-700 text-white"
                      : "text-ink-soft hover:bg-brand-50 hover:text-brand-800"
                  }`
                }
              >
                <Icon className="size-4.5" /> {label}
              </NavLink>
            ))}
          </nav>

          <button
            type="button"
            onClick={() => void handleLogout()}
            className="mt-4 flex w-full items-center gap-2.5 rounded-2xl px-3.5 py-2.5 text-sm font-semibold text-rose-600 transition hover:bg-rose-50"
          >
            <LogOut className="size-4.5" /> Cerrar sesión
          </button>
        </aside>

        <div className="min-w-0">
          <Outlet />
        </div>
      </div>
    </div>
  );
}
