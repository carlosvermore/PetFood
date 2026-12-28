import { useCallback, useEffect, useState } from "react";
import type { FormEvent } from "react";
import { Mail, Phone, Search, Users } from "lucide-react";
import { AdminPageHeader, AdminSection, InlineLoader, TableWrap } from "../../components/admin";
import { EmptyState, ErrorState } from "../../components/ui";
import { useStore } from "../../context/StoreContext";
import { api, errorMessage } from "../../lib/api";
import { formatDate, formatMoney } from "../../lib/format";
import type { Customer } from "../../types";

export function AdminCustomers() {
  const { settings } = useStore();
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [searchInput, setSearchInput] = useState("");
  const [q, setQ] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      if (q) params.set("q", q);
      setCustomers(await api<Customer[]>(`/admin/customers?${params.toString()}`));
    } catch (err) {
      setError(errorMessage(err, "No se pudieron cargar los clientes."));
    } finally {
      setLoading(false);
    }
  }, [q]);

  useEffect(() => {
    void load();
  }, [load]);

  const submit = (event: FormEvent) => {
    event.preventDefault();
    setQ(searchInput.trim());
  };

  return (
    <div className="space-y-5">
      <AdminPageHeader
        title="Clientes"
        description="Consulta los clientes registrados, su contacto y el valor de sus compras pagadas."
        actions={
          <form onSubmit={submit} className="relative">
            <Search className="pointer-events-none absolute top-1/2 left-3.5 size-4 -translate-y-1/2 text-ink-soft/60" />
            <input
              type="search"
              value={searchInput}
              onChange={(event) => setSearchInput(event.target.value)}
              placeholder="Buscar nombre, correo o teléfono…"
              aria-label="Buscar clientes"
              className="input w-72 rounded-full py-2 pr-20 pl-9 text-sm"
            />
            <button type="submit" className="btn-primary btn-sm absolute top-1/2 right-1 -translate-y-1/2">
              Buscar
            </button>
          </form>
        }
      />

      <AdminSection bodyClassName="p-0" title={`${customers.length} ${customers.length === 1 ? "cliente" : "clientes"}`}>
        {error ? (
          <div className="p-5">
            <ErrorState message={error} onRetry={() => void load()} />
          </div>
        ) : loading ? (
          <InlineLoader label="Cargando clientes…" />
        ) : customers.length === 0 ? (
          <EmptyState
            icon={<Users className="size-7" />}
            title={q ? "Sin resultados" : "Aún no hay clientes registrados"}
            description={
              q
                ? "Prueba con otro término de búsqueda."
                : "Los clientes aparecerán aquí cuando creen su cuenta en la tienda web o móvil."
            }
          />
        ) : (
          <TableWrap>
            <thead className="bg-brand-50/60">
              <tr>
                <th className="table-th">Cliente</th>
                <th className="table-th">Contacto</th>
                <th className="table-th">Registro</th>
                <th className="table-th">Pedidos</th>
                <th className="table-th">Total pagado</th>
                <th className="table-th">Estado</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-brand-50">
              {customers.map((customer) => (
                <tr key={customer.id} className="hover:bg-brand-50/40">
                  <td className="table-td">
                    <div className="flex items-center gap-3">
                      <span className="flex size-9 shrink-0 items-center justify-center rounded-full bg-brand-100 text-sm font-black text-brand-800">
                        {customer.name.trim().charAt(0).toUpperCase()}
                      </span>
                      <span className="font-bold text-ink">{customer.name}</span>
                    </div>
                  </td>
                  <td className="table-td">
                    <p className="flex items-center gap-1.5 text-xs text-ink-soft">
                      <Mail className="size-3.5" /> {customer.email}
                    </p>
                    {customer.phone ? (
                      <p className="mt-0.5 flex items-center gap-1.5 text-xs text-ink-soft">
                        <Phone className="size-3.5" /> {customer.phone}
                      </p>
                    ) : null}
                  </td>
                  <td className="table-td text-xs whitespace-nowrap text-ink-soft">
                    {formatDate(customer.created_at, false)}
                  </td>
                  <td className="table-td font-bold">{customer.order_count}</td>
                  <td className="table-td font-extrabold text-brand-800">
                    {formatMoney(customer.total_spent_cents, settings)}
                  </td>
                  <td className="table-td">
                    <span
                      className={`pill ${
                        customer.is_active ? "bg-emerald-100 text-emerald-800" : "bg-slate-200 text-slate-600"
                      }`}
                    >
                      {customer.is_active ? "Activo" : "Inactivo"}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </TableWrap>
        )}
      </AdminSection>
    </div>
  );
}
