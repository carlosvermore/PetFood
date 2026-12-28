import { useState } from "react";
import type { ChangeEvent, FormEvent } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { ArrowRight, Check, Lock, Mail, Phone, UserRound } from "lucide-react";
import { FieldError } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { ApiError, errorMessage } from "../lib/api";

interface LocationState {
  from?: string;
}

export function RegisterPage() {
  const { user, register } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as LocationState | null)?.from;

  const [form, setForm] = useState({ name: "", email: "", phone: "", password: "", confirm: "" });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});

  if (user && !loading) {
    return <Navigate to={from ?? "/"} replace />;
  }

  const update = (field: keyof typeof form) => (event: ChangeEvent<HTMLInputElement>) =>
    setForm((current) => ({ ...current, [field]: event.target.value }));

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    if (form.password !== form.confirm) {
      setFieldErrors({ confirm: "Las contraseñas no coinciden." });
      return;
    }
    setFieldErrors({});
    setLoading(true);
    try {
      const created = await register({
        name: form.name.trim(),
        email: form.email.trim(),
        phone: form.phone.trim() || undefined,
        password: form.password,
      });
      toast.success(`¡Bienvenido a PetFood, ${created.name.split(" ")[0]}!`);
      navigate(from ?? "/", { replace: true });
    } catch (err) {
      if (err instanceof ApiError) {
        setFieldErrors(err.fieldErrors);
        setError(err.message);
      } else {
        setError(errorMessage(err, "No se pudo crear la cuenta."));
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container-page py-10">
      <div className="mx-auto grid max-w-5xl overflow-hidden rounded-4xl border border-brand-100 bg-white shadow-soft lg:grid-cols-2">
        <div className="relative hidden flex-col justify-between bg-gradient-to-br from-brand-800 via-brand-700 to-brand-500 p-10 text-white lg:flex">
          <div className="pointer-events-none absolute -top-20 -left-16 size-64 rounded-full bg-white/10" />
          <div className="pointer-events-none absolute right-[-70px] bottom-[-60px] size-72 rounded-full bg-sun-400/30" />
          <div className="relative">
            <span className="inline-flex items-baseline text-3xl font-black tracking-tight">
              <span className="text-white">petf</span>
              <span className="mx-0.5 text-2xl text-sun-300">🐾</span>
              <span className="text-brand-100">d</span>
            </span>
            <h2 className="mt-10 text-4xl leading-tight font-black">
              Crea tu cuenta y
              <br />
              consiente a tu mascota.
            </h2>
            <p className="mt-4 max-w-sm leading-relaxed text-brand-50/90">
              Con tu cuenta puedes guardar direcciones, marcar favoritos y seguir cada etapa de tus
              pedidos.
            </p>
          </div>
          <ul className="relative space-y-3 text-sm">
            {[
              "Pedidos más rápidos con direcciones guardadas",
              "Lista de favoritos siempre disponible",
              "Historial y seguimiento de cada compra",
              "Atención desde la web y la app Android",
            ].map((item) => (
              <li key={item} className="flex items-center gap-3">
                <span className="flex size-5 items-center justify-center rounded-full bg-white/20">
                  <Check className="size-3.5" />
                </span>
                {item}
              </li>
            ))}
          </ul>
        </div>

        <div className="p-7 sm:p-10">
          <span className="eyebrow">Crear cuenta</span>
          <h1 className="mt-3 text-3xl font-black tracking-tight text-ink">Únete a PetFood</h1>
          <p className="mt-2 text-sm text-ink-soft">
            ¿Ya tienes cuenta?{" "}
            <Link to="/ingresar" state={{ from }} className="link">
              Inicia sesión
            </Link>
            .
          </p>

          <form onSubmit={onSubmit} className="mt-7 space-y-4" noValidate>
            <div>
              <label htmlFor="reg-name" className="label">Nombre completo</label>
              <div className="relative">
                <UserRound className="pointer-events-none absolute top-1/2 left-4 size-4 -translate-y-1/2 text-ink-soft/60" />
                <input id="reg-name" className="input pl-10" required minLength={2} value={form.name} onChange={update("name")} placeholder="Laura Gómez" autoComplete="name" />
              </div>
              <FieldError message={fieldErrors.name} />
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="reg-email" className="label">Correo electrónico</label>
                <div className="relative">
                  <Mail className="pointer-events-none absolute top-1/2 left-4 size-4 -translate-y-1/2 text-ink-soft/60" />
                  <input id="reg-email" type="email" className="input pl-10" required value={form.email} onChange={update("email")} placeholder="tu@correo.com" autoComplete="email" />
                </div>
                <FieldError message={fieldErrors.email} />
              </div>
              <div>
                <label htmlFor="reg-phone" className="label">Teléfono (opcional)</label>
                <div className="relative">
                  <Phone className="pointer-events-none absolute top-1/2 left-4 size-4 -translate-y-1/2 text-ink-soft/60" />
                  <input id="reg-phone" type="tel" className="input pl-10" value={form.phone} onChange={update("phone")} placeholder="300 123 4567" autoComplete="tel" />
                </div>
                <FieldError message={fieldErrors.phone} />
              </div>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="reg-password" className="label">Contraseña</label>
                <div className="relative">
                  <Lock className="pointer-events-none absolute top-1/2 left-4 size-4 -translate-y-1/2 text-ink-soft/60" />
                  <input id="reg-password" type="password" className="input pl-10" required minLength={8} value={form.password} onChange={update("password")} placeholder="Mín. 8 caracteres" autoComplete="new-password" />
                </div>
                <FieldError message={fieldErrors.password} />
              </div>
              <div>
                <label htmlFor="reg-confirm" className="label">Confirmar contraseña</label>
                <div className="relative">
                  <Lock className="pointer-events-none absolute top-1/2 left-4 size-4 -translate-y-1/2 text-ink-soft/60" />
                  <input id="reg-confirm" type="password" className="input pl-10" required value={form.confirm} onChange={update("confirm")} placeholder="Repite tu clave" autoComplete="new-password" />
                </div>
                <FieldError message={fieldErrors.confirm} />
              </div>
            </div>
            <p className="text-xs text-ink-soft">
              Usa al menos 8 caracteres, con letras y números. Nunca compartas tu contraseña.
            </p>

            {error ? (
              <p role="alert" className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-medium text-rose-700">
                {error}
              </p>
            ) : null}

            <button type="submit" disabled={loading} className="btn-primary w-full py-3">
              {loading ? "Creando cuenta…" : "Crear mi cuenta"} <ArrowRight className="size-4" />
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
