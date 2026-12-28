import { Link } from "react-router-dom";
import { ArrowRight, Home, PawPrint } from "lucide-react";

export function NotFoundPage() {
  return (
    <div className="container-page flex flex-col items-center justify-center py-24 text-center">
      <div className="flex size-24 items-center justify-center rounded-full bg-brand-100 text-brand-700">
        <PawPrint className="size-12" />
      </div>
      <p className="mt-6 text-sm font-black tracking-[0.3em] text-brand-600 uppercase">Error 404</p>
      <h1 className="mt-2 text-3xl font-black tracking-tight text-ink sm:text-4xl">
        Esta huella no lleva a ningún lado
      </h1>
      <p className="mt-3 max-w-md text-sm leading-relaxed text-ink-soft sm:text-base">
        La página que buscas no existe o fue movida. Puede que el enlace esté incompleto, pero tu
        mascota sigue esperando su comida en la tienda.
      </p>
      <div className="mt-8 flex flex-wrap justify-center gap-3">
        <Link to="/" className="btn-primary">
          <Home className="size-4" /> Ir al inicio
        </Link>
        <Link to="/tienda" className="btn-secondary">
          Explorar tienda <ArrowRight className="size-4" />
        </Link>
      </div>
    </div>
  );
}
