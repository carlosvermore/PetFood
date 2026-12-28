import { useCallback, useEffect, useState } from "react";
import type { FormEvent } from "react";
import { Building2, CircleDollarSign, MapPin, Save, Store, Truck } from "lucide-react";
import { AdminPageHeader, AdminSection, InlineLoader } from "../../components/admin";
import { ErrorState, FieldError, Toggle } from "../../components/ui";
import { useStore } from "../../context/StoreContext";
import { useToast } from "../../context/ToastContext";
import { api, ApiError, errorMessage } from "../../lib/api";
import { formatMoney, fromMinorUnits, toMinorUnits } from "../../lib/format";
import type { StoreConfig } from "../../types";

interface SettingsForm {
  store_name: string;
  tagline: string;
  phone: string;
  email: string;
  address: string;
  currency: string;
  currency_symbol: string;
  currency_decimals: number;
  locale: string;
  delivery_fee: string;
  pickup_enabled: boolean;
  delivery_enabled: boolean;
}

export function AdminSettings() {
  const { refresh } = useStore();
  const toast = useToast();
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [form, setForm] = useState<SettingsForm | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const apply = (data: StoreConfig) => {
    setForm({
      store_name: data.store_name,
      tagline: data.tagline,
      phone: data.phone,
      email: data.email,
      address: data.address,
      currency: data.currency,
      currency_symbol: data.currency_symbol,
      currency_decimals: data.currency_decimals,
      locale: data.locale,
      delivery_fee: fromMinorUnits(data.delivery_fee_cents, data.currency_decimals),
      pickup_enabled: data.pickup_enabled,
      delivery_enabled: data.delivery_enabled,
    });
  };

  const load = useCallback(async () => {
    setLoading(true);
    setLoadError(null);
    try {
      apply(await api<StoreConfig>("/admin/settings"));
    } catch (err) {
      setLoadError(errorMessage(err, "No se pudo cargar la configuración."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const update = (patch: Partial<SettingsForm>) => {
    if (form) setForm({ ...form, ...patch });
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!form) return;
    setFieldErrors({});
    setFormError(null);

    const fee = toMinorUnits(form.delivery_fee, form.currency_decimals);
    const localErrors: Record<string, string> = {};
    if (form.store_name.trim().length < 2) localErrors.store_name = "El nombre de la tienda es obligatorio.";
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(form.email.trim())) localErrors.email = "Ingresa un correo válido.";
    if (!/^[A-Z]{3}$/.test(form.currency.trim().toUpperCase())) localErrors.currency = "Usa un código ISO de 3 letras, por ejemplo COP o USD.";
    if (fee === null) localErrors.delivery_fee = "Ingresa un valor de envío válido (puede ser 0).";
    if (!form.pickup_enabled && !form.delivery_enabled) {
      localErrors.channels = "Debe estar habilitado al menos un método de entrega.";
    }
    if (Object.keys(localErrors).length > 0) {
      setFieldErrors(localErrors);
      return;
    }

    setSaving(true);
    try {
      const saved = await api<StoreConfig>("/admin/settings", {
        method: "PUT",
        body: {
          store_name: form.store_name.trim(),
          tagline: form.tagline.trim(),
          phone: form.phone.trim(),
          email: form.email.trim(),
          address: form.address.trim(),
          currency: form.currency.trim().toUpperCase(),
          currency_symbol: form.currency_symbol.trim(),
          currency_decimals: form.currency_decimals,
          locale: form.locale.trim(),
          delivery_fee_cents: fee,
          pickup_enabled: form.pickup_enabled,
          delivery_enabled: form.delivery_enabled,
        },
      });
      apply(saved);
      await refresh();
      toast.success("Configuración de la tienda guardada.");
    } catch (err) {
      if (err instanceof ApiError) {
        setFieldErrors(err.fieldErrors);
        setFormError(err.message);
      } else {
        setFormError(errorMessage(err, "No se pudo guardar la configuración."));
      }
    } finally {
      setSaving(false);
    }
  };

  if (loading && !form) return <InlineLoader label="Cargando configuración…" />;
  if (loadError && !form) return <ErrorState message={loadError} onRetry={() => void load()} />;
  if (!form) return null;

  const previewSettings: Pick<StoreConfig, "currency" | "currency_decimals" | "locale"> = {
    currency: form.currency.toUpperCase() || "COP",
    currency_decimals: form.currency_decimals,
    locale: form.locale || "es-CO",
  };
  const feePreview = toMinorUnits(form.delivery_fee, form.currency_decimals) ?? 0;

  return (
    <div className="space-y-5">
      <AdminPageHeader
        title="Configuración de la tienda"
        description="Datos de contacto, moneda, costos de envío y canales de entrega. Los cambios se reflejan de inmediato en la web y la app móvil."
        actions={
          <button type="submit" form="settings-form" className="btn-primary btn-sm" disabled={saving}>
            <Save className="size-4" /> {saving ? "Guardando…" : "Guardar cambios"}
          </button>
        }
      />

      <form id="settings-form" onSubmit={submit} className="grid items-start gap-6 xl:grid-cols-[1.2fr_1fr]" noValidate>
        <div className="space-y-6">
          <AdminSection title="Identidad" description="Cómo se presenta tu tienda ante los clientes">
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="store-name" className="label">Nombre de la tienda</label>
                <div className="relative">
                  <Store className="pointer-events-none absolute top-1/2 left-3.5 size-4 -translate-y-1/2 text-ink-soft/60" />
                  <input id="store-name" className="input pl-10" value={form.store_name} onChange={(e) => update({ store_name: e.target.value })} required maxLength={120} />
                </div>
                <FieldError message={fieldErrors.store_name} />
              </div>
              <div>
                <label htmlFor="store-tagline" className="label">Eslogan</label>
                <input id="store-tagline" className="input" value={form.tagline} onChange={(e) => update({ tagline: e.target.value })} maxLength={200} placeholder="Todo para consentir a tu mascota" />
                <FieldError message={fieldErrors.tagline} />
              </div>
              <div>
                <label htmlFor="store-phone" className="label">Teléfono / WhatsApp</label>
                <input id="store-phone" className="input" value={form.phone} onChange={(e) => update({ phone: e.target.value })} maxLength={40} />
                <FieldError message={fieldErrors.phone} />
              </div>
              <div>
                <label htmlFor="store-email" className="label">Correo de contacto</label>
                <input id="store-email" type="email" className="input" value={form.email} onChange={(e) => update({ email: e.target.value })} required />
                <FieldError message={fieldErrors.email} />
              </div>
              <div className="sm:col-span-2">
                <label htmlFor="store-address" className="label">Dirección de la tienda</label>
                <div className="relative">
                  <MapPin className="pointer-events-none absolute top-1/2 left-3.5 size-4 -translate-y-1/2 text-ink-soft/60" />
                  <input id="store-address" className="input pl-10" value={form.address} onChange={(e) => update({ address: e.target.value })} maxLength={255} />
                </div>
                <FieldError message={fieldErrors.address} />
              </div>
            </div>
          </AdminSection>

          <AdminSection title="Entrega y moneda" description="Controla los costos y los canales disponibles al finalizar la compra">
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="store-currency" className="label">Moneda (ISO 4217)</label>
                <div className="relative">
                  <CircleDollarSign className="pointer-events-none absolute top-1/2 left-3.5 size-4 -translate-y-1/2 text-ink-soft/60" />
                  <input id="store-currency" className="input pl-10 uppercase" value={form.currency} onChange={(e) => update({ currency: e.target.value.toUpperCase() })} maxLength={3} required />
                </div>
                <FieldError message={fieldErrors.currency} />
              </div>
              <div>
                <label htmlFor="store-symbol" className="label">Símbolo</label>
                <input id="store-symbol" className="input" value={form.currency_symbol} onChange={(e) => update({ currency_symbol: e.target.value })} maxLength={4} required />
                <FieldError message={fieldErrors.currency_symbol} />
              </div>
              <div>
                <label htmlFor="store-decimals" className="label">Decimales</label>
                <select
                  id="store-decimals"
                  className="input"
                  value={form.currency_decimals}
                  onChange={(e) => update({ currency_decimals: Number(e.target.value) })}
                >
                  <option value={0}>0 · pesos sin centavos (COP)</option>
                  <option value={2}>2 · centavos (USD, EUR)</option>
                </select>
                <FieldError message={fieldErrors.currency_decimals} />
              </div>
              <div>
                <label htmlFor="store-locale" className="label">Configuración regional</label>
                <input id="store-locale" className="input" value={form.locale} onChange={(e) => update({ locale: e.target.value })} maxLength={16} placeholder="es-CO" />
                <FieldError message={fieldErrors.locale} />
              </div>
              <div>
                <label htmlFor="store-fee" className="label">Costo de envío a domicilio</label>
                <div className="relative">
                  <Truck className="pointer-events-none absolute top-1/2 left-3.5 size-4 -translate-y-1/2 text-ink-soft/60" />
                  <input id="store-fee" className="input pl-10" inputMode="decimal" value={form.delivery_fee} onChange={(e) => update({ delivery_fee: e.target.value })} required />
                </div>
                <p className="mt-1 text-xs text-ink-soft">
                  Se muestra como {formatMoney(feePreview, previewSettings)} en la tienda.
                </p>
                <FieldError message={fieldErrors.delivery_fee_cents ?? fieldErrors.delivery_fee} />
              </div>
              <div>
                <label htmlFor="store-fee-readonly" className="label">Vista previa de moneda</label>
                <div className="input flex items-center bg-brand-50/60 font-bold text-brand-800">
                  {formatMoney(4500000, previewSettings)}
                </div>
              </div>
            </div>

            <div className="mt-5 grid gap-3 sm:grid-cols-2">
              <div className="rounded-2xl border border-brand-100 bg-brand-50/40 p-4">
                <Toggle
                  checked={form.delivery_enabled}
                  onChange={(value) => update({ delivery_enabled: value })}
                  label="Entrega a domicilio"
                  description="Los clientes pueden pedir envío a una dirección."
                />
              </div>
              <div className="rounded-2xl border border-brand-100 bg-brand-50/40 p-4">
                <Toggle
                  checked={form.pickup_enabled}
                  onChange={(value) => update({ pickup_enabled: value })}
                  label="Recogida en tienda"
                  description="Los clientes pueden recoger su pedido sin costo de envío."
                />
              </div>
            </div>
            <FieldError message={fieldErrors.channels} />
          </AdminSection>

          {formError ? (
            <p role="alert" className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-medium text-rose-700">
              {formError}
            </p>
          ) : null}

          <div className="flex justify-end">
            <button type="submit" className="btn-primary" disabled={saving}>
              <Save className="size-4" /> {saving ? "Guardando…" : "Guardar configuración"}
            </button>
          </div>
        </div>

        <div className="space-y-6 xl:sticky xl:top-24">
          <AdminSection title="Vista previa" description="Así verán los clientes los datos principales">
            <div className="overflow-hidden rounded-2xl border border-brand-100">
              <div className="bg-gradient-to-r from-brand-800 to-brand-600 px-5 py-5 text-white">
                <p className="text-xs font-bold tracking-wider text-brand-100 uppercase">Tu tienda</p>
                <p className="mt-1 text-2xl font-black">{form.store_name || "Nombre de la tienda"}</p>
                <p className="text-sm text-brand-50/85">{form.tagline || "Eslogan de la tienda"}</p>
              </div>
              <dl className="divide-y divide-brand-50 text-sm">
                <div className="flex items-start gap-3 px-5 py-3">
                  <MapPin className="mt-0.5 size-4 shrink-0 text-brand-600" />
                  <div>
                    <dt className="text-[11px] font-bold text-ink-soft uppercase">Dirección</dt>
                    <dd className="font-medium text-ink">{form.address || "—"}</dd>
                  </div>
                </div>
                <div className="flex items-start gap-3 px-5 py-3">
                  <Building2 className="mt-0.5 size-4 shrink-0 text-brand-600" />
                  <div>
                    <dt className="text-[11px] font-bold text-ink-soft uppercase">Contacto</dt>
                    <dd className="font-medium text-ink">{form.phone || "—"}</dd>
                    <dd className="text-xs text-ink-soft">{form.email}</dd>
                  </div>
                </div>
                <div className="flex items-start gap-3 px-5 py-3">
                  <Truck className="mt-0.5 size-4 shrink-0 text-brand-600" />
                  <div>
                    <dt className="text-[11px] font-bold text-ink-soft uppercase">Entrega</dt>
                    <dd className="font-medium text-ink">
                      {form.delivery_enabled
                        ? `Domicilio · ${formatMoney(feePreview, previewSettings)}`
                        : "Domicilio no disponible"}
                    </dd>
                    <dd className="text-xs text-ink-soft">
                      {form.pickup_enabled ? "Recogida en tienda disponible" : "Recogida no disponible"}
                    </dd>
                  </div>
                </div>
              </dl>
            </div>
          </AdminSection>

          <AdminSection title="Notas importantes">
            <ul className="space-y-2.5 text-xs leading-relaxed text-ink-soft">
              <li>• Los importes se almacenan en unidades menores (sin decimales para COP).</li>
              <li>• Cambiar la moneda no convierte precios existentes: ajusta los precios de tus productos si es necesario.</li>
              <li>• Si deshabilitas ambos canales de entrega el sistema no permitirá guardar.</li>
              <li>• Los pedidos ya creados conservan el costo de envío con el que fueron registrados.</li>
            </ul>
          </AdminSection>
        </div>
      </form>
    </div>
  );
}
