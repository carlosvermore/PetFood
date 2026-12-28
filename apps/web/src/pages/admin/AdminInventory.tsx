import { useCallback, useEffect, useMemo, useState } from "react";
import type { FormEvent } from "react";
import { ArrowDownCircle, ArrowUpCircle, Boxes, Search, SlidersHorizontal } from "lucide-react";
import { AdminPageHeader, AdminSection, InlineLoader, TableWrap } from "../../components/admin";
import { EmptyState, ErrorState, FieldError, Modal } from "../../components/ui";
import { useToast } from "../../context/ToastContext";
import { api, ApiError, errorMessage } from "../../lib/api";
import { formatDate, INVENTORY_REASON_LABELS } from "../../lib/format";
import type { InventoryMovement, ProductPage } from "../../types";

export function AdminInventory() {
  const toast = useToast();
  const [products, setProducts] = useState<ProductPage | null>(null);
  const [movements, setMovements] = useState<InventoryMovement[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [movementProductId, setMovementProductId] = useState("");

  const [adjustingId, setAdjustingId] = useState<number | null>(null);
  const [movementType, setMovementType] = useState<"in" | "out">("in");
  const [quantity, setQuantity] = useState("1");
  const [note, setNote] = useState("");
  const [fieldError, setFieldError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams({ limit: "150" });
      if (movementProductId) params.set("product_id", movementProductId);
      const [productPage, movementList] = await Promise.all([
        api<ProductPage>("/admin/products?page_size=100&page=1"),
        api<InventoryMovement[]>(`/admin/inventory/movements?${params.toString()}`),
      ]);
      setProducts(productPage);
      setMovements(movementList);
    } catch (err) {
      setError(errorMessage(err, "No se pudo cargar el inventario."));
    } finally {
      setLoading(false);
    }
  }, [movementProductId]);

  useEffect(() => {
    void load();
  }, [load]);

  const filteredProducts = useMemo(() => {
    const items = products?.items ?? [];
    const term = search.trim().toLowerCase();
    if (!term) return items;
    return items.filter(
      (product) =>
        product.name.toLowerCase().includes(term) ||
        product.category.name.toLowerCase().includes(term),
    );
  }, [products, search]);

  const stats = useMemo(() => {
    const items = products?.items ?? [];
    return {
      total: items.length,
      low: items.filter((product) => product.is_active && product.is_low_stock).length,
      out: items.filter((product) => product.stock <= 0).length,
      units: items.reduce((sum, product) => sum + product.stock, 0),
    };
  }, [products]);

  const adjusting = products?.items.find((product) => product.id === adjustingId) ?? null;

  const openAdjust = (productId: number, type: "in" | "out" = "in") => {
    setAdjustingId(productId);
    setMovementType(type);
    setQuantity("1");
    setNote("");
    setFieldError(null);
  };

  const submitAdjust = async (event: FormEvent) => {
    event.preventDefault();
    if (!adjusting) return;
    const amount = Number(quantity);
    if (!Number.isInteger(amount) || amount <= 0) {
      setFieldError("Ingresa una cantidad entera mayor que cero.");
      return;
    }
    if (movementType === "out" && amount > adjusting.stock) {
      setFieldError(`No puedes retirar más de las ${adjusting.stock} unidades disponibles.`);
      return;
    }
    setSaving(true);
    setFieldError(null);
    try {
      const delta = movementType === "in" ? amount : -amount;
      await api<InventoryMovement>("/admin/inventory/adjust", {
        method: "POST",
        body: { product_id: adjusting.id, delta, note: note.trim() || null },
      });
      toast.success(`Stock de "${adjusting.name}" actualizado.`);
      setAdjustingId(null);
      await load();
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) {
        setFieldError("El ajuste dejaría el stock en negativo. Actualiza la página e intenta de nuevo.");
      } else {
        setFieldError(errorMessage(err, "No se pudo ajustar el inventario."));
      }
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-5">
      <AdminPageHeader
        title="Inventario"
        description="Consulta existencias por producto, registra entradas y salidas y revisa la trazabilidad de cada movimiento."
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {[
          { label: "Productos", value: stats.total, tone: "text-ink" },
          { label: "Unidades en stock", value: stats.units, tone: "text-brand-800" },
          { label: "Stock bajo", value: stats.low, tone: "text-sun-600" },
          { label: "Agotados", value: stats.out, tone: "text-rose-600" },
        ].map((item) => (
          <div key={item.label} className="card flex items-center gap-4 p-4">
            <span className="flex size-11 items-center justify-center rounded-2xl bg-brand-50 text-brand-700">
              <Boxes className="size-5" />
            </span>
            <div>
              <p className="text-[11px] font-bold tracking-wide text-ink-soft uppercase">{item.label}</p>
              <p className={`text-2xl font-black ${item.tone}`}>{item.value}</p>
            </div>
          </div>
        ))}
      </div>

      {error ? <ErrorState message={error} onRetry={() => void load()} /> : null}

      <div className="grid items-start gap-6 xl:grid-cols-[1.15fr_1fr]">
        <AdminSection
          title="Existencias"
          description="Ajusta el stock con entradas o salidas justificadas."
          bodyClassName="p-0"
          actions={
            <div className="relative">
              <Search className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-ink-soft/60" />
              <input
                type="search"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Filtrar productos…"
                aria-label="Filtrar productos en inventario"
                className="input w-48 rounded-full py-1.5 pr-3 pl-8 text-xs"
              />
            </div>
          }
        >
          {loading && !products ? (
            <InlineLoader />
          ) : filteredProducts.length === 0 ? (
            <EmptyState title="Sin productos" description="No hay productos que coincidan con el filtro." />
          ) : (
            <div className="max-h-[560px] overflow-y-auto">
              <TableWrap>
                <thead className="sticky top-0 bg-brand-50 text-brand-800">
                  <tr>
                    <th className="table-th">Producto</th>
                    <th className="table-th">Stock</th>
                    <th className="table-th">Umbral</th>
                    <th className="table-th text-right">Ajustar</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-brand-50">
                  {filteredProducts.map((product) => (
                    <tr key={product.id} className="hover:bg-brand-50/40">
                      <td className="table-td">
                        <p className="max-w-56 truncate font-semibold text-ink">{product.name}</p>
                        <p className="text-[11px] text-ink-soft">
                          {product.category.name}
                          {!product.is_active ? " · Inactivo" : ""}
                        </p>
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
                      <td className="table-td text-xs text-ink-soft">{product.low_stock_threshold}</td>
                      <td className="table-td">
                        <div className="flex justify-end gap-1.5">
                          <button
                            type="button"
                            className="btn-secondary btn-sm"
                            onClick={() => openAdjust(product.id, "in")}
                            title="Registrar entrada"
                          >
                            <ArrowUpCircle className="size-3.5 text-emerald-600" /> Entrada
                          </button>
                          <button
                            type="button"
                            className="btn-ghost btn-sm"
                            onClick={() => openAdjust(product.id, "out")}
                            disabled={product.stock <= 0}
                            title="Registrar salida"
                          >
                            <ArrowDownCircle className="size-3.5 text-rose-500" /> Salida
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </TableWrap>
            </div>
          )}
        </AdminSection>

        <AdminSection
          title="Movimientos recientes"
          description="Los pedidos también generan movimientos automáticos."
          bodyClassName="p-0"
          actions={
            <select
              aria-label="Filtrar movimientos por producto"
              value={movementProductId}
              onChange={(event) => setMovementProductId(event.target.value)}
              className="input w-48 rounded-full py-1.5 text-xs"
            >
              <option value="">Todos los productos</option>
              {(products?.items ?? []).map((product) => (
                <option key={product.id} value={product.id}>
                  {product.name}
                </option>
              ))}
            </select>
          }
        >
          {loading && movements.length === 0 ? (
            <InlineLoader />
          ) : movements.length === 0 ? (
            <EmptyState
              icon={<SlidersHorizontal className="size-7" />}
              title="Sin movimientos"
              description="Los ajustes manuales y los pedidos aparecerán aquí."
            />
          ) : (
            <div className="max-h-[560px] overflow-y-auto">
              <TableWrap>
                <thead className="sticky top-0 bg-brand-50 text-brand-800">
                  <tr>
                    <th className="table-th">Producto</th>
                    <th className="table-th">Cambio</th>
                    <th className="table-th">Motivo</th>
                    <th className="table-th">Fecha</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-brand-50">
                  {movements.map((movement) => (
                    <tr key={movement.id} className="hover:bg-brand-50/40">
                      <td className="table-td">
                        <p className="max-w-48 truncate font-semibold text-ink">{movement.product.name}</p>
                        {movement.note ? (
                          <p className="max-w-52 truncate text-[11px] text-ink-soft">{movement.note}</p>
                        ) : null}
                      </td>
                      <td className="table-td">
                        <span
                          className={`font-black ${
                            movement.delta > 0 ? "text-emerald-700" : "text-rose-600"
                          }`}
                        >
                          {movement.delta > 0 ? `+${movement.delta}` : movement.delta}
                        </span>
                        <p className="text-[11px] text-ink-soft">→ {movement.stock_after}</p>
                      </td>
                      <td className="table-td">
                        <span className="pill bg-brand-50 text-brand-800">
                          {INVENTORY_REASON_LABELS[movement.reason]}
                        </span>
                      </td>
                      <td className="table-td text-xs whitespace-nowrap text-ink-soft">
                        {formatDate(movement.created_at)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </TableWrap>
            </div>
          )}
        </AdminSection>
      </div>

      <Modal
        open={Boolean(adjusting)}
        onClose={() => !saving && setAdjustingId(null)}
        title="Ajustar inventario"
        size="sm"
      >
        {adjusting ? (
          <form onSubmit={submitAdjust} className="grid gap-4" noValidate>
            <div className="rounded-2xl bg-brand-50 p-4">
              <p className="text-sm font-bold text-ink">{adjusting.name}</p>
              <p className="mt-0.5 text-xs text-ink-soft">
                Stock actual: <strong className="text-brand-800">{adjusting.stock} unidades</strong>
              </p>
            </div>

            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => setMovementType("in")}
                className={`flex items-center justify-center gap-2 rounded-2xl border-2 px-3 py-2.5 text-sm font-bold transition ${
                  movementType === "in"
                    ? "border-emerald-500 bg-emerald-50 text-emerald-800"
                    : "border-brand-100 text-ink-soft hover:border-brand-300"
                }`}
              >
                <ArrowUpCircle className="size-4" /> Entrada
              </button>
              <button
                type="button"
                onClick={() => setMovementType("out")}
                className={`flex items-center justify-center gap-2 rounded-2xl border-2 px-3 py-2.5 text-sm font-bold transition ${
                  movementType === "out"
                    ? "border-rose-500 bg-rose-50 text-rose-700"
                    : "border-brand-100 text-ink-soft hover:border-brand-300"
                }`}
              >
                <ArrowDownCircle className="size-4" /> Salida
              </button>
            </div>

            <div>
              <label htmlFor="adjust-quantity" className="label">Cantidad</label>
              <input
                id="adjust-quantity"
                type="number"
                min={1}
                className="input"
                value={quantity}
                onChange={(event) => setQuantity(event.target.value)}
                required
              />
            </div>
            <div>
              <label htmlFor="adjust-note" className="label">Motivo o nota</label>
              <input
                id="adjust-note"
                className="input"
                value={note}
                maxLength={255}
                onChange={(event) => setNote(event.target.value)}
                placeholder={
                  movementType === "in"
                    ? "Compra a proveedor, reposición…"
                    : "Producto vencido, merma, uso interno…"
                }
              />
            </div>

            <div className="rounded-2xl bg-brand-50/60 px-4 py-3 text-sm">
              <span className="text-ink-soft">Stock resultante: </span>
              <strong className="text-brand-800">
                {Math.max(
                  0,
                  adjusting.stock + (movementType === "in" ? 1 : -1) * (Math.abs(Math.trunc(Number(quantity))) || 0),
                )}{" "}
                unidades
              </strong>
            </div>

            {fieldError ? <FieldError message={fieldError} /> : null}

            <div className="flex justify-end gap-2 border-t border-brand-50 pt-4">
              <button type="button" className="btn-ghost" onClick={() => setAdjustingId(null)} disabled={saving}>
                Cancelar
              </button>
              <button type="submit" className="btn-primary" disabled={saving}>
                {saving ? "Aplicando…" : "Aplicar ajuste"}
              </button>
            </div>
          </form>
        ) : null}
      </Modal>
    </div>
  );
}
