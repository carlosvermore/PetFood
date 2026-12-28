import { useState } from "react";
import type { FormEvent } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { ArrowRight, Lock, Mail, ShieldCheck } from "lucide-react";
import { FieldError } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { ApiError, errorMessage } from "../lib/api";

interface LocationState {
  from?: string;
}

export function LoginPage() {
  const { user, login } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as LocationState | null)?.from;

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});

  if (user && !loading) {
    return <Navigate to={from ?? (user.role === "CUSTOMER" ? "/" : "/admin")} replace />;
  }

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setLoading(true);
    setError(null);
    setFieldErrors({});
    try {
      const signedIn = await login(email.trim(), password);
      toast.success(`¡Hola de nuevo, ${signedIn.name.split(" ")[0]}!`);
      navigate(from ?? (signedIn.role === "CUSTOMER" ? "/" : "/admin"), { replace: true });
    } catch (err) {
      if (err instanceof ApiError) {
        setFieldErrors(err.fieldErrors);
        setError(err.message);
      } else {
        setError(errorMessage(err, "No se pudo iniciar sesión."));
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container-page py-10">
      <div className="mx-auto grid max-w-5xl overflow-hidden rounded-4xl border border-brand-100 bg-white shadow-soft lg:grid-cols-2">
        <div className="relative hidden flex-col justify-between bg-gradient-to-br from-brand-900 via-brand-800 to-brand-600 p-10 text-white lg:flex">
          <div className="pointer-events-none absolute -top-16 -right-16 size-56 rounded-full bg-white/10" />
          <div className="pointer-events-none absolute -bottom-20 -left-10 size-64 rounded-full bg-sun-500/25" />
          <div className="relative">
            <span className="inline-flex items-baseline text-3xl font-black tracking-tight">
              <span className="text-white">petf</span>
              <span className="mx-0.5 text-2xl text-sun-300">🐾</span>
              <span className="text-brand-200">d</span>
            </span>
            <h2 className="mt-10 text-4xl leading-tight font-black">
              Qué bueno tenerte
              <br />
              de vuelta.
            </h2>
            <p className="mt-4 max-w-sm leading-relaxed text-brand-50/85">
              Entra para seguir tus pedidos, guardar tus direcciones y tener a mano los productos
              favoritos de tu mascota.
            </p>
          </div>
          <div className="relative space-y-4 text-sm">
            {[
              "Seguimiento de pedidos en tiempo real",
              "Favoritos y direcciones guardadas",
              "Compra protegida y cancelación sencilla",
            ].map((item) => (
              <p key={item} className="flex items-center gap-3">
                <ShieldCheck className="size-5 text-brand-200" /> {item}
              </p>
            ))}
          </div>
        </div>

        <div className="p-7 sm:p-10">
          <span className="eyebrow">Iniciar sesión</span>
          <h1 className="mt-3 text-3xl font-black tracking-tight text-ink">Bienvenido a PetFood</h1>
          <p className="mt-2 text-sm text-ink-soft">
            Ingresa con tu correo y contraseña. ¿No tienes cuenta?{" "}
            <Link to="/registro" state={{ from }} className="link">
              Regístrate gratis
            </Link>
            .
          </p>

          <form onSubmit={onSubmit} className="mt-7 space-y-4" noValidate>
            <div>
              <label htmlFor="login-email" className="label">Correo electrónico</label>
              <div className="relative">
                <Mail className="pointer-events-none absolute top-1/2 left-4 size-4 -translate-y-1/2 text-ink-soft/60" />
                <input
                  id="login-email"
                  type="email"
                  autoComplete="email"
                  required
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  className="input pl-10"
                  placeholder="tu@correo.com"
                />
              </div>
              <FieldError message={fieldErrors.email} />
            </div>
            <div>
              <label htmlFor="login-password" className="label">Contraseña</label>
              <div className="relative">
                <Lock className="pointer-events-none absolute top-1/2 left-4 size-4 -translate-y-1/2 text-ink-soft/60" />
                <input
                  id="login-password"
                  type="password"
                  autoComplete="current-password"
                  required
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  className="input pl-10"
                  placeholder="••••••••"
                />
              </div>
              <FieldError message={fieldErrors.password} />
            </div>

            {error ? (
              <p role="alert" className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-medium text-rose-700">
                {error}
              </p>
            ) : null}

            <button type="submit" disabled={loading} className="btn-primary w-full py-3">
              {loading ? "Ingresando…" : "Ingresar a mi cuenta"} <ArrowRight className="size-4" />
            </button>
          </form>

          <div className="mt-6 rounded-2xl border border-dashed border-brand-200 bg-brand-50/60 p-4 text-xs text-ink-soft">
            <p className="font-bold text-brand-800">Acceso de demostración (administrador)</p>
            <p className="mt-1">
              Correo: <code className="font-mono text-ink">admin@petfood.com</code> · Contraseña:{" "}
              <code className="font-mono text-ink">Admin1234!</code>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
