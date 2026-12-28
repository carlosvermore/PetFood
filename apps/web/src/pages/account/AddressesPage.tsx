import { useCallback, useEffect, useState } from "react";
import type { FormEvent } from "react";
import { Home, MapPin, Pencil, Plus, Star, Trash2 } from "lucide-react";
import { EmptyState, ErrorState, FieldError, Modal, PageLoader } from "../../components/ui";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { api, ApiError, errorMessage } from "../../lib/api";
import type { Address, AddressInput } from "../../types";

const EMPTY_FORM: AddressInput = {
  label: "Casa",
  recipient_name: "",
  phone: "",
  line1: "",
  city: "Bogotá",
  notes: "",
  is_default: false,
};

export function AddressesPage() {
  const { user } = useAuth();
  const toast = useToast();
  const [addresses, setAddresses] = useState<Address[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<Address | null>(null);
  const [form, setForm] = useState<AddressInput>(EMPTY_FORM);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setAddresses(await api<Address[]>("/addresses"));
    } catch (err) {
      setError(errorMessage(err, "No se pudieron cargar tus direcciones."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const openCreate = () => {
    setEditing(null);
    setForm({ ...EMPTY_FORM, recipient_name: user?.name ?? "", phone: user?.phone ?? "" });
    setFieldErrors({});
    setModalOpen(true);
  };

  const openEdit = (address: Address) => {
    setEditing(address);
    setForm({
      label: address.label,
      recipient_name: address.recipient_name,
      phone: address.phone,
      line1: address.line1,
      city: address.city,
      notes: address.notes ?? "",
      is_default: address.is_default,
    });
    setFieldErrors({});
    setModalOpen(true);
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setSaving(true);
    setFieldErrors({});
    const payload: AddressInput = {
      ...form,
      notes: form.notes?.trim() || null,
    };
    try {
      if (editing) {
        await api<Address>(`/addresses/${editing.id}`, { method: "PATCH", body: payload });
        toast.success("Dirección actualizada.");
      } else {
        await api<Address>("/addresses", { method: "POST", body: payload });
        toast.success("Dirección agregada.");
      }
      setModalOpen(false);
      await load();
    } catch (err) {
      if (err instanceof ApiError) setFieldErrors(err.fieldErrors);
      toast.error(errorMessage(err, "No se pudo guardar la dirección."));
    } finally {
      setSaving(false);
    }
  };

  const makeDefault = async (address: Address) => {
    try {
      await api<Address>(`/addresses/${address.id}`, { method: "PATCH", body: { is_default: true } });
      toast.success(`${address.label} es ahora tu dirección principal.`);
      await load();
    } catch (err) {
      toast.error(errorMessage(err));
    }
  };

  const remove = async (address: Address) => {
    if (!window.confirm(`¿Eliminar la dirección "${address.label}"?`)) return;
    try {
      await api(`/addresses/${address.id}`, { method: "DELETE" });
      toast.success("Dirección eliminada.");
      await load();
    } catch (err) {
      toast.error(errorMessage(err));
    }
  };

  return (
    <div>
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <span className="eyebrow">Entrega</span>
          <h1 className="mt-3 text-2xl font-black tracking-tight text-ink sm:text-3xl">Mis direcciones</h1>
          <p className="mt-1 text-sm text-ink-soft">
            Guarda tus direcciones para agilizar tus próximos pedidos a domicilio.
          </p>
        </div>
        <button type="button" className="btn-primary" onClick={openCreate}>
          <Plus className="size-4" /> Agregar dirección
        </button>
      </div>

      <div className="mt-6">
        {error ? (
          <ErrorState message={error} onRetry={() => void load()} />
        ) : loading ? (
          <PageLoader label="Cargando direcciones…" />
        ) : addresses.length === 0 ? (
          <EmptyState
            title="Aún no tienes direcciones guardadas"
            description="Agrega la dirección donde quieres recibir tus pedidos. La primera será tu dirección principal."
            icon={<MapPin className="size-7" />}
            action={
              <button type="button" className="btn-primary" onClick={openCreate}>
                <Plus className="size-4" /> Agregar mi primera dirección
              </button>
            }
          />
        ) : (
          <div className="grid gap-4 sm:grid-cols-2">
            {addresses.map((address) => (
              <article
                key={address.id}
                className={`card relative p-5 ${address.is_default ? "border-brand-400 ring-2 ring-brand-100" : ""}`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="pill bg-brand-50 text-brand-800">
                    <Home className="size-3.5" /> {address.label}
                  </span>
                  {address.is_default ? (
                    <span className="pill bg-brand-700 text-white">
                      <Star className="size-3.5 fill-white" /> Principal
                    </span>
                  ) : null}
                </div>
                <p className="mt-3 font-bold text-ink">{address.recipient_name}</p>
                <p className="mt-1 text-sm text-ink-soft">{address.line1}</p>
                <p className="text-sm text-ink-soft">{address.city}</p>
                <p className="mt-1 text-sm text-ink-soft">Tel. {address.phone}</p>
                {address.notes ? (
                  <p className="mt-2 rounded-xl bg-brand-50/70 px-3 py-2 text-xs text-ink-soft">
                    {address.notes}
                  </p>
                ) : null}
                <div className="mt-4 flex flex-wrap gap-2 border-t border-brand-50 pt-3">
                  <button type="button" className="btn-secondary btn-sm" onClick={() => openEdit(address)}>
                    <Pencil className="size-3.5" /> Editar
                  </button>
                  {!address.is_default ? (
                    <button type="button" className="btn-ghost btn-sm" onClick={() => void makeDefault(address)}>
                      <Star className="size-3.5" /> Predeterminar
                    </button>
                  ) : null}
                  <button
                    type="button"
                    className="btn-ghost btn-sm ml-auto text-rose-600 hover:bg-rose-50"
                    onClick={() => void remove(address)}
                  >
                    <Trash2 className="size-3.5" /> Eliminar
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}
      </div>

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editing ? "Editar dirección" : "Nueva dirección"}
      >
        <form onSubmit={submit} className="grid gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="address-label" className="label">Nombre corto</label>
            <input id="address-label" className="input" value={form.label} onChange={(e) => setForm({ ...form, label: e.target.value })} required />
            <FieldError message={fieldErrors.label} />
          </div>
          <div>
            <label htmlFor="address-recipient" className="label">Quién recibe</label>
            <input id="address-recipient" className="input" value={form.recipient_name} onChange={(e) => setForm({ ...form, recipient_name: e.target.value })} required />
            <FieldError message={fieldErrors.recipient_name} />
          </div>
          <div>
            <label htmlFor="address-phone" className="label">Teléfono</label>
            <input id="address-phone" className="input" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} required />
            <FieldError message={fieldErrors.phone} />
          </div>
          <div>
            <label htmlFor="address-city" className="label">Ciudad</label>
            <input id="address-city" className="input" value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} required />
            <FieldError message={fieldErrors.city} />
          </div>
          <div className="sm:col-span-2">
            <label htmlFor="address-line1" className="label">Dirección</label>
            <input id="address-line1" className="input" value={form.line1} onChange={(e) => setForm({ ...form, line1: e.target.value })} placeholder="Carrera 45 # 12-34, apto 302" required />
            <FieldError message={fieldErrors.line1} />
          </div>
          <div className="sm:col-span-2">
            <label htmlFor="address-notes" className="label">Indicaciones (opcional)</label>
            <input id="address-notes" className="input" value={form.notes ?? ""} onChange={(e) => setForm({ ...form, notes: e.target.value })} placeholder="Torre, apartamento, referencias…" />
            <FieldError message={fieldErrors.notes} />
          </div>
          <label className="flex items-center gap-2 text-sm font-medium text-ink sm:col-span-2">
            <input
              type="checkbox"
              className="size-4 accent-brand-700"
              checked={Boolean(form.is_default)}
              onChange={(e) => setForm({ ...form, is_default: e.target.checked })}
            />
            Usar como dirección principal
          </label>
          <div className="flex flex-wrap justify-end gap-2 border-t border-brand-50 pt-4 sm:col-span-2">
            <button type="button" className="btn-ghost" onClick={() => setModalOpen(false)}>
              Cancelar
            </button>
            <button type="submit" className="btn-primary" disabled={saving}>
              {saving ? "Guardando…" : editing ? "Guardar cambios" : "Agregar dirección"}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
