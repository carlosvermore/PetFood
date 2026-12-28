import { useCallback, useEffect, useRef, useState } from "react";
import type { ChangeEvent, FormEvent } from "react";
import {
  ChevronLeft,
  ChevronRight,
  ImagePlus,
  Package,
  Pencil,
  Plus,
  Search,
  Star,
  Trash2,
  Upload,
} from "lucide-react";
import { AdminPageHeader, AdminSection, InlineLoader, TableWrap } from "../../components/admin";
import { EmptyState, ErrorState, FieldError, Modal, Toggle } from "../../components/ui";
import { useStore } from "../../context/StoreContext";
import { useToast } from "../../context/ToastContext";
import { api, ApiError, errorMessage } from "../../lib/api";
import { formatMoney, fromMinorUnits, toMinorUnits } from "../../lib/format";
import type { Category, Product, ProductInput, ProductPage } from "../../types";

const PAGE_SIZE = 12;

interface ProductFormState {
  name: string;
  category_id: string;
  description: string;
  price: string;
  compare_at: string;
  stock: string;
  low_stock_threshold: string;
  image_url: string;
  is_active: boolean;
  is_featured: boolean;
}

const EMPTY_FORM: ProductFormState = {
  name: "",
  category_id: "",
  description: "",
  price: "",
  compare_at: "",
  stock: "0",
  low_stock_threshold: "5",
  image_url: "",
  is_active: true,
  is_featured: false,
};

export function AdminProducts() {
  const { settings } = useStore();
  const toast = useToast();
  const decimals = settings.currency_decimals;

  const [pageData, setPageData] = useState<ProductPage | null>(null);
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [page, setPage] = useState(1);
  const [searchInput, setSearchInput] = useState("");
  const [q, setQ] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [lowStock, setLowStock] = useState(false);
  const [onSale, setOnSale] = useState(false);

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<Product | null>(null);
  const [form, setForm] = useState<ProductFormState>(EMPTY_FORM);
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    api<Category[]>("/admin/categories")
      .then(setCategories)
      .catch(() => setCategories([]));
  }, []);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams({ page: String(page), page_size: String(PAGE_SIZE) });
      if (q) params.set("q", q);
      if (categoryId) params.set("category_id", categoryId);
      if (lowStock) params.set("low_stock", "true");
      if (onSale) params.set("on_sale", "true");
      setPageData(await api<ProductPage>(`/admin/products?${params.toString()}`));
    } catch (err) {
      setError(errorMessage(err, "No se pudieron cargar los productos."));
    } finally {
      setLoading(false);
    }
  }, [page, q, categoryId, lowStock, onSale]);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const openCreate = () => {
    setEditing(null);
    setForm({ ...EMPTY_FORM, category_id: categories.find((c) => c.is_active)?.id.toString() ?? "" });
    setFile(null);
    setPreviewUrl(null);
    setFieldErrors({});
    setFormError(null);
    setModalOpen(true);
  };

  const openEdit = (product: Product) => {
    setEditing(product);
    setForm({
      name: product.name,
      category_id: String(product.category_id),
      description: product.description,
      price: fromMinorUnits(product.price_cents, decimals),
      compare_at: fromMinorUnits(product.compare_at_price_cents, decimals),
      stock: String(product.stock),
      low_stock_threshold: String(product.low_stock_threshold),
      image_url: product.image_url ?? "",
      is_active: product.is_active,
      is_featured: product.is_featured,
    });
    setFile(null);
    setPreviewUrl(null);
    setFieldErrors({});
    setFormError(null);
    setModalOpen(true);
  };

  const closeModal = () => {
    if (saving) return;
    setModalOpen(false);
  };

  const onPickFile = (event: ChangeEvent<HTMLInputElement>) => {
    const picked = event.target.files?.[0] ?? null;
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(picked);
    setPreviewUrl(picked ? URL.createObjectURL(picked) : null);
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setFieldErrors({});
    setFormError(null);

    const priceCents = toMinorUnits(form.price, decimals);
    const compareRaw = form.compare_at.trim();
    const compareCents = compareRaw ? toMinorUnits(compareRaw, decimals) : null;
    const stockNumber = Number(form.stock);
    const thresholdNumber = Number(form.low_stock_threshold);

    const localErrors: Record<string, string> = {};
    if (form.name.trim().length < 2) localErrors.name = "Escribe un nombre de al menos 2 caracteres.";
    if (!form.category_id) localErrors.category_id = "Selecciona una categoría.";
    if (priceCents === null || priceCents <= 0) localErrors.price = "Ingresa un precio válido mayor que cero.";
    if (compareRaw && (compareCents === null || compareCents <= 0)) {
      localErrors.compare_at = "Ingresa un precio anterior válido o déjalo vacío.";
    } else if (compareCents !== null && priceCents !== null && compareCents <= priceCents) {
      localErrors.compare_at = "El precio anterior debe ser mayor que el precio actual.";
    }
    if (!editing && (!Number.isInteger(stockNumber) || stockNumber < 0)) {
      localErrors.stock = "El stock inicial debe ser un entero mayor o igual a cero.";
    }
    if (!Number.isInteger(thresholdNumber) || thresholdNumber < 0) {
      localErrors.low_stock_threshold = "Usa un número entero mayor o igual a cero.";
    }
    if (Object.keys(localErrors).length > 0) {
      setFieldErrors(localErrors);
      return;
    }

    const payload: ProductInput = {
      name: form.name.trim(),
      category_id: Number(form.category_id),
      description: form.description.trim(),
      price_cents: priceCents as number,
      compare_at_price_cents: compareCents,
      low_stock_threshold: thresholdNumber,
      image_url: form.image_url.trim() || null,
      is_active: form.is_active,
      is_featured: form.is_featured,
    };

    setSaving(true);
    try {
      const saved = editing
        ? await api<Product>(`/admin/products/${editing.id}`, { method: "PATCH", body: payload })
        : await api<Product>("/admin/products", {
            method: "POST",
            body: { ...payload, stock: stockNumber },
          });
      if (file) {
        const formData = new FormData();
        formData.append("file", file);
        await api<Product>(`/admin/products/${saved.id}/image`, {
          method: "POST",
          formData,
        });
      }
      toast.success(editing ? "Producto actualizado correctamente." : "Producto creado correctamente.");
      setModalOpen(false);
      void load();
    } catch (err) {
      if (err instanceof ApiError) {
        setFieldErrors(err.fieldErrors);
        setFormError(err.message);
      } else {
        setFormError(errorMessage(err, "No se pudo guardar el producto."));
      }
    } finally {
      setSaving(false);
    }
  };

  const removeProduct = async (product: Product) => {
    if (
      !window.confirm(
        `¿Eliminar "${product.name}"? Si el producto tiene pedidos asociados, se desactivará en lugar de borrarse.`,
      )
    ) {
      return;
    }
    try {
      await api(`/admin/products/${product.id}`, { method: "DELETE" });
      toast.success("Producto eliminado o desactivado correctamente.");
      void load();
    } catch (err) {
      toast.error(errorMessage(err, "No se pudo eliminar el producto."));
    }
  };

  const imageSource = previewUrl ?? (form.image_url || null);
  const hasFilters = Boolean(q || categoryId || lowStock || onSale);

  return (
    <div className="space-y-5">
      <AdminPageHeader
        title="Productos"
        description="Crea y edita productos, gestiona precios, imágenes, descuentos y visibilidad en la tienda."
        actions={
          <button type="button" className="btn-primary btn-sm" onClick={openCreate}>
            <Plus className="size-4" /> Nuevo producto
          </button>
        }
      />

      <div className="card flex flex-col gap-3 p-4 lg:flex-row lg:items-center">
        <form
          className="relative flex-1"
          onSubmit={(event) => {
            event.preventDefault();
            setPage(1);
            setQ(searchInput.trim());
          }}
        >
          <Search className="pointer-events-none absolute top-1/2 left-3.5 size-4 -translate-y-1/2 text-ink-soft/60" />
          <input
            type="search"
            value={searchInput}
            onChange={(event) => setSearchInput(event.target.value)}
            placeholder="Buscar por nombre o descripción…"
            aria-label="Buscar productos"
            className="input rounded-full py-2 pr-20 pl-9 text-sm"
          />
          <button type="submit" className="btn-primary btn-sm absolute top-1/2 right-1 -translate-y-1/2">
            Buscar
          </button>
        </form>
        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Filtrar por categoría"
            value={categoryId}
            onChange={(event) => {
              setPage(1);
              setCategoryId(event.target.value);
            }}
            className="input w-auto rounded-full py-2 text-sm font-medium"
          >
            <option value="">Todas las categorías</option>
            {categories.map((category) => (
              <option key={category.id} value={category.id}>
                {category.name}
              </option>
            ))}
          </select>
          <label className="inline-flex cursor-pointer items-center gap-2 rounded-full border border-brand-100 bg-brand-50/50 px-3.5 py-2 text-sm font-semibold text-ink">
            <input
              type="checkbox"
              checked={lowStock}
              onChange={(event) => {
                setPage(1);
                setLowStock(event.target.checked);
              }}
              className="size-4 accent-brand-700"
            />
            Stock bajo
          </label>
          <label className="inline-flex cursor-pointer items-center gap-2 rounded-full border border-brand-100 bg-brand-50/50 px-3.5 py-2 text-sm font-semibold text-ink">
            <input
              type="checkbox"
              checked={onSale}
              onChange={(event) => {
                setPage(1);
                setOnSale(event.target.checked);
              }}
              className="size-4 accent-brand-700"
            />
            En oferta
          </label>
          {hasFilters ? (
            <button
              type="button"
              className="btn-ghost btn-sm"
              onClick={() => {
                setSearchInput("");
                setQ("");
                setCategoryId("");
                setLowStock(false);
                setOnSale(false);
                setPage(1);
              }}
            >
              Limpiar
            </button>
          ) : null}
        </div>
      </div>

      <AdminSection
        bodyClassName="p-0"
        title={pageData ? `${pageData.total} ${pageData.total === 1 ? "producto" : "productos"}` : "Productos"}
      >
        {error ? (
          <div className="p-5">
            <ErrorState message={error} onRetry={() => void load()} />
          </div>
        ) : loading && !pageData ? (
          <InlineLoader label="Cargando productos…" />
        ) : !pageData || pageData.items.length === 0 ? (
          <EmptyState
            icon={<Package className="size-7" />}
            title="No hay productos para mostrar"
            description={
              hasFilters
                ? "Ajusta los filtros o crea un producto nuevo con estas características."
                : "Crea tu primer producto para empezar a vender."
            }
            action={
              <button type="button" className="btn-primary btn-sm" onClick={openCreate}>
                <Plus className="size-4" /> Nuevo producto
              </button>
            }
          />
        ) : (
          <>
            <TableWrap>
              <thead className="bg-brand-50/60">
                <tr>
                  <th className="table-th">Producto</th>
                  <th className="table-th">Categoría</th>
                  <th className="table-th">Precio</th>
                  <th className="table-th">Stock</th>
                  <th className="table-th">Estado</th>
                  <th className="table-th">Vendidos</th>
                  <th className="table-th text-right">Acciones</th>
                </tr>
              </thead>
              <tbody className={`divide-y divide-brand-50 ${loading ? "opacity-60" : ""}`}>
                {pageData.items.map((product) => (
                  <tr key={product.id} className="hover:bg-brand-50/40">
                    <td className="table-td">
                      <div className="flex items-center gap-3">
                        <div className="size-12 shrink-0 overflow-hidden rounded-xl bg-brand-50">
                          {product.image_url ? (
                            <img src={product.image_url} alt="" className="h-full w-full object-cover" />
                          ) : (
                            <span className="flex h-full w-full items-center justify-center text-xl">🐾</span>
                          )}
                        </div>
                        <div className="min-w-0">
                          <p className="flex items-center gap-1.5 font-bold text-ink">
                            <span className="max-w-56 truncate">{product.name}</span>
                            {product.is_featured ? (
                              <Star className="size-3.5 shrink-0 fill-sun-500 text-sun-500" />
                            ) : null}
                          </p>
                          <p className="truncate text-[11px] text-ink-soft">/{product.slug}</p>
                        </div>
                      </div>
                    </td>
                    <td className="table-td text-sm text-ink-soft">
                      {product.category.icon ? `${product.category.icon} ` : ""}
                      {product.category.name}
                    </td>
                    <td className="table-td">
                      <p className="font-extrabold text-brand-800">{formatMoney(product.price_cents, settings)}</p>
                      {product.is_on_sale && product.compare_at_price_cents ? (
                        <p className="text-[11px] text-ink-soft">
                          <span className="line-through">
                            {formatMoney(product.compare_at_price_cents, settings)}
                          </span>{" "}
                          · -{product.discount_percent}%
                        </p>
                      ) : null}
                    </td>
                    <td className="table-td">
                      <span
                        className={`pill ${
                          product.stock <= 0
                            ? "bg-rose-100 text-rose-700"
                            : product.is_low_stock
                              ? "bg-sun-100 text-sun-600"
                              : "bg-emerald-100 text-emerald-800"
                        }`}
                      >
                        {product.stock} uds.
                      </span>
                    </td>
                    <td className="table-td">
                      <span
                        className={`pill ${
                          product.is_active ? "bg-brand-100 text-brand-800" : "bg-slate-200 text-slate-600"
                        }`}
                      >
                        {product.is_active ? "Activo" : "Inactivo"}
                      </span>
                    </td>
                    <td className="table-td text-sm font-semibold text-ink-soft">{product.units_sold}</td>
                    <td className="table-td">
                      <div className="flex justify-end gap-1.5">
                        <button
                          type="button"
                          className="btn-secondary btn-sm"
                          onClick={() => openEdit(product)}
                        >
                          <Pencil className="size-3.5" /> Editar
                        </button>
                        <button
                          type="button"
                          className="btn-ghost btn-sm text-rose-600 hover:bg-rose-50"
                          onClick={() => void removeProduct(product)}
                          aria-label={`Eliminar ${product.name}`}
                        >
                          <Trash2 className="size-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </TableWrap>

            {pageData.pages > 1 ? (
              <div className="flex items-center justify-between gap-3 border-t border-brand-50 px-4 py-3">
                <span className="text-xs font-medium text-ink-soft">
                  Página {pageData.page} de {pageData.pages}
                </span>
                <div className="flex gap-2">
                  <button
                    type="button"
                    className="btn-secondary btn-sm"
                    disabled={page <= 1}
                    onClick={() => setPage((current) => Math.max(1, current - 1))}
                  >
                    <ChevronLeft className="size-4" /> Anterior
                  </button>
                  <button
                    type="button"
                    className="btn-secondary btn-sm"
                    disabled={page >= pageData.pages}
                    onClick={() => setPage((current) => current + 1)}
                  >
                    Siguiente <ChevronRight className="size-4" />
                  </button>
                </div>
              </div>
            ) : null}
          </>
        )}
      </AdminSection>

      <Modal
        open={modalOpen}
        onClose={closeModal}
        title={editing ? `Editar producto` : "Nuevo producto"}
        size="lg"
      >
        <form onSubmit={submit} className="grid gap-5" noValidate>
          <div className="grid gap-5 sm:grid-cols-[180px_1fr]">
            <div>
              <div className="flex aspect-square items-center justify-center overflow-hidden rounded-2xl border border-dashed border-brand-200 bg-brand-50/60">
                {imageSource ? (
                  <img src={imageSource} alt="Vista previa" className="h-full w-full object-cover" />
                ) : (
                  <div className="flex flex-col items-center gap-1 text-center text-xs text-ink-soft">
                    <ImagePlus className="size-8 text-brand-400" />
                    Sin imagen
                    <span className="px-3">JPG, PNG o WebP · máx. 2 MB</span>
                  </div>
                )}
              </div>
              <input
                ref={fileInputRef}
                type="file"
                accept="image/jpeg,image/png,image/webp"
                className="hidden"
                onChange={onPickFile}
              />
              <button
                type="button"
                className="btn-secondary btn-sm mt-2 w-full"
                onClick={() => fileInputRef.current?.click()}
              >
                <Upload className="size-3.5" /> {imageSource ? "Cambiar imagen" : "Subir imagen"}
              </button>
              {file ? (
                <p className="mt-1 truncate text-center text-[11px] text-ink-soft">
                  {file.name}
                </p>
              ) : null}
              {form.image_url && !file ? (
                <button
                  type="button"
                  className="btn-ghost btn-sm mt-1 w-full text-rose-600 hover:bg-rose-50"
                  onClick={() => setForm({ ...form, image_url: "" })}
                >
                  Quitar imagen
                </button>
              ) : null}
            </div>

            <div className="space-y-4">
              <div>
                <label htmlFor="product-name" className="label">Nombre del producto</label>
                <input
                  id="product-name"
                  className="input"
                  value={form.name}
                  onChange={(event) => setForm({ ...form, name: event.target.value })}
                  placeholder="Ej.: Concentrado Premium Perro Adulto 3 kg"
                  required
                  maxLength={160}
                />
                <FieldError message={fieldErrors.name} />
              </div>
              <div>
                <label htmlFor="product-category" className="label">Categoría</label>
                <select
                  id="product-category"
                  className="input"
                  value={form.category_id}
                  onChange={(event) => setForm({ ...form, category_id: event.target.value })}
                  required
                >
                  <option value="">Selecciona una categoría</option>
                  {categories.map((category) => (
                    <option key={category.id} value={category.id}>
                      {category.icon ? `${category.icon} ` : ""}
                      {category.name}
                      {category.is_active ? "" : " (inactiva)"}
                    </option>
                  ))}
                </select>
                <FieldError message={fieldErrors.category_id} />
              </div>
              <div>
                <label htmlFor="product-description" className="label">Descripción</label>
                <textarea
                  id="product-description"
                  className="input min-h-24 resize-y"
                  value={form.description}
                  onChange={(event) => setForm({ ...form, description: event.target.value })}
                  placeholder="Beneficios, ingredientes, presentación…"
                  maxLength={3000}
                />
                <FieldError message={fieldErrors.description} />
              </div>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div>
              <label htmlFor="product-price" className="label">Precio ({settings.currency})</label>
              <input
                id="product-price"
                className="input"
                inputMode="decimal"
                value={form.price}
                onChange={(event) => setForm({ ...form, price: event.target.value })}
                placeholder={decimals === 0 ? "45000" : "12.50"}
                required
              />
              <FieldError message={fieldErrors.price_cents ?? fieldErrors.price} />
            </div>
            <div>
              <label htmlFor="product-compare" className="label">Precio anterior (opcional)</label>
              <input
                id="product-compare"
                className="input"
                inputMode="decimal"
                value={form.compare_at}
                onChange={(event) => setForm({ ...form, compare_at: event.target.value })}
                placeholder="Para mostrar descuento"
              />
              <FieldError message={fieldErrors.compare_at_price_cents ?? fieldErrors.compare_at} />
            </div>
            <div>
              <label htmlFor="product-stock" className="label">Stock {editing ? "(solo lectura)" : "inicial"}</label>
              <input
                id="product-stock"
                className="input"
                type="number"
                min={0}
                value={form.stock}
                disabled={Boolean(editing)}
                onChange={(event) => setForm({ ...form, stock: event.target.value })}
              />
              <FieldError message={fieldErrors.stock} />
            </div>
            <div>
              <label htmlFor="product-threshold" className="label">Umbral de stock bajo</label>
              <input
                id="product-threshold"
                className="input"
                type="number"
                min={0}
                value={form.low_stock_threshold}
                onChange={(event) => setForm({ ...form, low_stock_threshold: event.target.value })}
              />
              <FieldError message={fieldErrors.low_stock_threshold} />
            </div>
          </div>

          {editing ? (
            <p className="rounded-2xl bg-brand-50 px-4 py-3 text-xs text-ink-soft">
              El stock se modifica desde <strong className="text-brand-800">Inventario</strong> para mantener
              la trazabilidad de cada movimiento.
            </p>
          ) : null}

          <div className="flex flex-wrap gap-x-8 gap-y-3 rounded-2xl border border-brand-100 bg-brand-50/40 p-4">
            <Toggle
              checked={form.is_active}
              onChange={(value) => setForm({ ...form, is_active: value })}
              label="Producto activo"
              description="Visible para los clientes en la tienda."
            />
            <Toggle
              checked={form.is_featured}
              onChange={(value) => setForm({ ...form, is_featured: value })}
              label="Destacado"
              description="Aparece en la sección de destacados del inicio."
            />
          </div>

          {formError ? (
            <p role="alert" className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-medium text-rose-700">
              {formError}
            </p>
          ) : null}

          <div className="flex flex-wrap justify-end gap-2 border-t border-brand-50 pt-4">
            <button type="button" className="btn-ghost" onClick={closeModal} disabled={saving}>
              Cancelar
            </button>
            <button type="submit" className="btn-primary" disabled={saving}>
              {saving ? "Guardando…" : editing ? "Guardar cambios" : "Crear producto"}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
