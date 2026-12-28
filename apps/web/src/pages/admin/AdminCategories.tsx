import { useCallback, useEffect, useState } from "react";
import type { FormEvent } from "react";
import { Pencil, Plus, Tags, Trash2 } from "lucide-react";
import { AdminPageHeader, AdminSection, InlineLoader, TableWrap } from "../../components/admin";
import { EmptyState, ErrorState, FieldError, Modal, Toggle } from "../../components/ui";
import { useToast } from "../../context/ToastContext";
import { api, ApiError, errorMessage } from "../../lib/api";
import type { Category } from "../../types";

interface CategoryFormState {
  name: string;
  slug: string;
  description: string;
  icon: string;
  sort_order: string;
  is_active: boolean;
}

const EMPTY_FORM: CategoryFormState = {
  name: "",
  slug: "",
  description: "",
  icon: "",
  sort_order: "0",
  is_active: true,
};

const ICON_SUGGESTIONS = ["🐶", "🐱", "🐠", "🐦", "🐹", "🐰", "🦴", "🥫", "🎾", "🧼"];

export function AdminCategories() {
  const toast = useToast();
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<Category | null>(null);
  const [form, setForm] = useState<CategoryFormState>(EMPTY_FORM);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setCategories(await api<Category[]>("/admin/categories"));
    } catch (err) {
      setError(errorMessage(err, "No se pudieron cargar las categorías."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const openCreate = () => {
    setEditing(null);
    setForm({ ...EMPTY_FORM, sort_order: String(categories.length) });
    setFieldErrors({});
    setFormError(null);
    setModalOpen(true);
  };

  const openEdit = (category: Category) => {
    setEditing(category);
    setForm({
      name: category.name,
      slug: category.slug,
      description: category.description ?? "",
      icon: category.icon ?? "",
      sort_order: String(category.sort_order),
      is_active: category.is_active,
    });
    setFieldErrors({});
    setFormError(null);
    setModalOpen(true);
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setFieldErrors({});
    setFormError(null);
    const sortOrder = Number(form.sort_order);
    if (form.name.trim().length < 2) {
      setFieldErrors({ name: "El nombre debe tener al menos 2 caracteres." });
      return;
    }
    if (!Number.isInteger(sortOrder) || sortOrder < 0) {
      setFieldErrors({ sort_order: "Usa un número entero mayor o igual a cero." });
      return;
    }
    const payload = {
      name: form.name.trim(),
      slug: form.slug.trim() || null,
      description: form.description.trim() || null,
      icon: form.icon.trim() || null,
      sort_order: sortOrder,
      is_active: form.is_active,
    };
    setSaving(true);
    try {
      if (editing) {
        await api<Category>(`/admin/categories/${editing.id}`, { method: "PATCH", body: payload });
        toast.success("Categoría actualizada.");
      } else {
        await api<Category>("/admin/categories", { method: "POST", body: payload });
        toast.success("Categoría creada.");
      }
      setModalOpen(false);
      await load();
    } catch (err) {
      if (err instanceof ApiError) {
        setFieldErrors(err.fieldErrors);
        setFormError(err.message);
      } else {
        setFormError(errorMessage(err, "No se pudo guardar la categoría."));
      }
    } finally {
      setSaving(false);
    }
  };

  const toggleActive = async (category: Category) => {
    try {
      await api<Category>(`/admin/categories/${category.id}`, {
        method: "PATCH",
        body: { is_active: !category.is_active },
      });
      toast.success(category.is_active ? "Categoría ocultada de la tienda." : "Categoría activada.");
      await load();
    } catch (err) {
      toast.error(errorMessage(err, "No se pudo actualizar la categoría."));
    }
  };

  const remove = async (category: Category) => {
    if (!window.confirm(`¿Eliminar la categoría "${category.name}"? Esta acción no se puede deshacer.`)) {
      return;
    }
    try {
      await api(`/admin/categories/${category.id}`, { method: "DELETE" });
      toast.success("Categoría eliminada.");
      await load();
    } catch (err) {
      toast.error(errorMessage(err, "No se pudo eliminar la categoría."));
    }
  };

  return (
    <div className="space-y-5">
      <AdminPageHeader
        title="Categorías"
        description="Organiza el catálogo por tipo de mascota o necesidad. El orden define cómo aparecen en la tienda."
        actions={
          <button type="button" className="btn-primary btn-sm" onClick={openCreate}>
            <Plus className="size-4" /> Nueva categoría
          </button>
        }
      />

      <AdminSection bodyClassName="p-0">
        {error ? (
          <div className="p-5">
            <ErrorState message={error} onRetry={() => void load()} />
          </div>
        ) : loading && categories.length === 0 ? (
          <InlineLoader label="Cargando categorías…" />
        ) : categories.length === 0 ? (
          <EmptyState
            icon={<Tags className="size-7" />}
            title="Aún no hay categorías"
            description="Crea categorías como Perros, Gatos o Peces para organizar tus productos."
            action={
              <button type="button" className="btn-primary btn-sm" onClick={openCreate}>
                <Plus className="size-4" /> Nueva categoría
              </button>
            }
          />
        ) : (
          <TableWrap>
            <thead className="bg-brand-50/60">
              <tr>
                <th className="table-th">Categoría</th>
                <th className="table-th">Slug</th>
                <th className="table-th">Descripción</th>
                <th className="table-th">Orden</th>
                <th className="table-th">Productos</th>
                <th className="table-th">Estado</th>
                <th className="table-th text-right">Acciones</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-brand-50">
              {categories.map((category) => (
                <tr key={category.id} className="hover:bg-brand-50/40">
                  <td className="table-td">
                    <span className="flex items-center gap-2.5 font-bold text-ink">
                      <span className="flex size-9 items-center justify-center rounded-xl bg-brand-50 text-xl">
                        {category.icon ?? "🐾"}
                      </span>
                      {category.name}
                    </span>
                  </td>
                  <td className="table-td font-mono text-xs text-ink-soft">{category.slug}</td>
                  <td className="table-td max-w-64">
                    <span className="line-clamp-2 text-xs text-ink-soft">
                      {category.description || "—"}
                    </span>
                  </td>
                  <td className="table-td text-sm font-semibold">{category.sort_order}</td>
                  <td className="table-td text-sm font-semibold">{category.product_count}</td>
                  <td className="table-td">
                    <span
                      className={`pill ${
                        category.is_active ? "bg-brand-100 text-brand-800" : "bg-slate-200 text-slate-600"
                      }`}
                    >
                      {category.is_active ? "Activa" : "Inactiva"}
                    </span>
                  </td>
                  <td className="table-td">
                    <div className="flex justify-end gap-1.5">
                      <button
                        type="button"
                        className="btn-ghost btn-sm"
                        onClick={() => void toggleActive(category)}
                      >
                        {category.is_active ? "Ocultar" : "Activar"}
                      </button>
                      <button
                        type="button"
                        className="btn-secondary btn-sm"
                        onClick={() => openEdit(category)}
                      >
                        <Pencil className="size-3.5" /> Editar
                      </button>
                      <button
                        type="button"
                        className="btn-ghost btn-sm text-rose-600 hover:bg-rose-50"
                        onClick={() => void remove(category)}
                        aria-label={`Eliminar categoría ${category.name}`}
                      >
                        <Trash2 className="size-3.5" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </TableWrap>
        )}
      </AdminSection>

      <Modal
        open={modalOpen}
        onClose={() => !saving && setModalOpen(false)}
        title={editing ? "Editar categoría" : "Nueva categoría"}
      >
        <form onSubmit={submit} className="grid gap-4" noValidate>
          <div className="grid gap-4 sm:grid-cols-[1fr_120px]">
            <div>
              <label htmlFor="category-name" className="label">Nombre</label>
              <input
                id="category-name"
                className="input"
                value={form.name}
                onChange={(event) => setForm({ ...form, name: event.target.value })}
                placeholder="Ej.: Perros"
                required
                maxLength={80}
              />
              <FieldError message={fieldErrors.name} />
            </div>
            <div>
              <label htmlFor="category-icon" className="label">Ícono (emoji)</label>
              <input
                id="category-icon"
                className="input text-center text-lg"
                value={form.icon}
                onChange={(event) => setForm({ ...form, icon: event.target.value })}
                placeholder="🐶"
                maxLength={8}
              />
              <FieldError message={fieldErrors.icon} />
            </div>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {ICON_SUGGESTIONS.map((emoji) => (
              <button
                key={emoji}
                type="button"
                onClick={() => setForm({ ...form, icon: emoji })}
                className={`flex size-9 items-center justify-center rounded-xl border text-lg transition ${
                  form.icon === emoji
                    ? "border-brand-500 bg-brand-50"
                    : "border-brand-100 bg-white hover:bg-brand-50"
                }`}
                aria-label={`Usar ícono ${emoji}`}
              >
                {emoji}
              </button>
            ))}
          </div>
          <div>
            <label htmlFor="category-slug" className="label">Slug (opcional)</label>
            <input
              id="category-slug"
              className="input font-mono text-sm"
              value={form.slug}
              onChange={(event) => setForm({ ...form, slug: event.target.value.toLowerCase() })}
              placeholder="se genera automáticamente desde el nombre"
              maxLength={100}
            />
            <p className="mt-1 text-xs text-ink-soft">
              Solo minúsculas, números y guiones. Se usa en la URL de la tienda.
            </p>
            <FieldError message={fieldErrors.slug} />
          </div>
          <div>
            <label htmlFor="category-description" className="label">Descripción (opcional)</label>
            <textarea
              id="category-description"
              className="input min-h-20 resize-y"
              value={form.description}
              onChange={(event) => setForm({ ...form, description: event.target.value })}
              placeholder="Describe qué productos encontrarán en esta categoría…"
              maxLength={300}
            />
            <FieldError message={fieldErrors.description} />
          </div>
          <div className="grid gap-4 sm:grid-cols-[140px_1fr] sm:items-end">
            <div>
              <label htmlFor="category-order" className="label">Orden</label>
              <input
                id="category-order"
                className="input"
                type="number"
                min={0}
                value={form.sort_order}
                onChange={(event) => setForm({ ...form, sort_order: event.target.value })}
              />
              <FieldError message={fieldErrors.sort_order} />
            </div>
            <div className="rounded-2xl border border-brand-100 bg-brand-50/40 p-3.5">
              <Toggle
                checked={form.is_active}
                onChange={(value) => setForm({ ...form, is_active: value })}
                label="Categoría activa"
                description="Visible en la tienda y en el catálogo público."
              />
            </div>
          </div>

          {formError ? (
            <p role="alert" className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-medium text-rose-700">
              {formError}
            </p>
          ) : null}

          <div className="flex justify-end gap-2 border-t border-brand-50 pt-4">
            <button type="button" className="btn-ghost" onClick={() => setModalOpen(false)} disabled={saving}>
              Cancelar
            </button>
            <button type="submit" className="btn-primary" disabled={saving}>
              {saving ? "Guardando…" : editing ? "Guardar cambios" : "Crear categoría"}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
