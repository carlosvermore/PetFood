import { useCallback, useEffect, useState } from "react";
import { RefreshCw, ScrollText } from "lucide-react";
import { AdminPageHeader, AdminSection, InlineLoader, TableWrap } from "../../components/admin";
import { EmptyState, ErrorState } from "../../components/ui";
import { useStore } from "../../context/StoreContext";
import { api, errorMessage } from "../../lib/api";
import {
  auditActionLabel,
  auditEntityLabel,
  formatAuditDetail,
} from "../../lib/audit";
import { formatDate } from "../../lib/format";
import type { AuditLog } from "../../types";

const ENTITIES = [
  { value: "", label: "Todas las entidades" },
  { value: "order", label: "Pedidos" },
  { value: "product", label: "Productos" },
  { value: "category", label: "Categorías" },
  { value: "user", label: "Usuarios" },
  { value: "address", label: "Direcciones" },
  { value: "store_config", label: "Configuración" },
];

const ACTION_TONES: Record<string, string> = {
  "order.created": "bg-sky-100 text-sky-800",
  "order.status_changed": "bg-brand-100 text-brand-800",
  "order.cancelled_by_customer": "bg-rose-100 text-rose-700",
  "order.payment_marked_paid": "bg-emerald-100 text-emerald-800",
  "product.created": "bg-emerald-100 text-emerald-800",
  "product.updated": "bg-sun-100 text-sun-600",
  "product.image_uploaded": "bg-sun-100 text-sun-600",
  "product.deleted": "bg-rose-100 text-rose-700",
  "product.deactivated": "bg-slate-200 text-slate-700",
  "category.created": "bg-emerald-100 text-emerald-800",
  "category.updated": "bg-sun-100 text-sun-600",
  "category.deleted": "bg-rose-100 text-rose-700",
  "inventory.adjusted": "bg-violet-100 text-violet-800",
  "settings.updated": "bg-brand-100 text-brand-800",
  "user.created": "bg-emerald-100 text-emerald-800",
  "user.updated": "bg-sun-100 text-sun-600",
  "auth.login": "bg-slate-100 text-slate-700",
  "auth.registered": "bg-slate-100 text-slate-700",
  "auth.profile_updated": "bg-slate-100 text-slate-700",
  "auth.password_changed": "bg-slate-100 text-slate-700",
  "address.created": "bg-emerald-100 text-emerald-800",
  "address.updated": "bg-sun-100 text-sun-600",
  "address.deleted": "bg-rose-100 text-rose-700",
  "demo.seeded": "bg-sky-100 text-sky-800",
};

export function AdminAudit() {
  const { settings } = useStore();
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [entity, setEntity] = useState("");
  const [limit, setLimit] = useState("150");

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams({ limit });
      if (entity) params.set("entity", entity);
      setLogs(await api<AuditLog[]>(`/admin/audit-logs?${params.toString()}`));
    } catch (err) {
      setError(errorMessage(err, "No se pudo cargar la bitácora."));
    } finally {
      setLoading(false);
    }
  }, [entity, limit]);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <div className="space-y-5">
      <AdminPageHeader
        title="Auditoría"
        description="Registro inmutable de las acciones sensibles realizadas en el sistema. Permite rastrear quién hizo qué y cuándo."
        actions={
          <button type="button" className="btn-secondary btn-sm" onClick={() => void load()}>
            <RefreshCw className={`size-4 ${loading ? "animate-spin" : ""}`} /> Actualizar
          </button>
        }
      />

      <div className="card flex flex-wrap items-center gap-3 p-4">
        <div>
          <label htmlFor="audit-entity" className="label">Entidad</label>
          <select
            id="audit-entity"
            className="input w-52 rounded-full py-2 text-sm"
            value={entity}
            onChange={(event) => setEntity(event.target.value)}
          >
            {ENTITIES.map((item) => (
              <option key={item.value} value={item.value}>
                {item.label}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="audit-limit" className="label">Límite</label>
          <select
            id="audit-limit"
            className="input w-36 rounded-full py-2 text-sm"
            value={limit}
            onChange={(event) => setLimit(event.target.value)}
          >
            <option value="50">50 registros</option>
            <option value="150">150 registros</option>
            <option value="500">500 registros</option>
          </select>
        </div>
        <p className="ml-auto max-w-md text-xs text-ink-soft">
          Cada registro incluye el actor, la acción, la entidad afectada, su identificador y el
          detalle de la acción. El JSON original aparece al pasar el cursor sobre el detalle.
        </p>
      </div>

      <AdminSection bodyClassName="p-0" title={`${logs.length} ${logs.length === 1 ? "evento" : "eventos"}`}>
        {error ? (
          <div className="p-5">
            <ErrorState message={error} onRetry={() => void load()} />
          </div>
        ) : loading && logs.length === 0 ? (
          <InlineLoader label="Cargando bitácora…" />
        ) : logs.length === 0 ? (
          <EmptyState
            icon={<ScrollText className="size-7" />}
            title="Sin eventos registrados"
            description="Las acciones de administradores, empleados y clientes aparecerán aquí."
          />
        ) : (
          <TableWrap>
            <thead className="bg-brand-50/60">
              <tr>
                <th className="table-th">Fecha</th>
                <th className="table-th">Actor</th>
                <th className="table-th">Acción</th>
                <th className="table-th">Entidad</th>
                <th className="table-th">Detalle</th>
              </tr>
            </thead>
            <tbody className={`divide-y divide-brand-50 ${loading ? "opacity-60" : ""}`}>
              {logs.map((log) => {
                const hasDetail = log.detail != null && Object.keys(log.detail).length > 0;
                const rawDetail = hasDetail ? JSON.stringify(log.detail) : null;
                return (
                  <tr key={log.id} className="align-top hover:bg-brand-50/40">
                    <td className="table-td text-xs whitespace-nowrap text-ink-soft">
                      {formatDate(log.created_at)}
                    </td>
                    <td className="table-td text-xs">
                      <span className="font-semibold text-ink">{log.actor_email ?? "Sistema"}</span>
                    </td>
                    <td className="table-td">
                      <span
                        className={`pill text-[11px] ${ACTION_TONES[log.action] ?? "bg-brand-50 text-brand-800"}`}
                        title={log.action}
                      >
                        {auditActionLabel(log.action)}
                      </span>
                    </td>
                    <td className="table-td text-xs">
                      <span className="font-semibold text-ink" title={log.entity}>
                        {auditEntityLabel(log.entity)}
                      </span>
                      {log.entity_id ? <span className="text-ink-soft"> #{log.entity_id}</span> : null}
                    </td>
                    <td className="table-td max-w-80">
                      {rawDetail ? (
                        <span
                          className="block text-xs text-ink-soft line-clamp-2"
                          title={rawDetail}
                        >
                          {formatAuditDetail(log.action, log.detail, settings)}
                        </span>
                      ) : (
                        <span className="text-xs text-ink-soft">—</span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </TableWrap>
        )}
      </AdminSection>
    </div>
  );
}
