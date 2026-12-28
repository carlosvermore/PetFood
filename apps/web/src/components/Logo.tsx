import { Link } from "react-router-dom";

export function Logo({ to = "/", compact = false }: { to?: string; compact?: boolean }) {
  return (
    <Link
      to={to}
      aria-label="PetFood, ir al inicio"
      className={`inline-flex items-baseline font-black tracking-tight ${compact ? "text-xl" : "text-3xl"}`}
    >
      <span className="text-brand-800">petf</span>
      <span
        aria-hidden="true"
        className={`mx-0.5 inline-block -translate-y-0.5 text-sun-500 ${compact ? "text-lg" : "text-2xl"}`}
      >
        🐾
      </span>
      <span className="text-brand-700">d</span>
    </Link>
  );
}
