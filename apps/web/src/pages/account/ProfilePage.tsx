import { useState } from "react";
import type { FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { CalendarDays, KeyRound, Mail, Phone, ShieldCheck, UserRound } from "lucide-react";
import { FieldError } from "../../components/ui";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { api, ApiError, errorMessage } from "../../lib/api";
import { formatDate, ROLE_LABELS } from "../../lib/format";
import type { User } from "../../types";

export function ProfilePage() {
  const { user, updateUser, logout } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();

  const [profile, setProfile] = useState({ name: user?.name ?? "", phone: user?.phone ?? "" });
  const [profileErrors, setProfileErrors] = useState<Record<string, string>>({});
  const [savingProfile, setSavingProfile] = useState(false);

  const [passwords, setPasswords] = useState({ current: "", next: "", confirm: "" });
  const [passwordErrors, setPasswordErrors] = useState<Record<string, string>>({});
  const [savingPassword, setSavingPassword] = useState(false);

  if (!user) return null;

  const saveProfile = async (event: FormEvent) => {
    event.preventDefault();
    setSavingProfile(true);
    setProfileErrors({});
    try {
      const updated = await api<User>("/auth/me", {
        method: "PATCH",
        body: { name: profile.name.trim(), phone: profile.phone.trim() || null },
      });
      updateUser(updated);
      toast.success("Tus datos se actualizaron correctamente.");
    } catch (err) {
      if (err instanceof ApiError) setProfileErrors(err.fieldErrors);
      toast.error(errorMessage(err, "No se pudieron guardar los cambios."));
    } finally {
      setSavingProfile(false);
    }
  };

  const changePassword = async (event: FormEvent) => {
    event.preventDefault();
    setPasswordErrors({});
    if (passwords.next !== passwords.confirm) {
      setPasswordErrors({ confirm: "Las contraseñas nuevas no coinciden." });
      return;
    }
    setSavingPassword(true);
    try {
      await api("/auth/change-password", {
        method: "POST",
        body: { current_password: passwords.current, new_password: passwords.next },
      });
      toast.success("Contraseña actualizada. Inicia sesión con tu nueva clave.");
      await logout();
      navigate("/ingresar", { replace: true });
    } catch (err) {
      if (err instanceof ApiError) setPasswordErrors(err.fieldErrors);
      toast.error(errorMessage(err, "No se pudo cambiar la contraseña."));
    } finally {
      setSavingPassword(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="card overflow-hidden">
        <div className="bg-gradient-to-r from-brand-800 to-brand-600 px-6 py-7 text-white">
          <span className="pill bg-white/15 text-white">{ROLE_LABELS[user.role]}</span>
          <h1 className="mt-3 text-2xl font-black sm:text-3xl">Hola, {user.name.split(" ")[0]} 👋</h1>
          <p className="mt-1 text-sm text-brand-50/85">
            Administra tu información personal y la seguridad de tu cuenta.
          </p>
        </div>
        <dl className="grid gap-4 p-6 sm:grid-cols-3">
          <div className="flex items-center gap-3">
            <span className="flex size-10 items-center justify-center rounded-2xl bg-brand-50 text-brand-700"><Mail className="size-5" /></span>
            <div className="min-w-0">
              <dt className="text-xs font-semibold text-ink-soft">Correo</dt>
              <dd className="truncate text-sm font-bold text-ink">{user.email}</dd>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <span className="flex size-10 items-center justify-center rounded-2xl bg-brand-50 text-brand-700"><CalendarDays className="size-5" /></span>
            <div>
              <dt className="text-xs font-semibold text-ink-soft">Miembro desde</dt>
              <dd className="text-sm font-bold text-ink">{formatDate(user.created_at, false)}</dd>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <span className="flex size-10 items-center justify-center rounded-2xl bg-brand-50 text-brand-700"><ShieldCheck className="size-5" /></span>
            <div>
              <dt className="text-xs font-semibold text-ink-soft">Último ingreso</dt>
              <dd className="text-sm font-bold text-ink">{formatDate(user.last_login_at, true)}</dd>
            </div>
          </div>
        </dl>
      </div>

      <div className="grid gap-6 xl:grid-cols-2">
        <section className="card p-6">
          <h2 className="flex items-center gap-2 text-lg font-extrabold text-ink">
            <UserRound className="size-5 text-brand-700" /> Datos personales
          </h2>
          <form onSubmit={saveProfile} className="mt-5 space-y-4">
            <div>
              <label htmlFor="profile-name" className="label">Nombre completo</label>
              <input
                id="profile-name"
                className="input"
                value={profile.name}
                onChange={(event) => setProfile({ ...profile, name: event.target.value })}
                required
                minLength={2}
              />
              <FieldError message={profileErrors.name} />
            </div>
            <div>
              <label htmlFor="profile-phone" className="label">Teléfono</label>
              <div className="relative">
                <Phone className="pointer-events-none absolute top-1/2 left-4 size-4 -translate-y-1/2 text-ink-soft/60" />
                <input
                  id="profile-phone"
                  className="input pl-10"
                  value={profile.phone}
                  onChange={(event) => setProfile({ ...profile, phone: event.target.value })}
                  placeholder="300 123 4567"
                />
              </div>
              <FieldError message={profileErrors.phone} />
            </div>
            <button type="submit" className="btn-primary" disabled={savingProfile}>
              {savingProfile ? "Guardando…" : "Guardar cambios"}
            </button>
          </form>
        </section>

        <section className="card p-6">
          <h2 className="flex items-center gap-2 text-lg font-extrabold text-ink">
            <KeyRound className="size-5 text-brand-700" /> Cambiar contraseña
          </h2>
          <p className="mt-1 text-xs text-ink-soft">
            Al cambiarla se cerrarán todas tus sesiones. Deberás ingresar de nuevo con la nueva clave.
          </p>
          <form onSubmit={changePassword} className="mt-5 space-y-4" noValidate>
            <div>
              <label htmlFor="pw-current" className="label">Contraseña actual</label>
              <input
                id="pw-current"
                type="password"
                className="input"
                autoComplete="current-password"
                required
                value={passwords.current}
                onChange={(event) => setPasswords({ ...passwords, current: event.target.value })}
              />
              <FieldError message={passwordErrors.current_password} />
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="pw-next" className="label">Nueva contraseña</label>
                <input
                  id="pw-next"
                  type="password"
                  className="input"
                  autoComplete="new-password"
                  required
                  minLength={8}
                  value={passwords.next}
                  onChange={(event) => setPasswords({ ...passwords, next: event.target.value })}
                />
                <FieldError message={passwordErrors.new_password} />
              </div>
              <div>
                <label htmlFor="pw-confirm" className="label">Confirmar nueva</label>
                <input
                  id="pw-confirm"
                  type="password"
                  className="input"
                  autoComplete="new-password"
                  required
                  value={passwords.confirm}
                  onChange={(event) => setPasswords({ ...passwords, confirm: event.target.value })}
                />
                <FieldError message={passwordErrors.confirm} />
              </div>
            </div>
            <button type="submit" className="btn-secondary" disabled={savingPassword}>
              {savingPassword ? "Actualizando…" : "Actualizar contraseña"}
            </button>
          </form>
        </section>
      </div>
    </div>
  );
}
