import { useState } from "react";
import type { FormEvent } from "react";
import { CalendarRange, Download, FileSpreadsheet, Filter } from "lucide-react";
import { AdminPageHeader, AdminSection } from "../../components/admin";
import { useToast } from "../../context/ToastContext";
import { apiDownload, errorMessage } from "../../lib/api";

export function AdminReports() {
  const toast = useToast();
  const today = new Date().toISOString().slice(0, 10);
  const thirtyDaysAgo = new Date(Date.now() - 29 * 86_400_000).toISOString().slice(0, 10);
  const [dateFrom, setDateFrom] = useState(thirtyDaysAgo);
  const [dateTo, setDateTo] = useState(today);
  const [downloading, setDownloading] = useState(false);
  const [lastDownload, setLastDownload] = useState<string | null>(null);

  const download = async (event: FormEvent) => {
    event.preventDefault();
    if (dateFrom && dateTo && dateFrom > dateTo) {
      toast.error("La fecha inicial no puede ser posterior a la fecha final.");
      return;
    }
    setDownloading(true);
    try {
      const params = new URLSearchParams();
      if (dateFrom) params.set("date_from", dateFrom);
      if (dateTo) params.set("date_to", dateTo);
      const { blob, filename } = await apiDownload(`/admin/reports/sales.csv?${params.toString()}`);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
      setLastDownload(filename);
      toast.success("Reporte CSV generado y descargado.");
    } catch (err) {
      toast.error(errorMessage(err, "No se pudo generar el reporte."));
    } finally {
      setDownloading(false);
    }
  };

  const presets = [
    { label: "Hoy", from: today, to: today },
    { label: "Últimos 7 días", from: new Date(Date.now() - 6 * 86_400_000).toISOString().slice(0, 10), to: today },
    { label: "Últimos 30 días", from: thirtyDaysAgo, to: today },
    { label: "Todo el histórico", from: "", to: "" },
  ];

  return (
    <div className="space-y-5">
      <AdminPageHeader
        title="Reportes de ventas"
        description="Descarga el histórico de pedidos en formato CSV compatible con Excel, Google Sheets y herramientas de análisis."
      />

      <div className="grid items-start gap-6 lg:grid-cols-[1.1fr_0.9fr]">
        <AdminSection title="Exportar pedidos" description="Selecciona el rango de fechas (UTC) a incluir">
          <form onSubmit={download} className="grid gap-4">
            <div className="flex flex-wrap gap-2">
              {presets.map((preset) => (
                <button
                  key={preset.label}
                  type="button"
                  onClick={() => {
                    setDateFrom(preset.from);
                    setDateTo(preset.to);
                  }}
                  className={`rounded-full border px-3.5 py-1.5 text-xs font-bold transition ${
                    dateFrom === preset.from && dateTo === preset.to
                      ? "border-brand-700 bg-brand-700 text-white"
                      : "border-brand-100 bg-white text-ink-soft hover:border-brand-300"
                  }`}
                >
                  {preset.label}
                </button>
              ))}
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="report-from" className="label">Desde</label>
                <input
                  id="report-from"
                  type="date"
                  className="input"
                  value={dateFrom}
                  max={dateTo || undefined}
                  onChange={(event) => setDateFrom(event.target.value)}
                />
              </div>
              <div>
                <label htmlFor="report-to" className="label">Hasta</label>
                <input
                  id="report-to"
                  type="date"
                  className="input"
                  value={dateTo}
                  min={dateFrom || undefined}
                  onChange={(event) => setDateTo(event.target.value)}
                />
              </div>
            </div>

            <div className="flex items-start gap-2.5 rounded-2xl bg-brand-50 p-4 text-xs text-ink-soft">
              <Filter className="mt-0.5 size-4 shrink-0 text-brand-700" />
              <span>
                Si dejas ambos campos vacíos se exportan todos los pedidos. Los importes se expresan en la
                moneda configurada en la tienda y el archivo incluye BOM UTF-8 para abrirse correctamente en Excel.
              </span>
            </div>

            <div className="flex flex-wrap items-center gap-3">
              <button type="submit" className="btn-primary" disabled={downloading}>
                <Download className="size-4" /> {downloading ? "Generando reporte…" : "Descargar CSV"}
              </button>
              {lastDownload ? (
                <span className="text-xs text-ink-soft">
                  Último archivo: <span className="font-mono">{lastDownload}</span>
                </span>
              ) : null}
            </div>
          </form>
        </AdminSection>

        <AdminSection title="¿Qué incluye el archivo?" description="Columnas del reporte de ventas">
          <div className="overflow-hidden rounded-2xl border border-brand-100">
            <table className="w-full text-sm">
              <thead className="bg-brand-50/70 text-left text-[11px] font-bold tracking-wide text-ink-soft uppercase">
                <tr>
                  <th className="px-4 py-2.5">Columna</th>
                  <th className="px-4 py-2.5">Descripción</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-brand-50">
                {[
                  ["codigo", "Código único del pedido (PF-año-secuencia)"],
                  ["fecha_utc", "Fecha y hora de creación en UTC (ISO 8601)"],
                  ["cliente / correo", "Nombre y correo del cliente"],
                  ["estado", "Estado actual del pedido"],
                  ["entrega", "DELIVERY o PICKUP"],
                  ["metodo_pago", "CASH o TRANSFER"],
                  ["estado_pago", "PENDING, PAID o REFUNDED"],
                  ["subtotal / envio / total", "Importes monetarios"],
                  ["moneda", "Código ISO de la moneda (COP por defecto)"],
                  ["unidades", "Total de unidades del pedido"],
                ].map(([column, description]) => (
                  <tr key={column}>
                    <td className="px-4 py-2.5 font-mono text-xs font-semibold text-brand-800">{column}</td>
                    <td className="px-4 py-2.5 text-xs text-ink-soft">{description}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mt-4 flex items-start gap-2 text-xs text-ink-soft">
            <FileSpreadsheet className="mt-0.5 size-4 shrink-0 text-emerald-600" />
            Cada exportación queda registrada en la bitácora de auditoría para fines de control interno.
          </p>
        </AdminSection>
      </div>

      <AdminSection title="Buenas prácticas" description="Recomendaciones para el análisis de la información">
        <div className="grid gap-4 sm:grid-cols-3">
          {[
            {
              icon: CalendarRange,
              title: "Cierres periódicos",
              text: "Descarga el reporte al final de cada semana o mes y guárdalo como respaldo de tus ventas.",
            },
            {
              icon: FileSpreadsheet,
              title: "Análisis en hoja de cálculo",
              text: "Abre el CSV en Excel, LibreOffice o Google Sheets y crea tablas dinámicas por estado o método de pago.",
            },
            {
              icon: Download,
              title: "Respaldo de la base",
              text: "El reporte no reemplaza los respaldos completos de la base de datos que puedes crear desde la app de escritorio.",
            },
          ].map(({ icon: Icon, title, text }) => (
            <div key={title} className="rounded-2xl bg-brand-50/60 p-4">
              <Icon className="size-5 text-brand-700" />
              <p className="mt-2 text-sm font-bold text-ink">{title}</p>
              <p className="mt-1 text-xs leading-relaxed text-ink-soft">{text}</p>
            </div>
          ))}
        </div>
      </AdminSection>
    </div>
  );
}
