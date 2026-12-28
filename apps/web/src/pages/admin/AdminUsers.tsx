import { useCallback, useEffect, useState } from "react";
import type { FormEvent } from "react";
import { KeyRound, Plus, Search, ShieldCheck, UserCog } from "lucide-react";
import { AdminPageHeader, AdminSection, AdminTabs, InlineLoader, TableWrap } from "../../components/admin";
import { EmptyState, ErrorState, FieldError, Modal, Toggle } from "../../components/ui";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { api, ApiError, errorMessage } from "../../lib/api";
import { formatDate, ROLE_LABELS } from "../../lib/format";
import type { Role, User } from "../../types";

type RoleFilter = "" | Role;

interface CreateForm {
  name: string;
  email: string;
  phone: string;
  role: Role;
  password: string;
}

const EMPTY_CREATE: CreateForm = { name: "", email: "", phone: "", role: "STAFF", password: "" };

export function AdminUsers() {
  const { user: currentUser } = useAuth();
  const toast = useToast();
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [roleFilter, setRoleFilter] = useState<RoleFilter>("");
  const [searchInput, setSearchInput] = useState("");
  const [q, setQ] = useState("");

  const [createOpen, setCreateOpen] = useState(false);
  const [createForm, setCreateForm] = useState<CreateForm>(EMPTY_CREATE);
  const [createErrors, setCreateErrors] = useState<Record<string, string>>({});
  const [createError, setCreateError] = useState<string | null>(null);
  const [creating, setCreating] = useState(false);

  const [editing, setEditing] = useState<User | null>(null);
  const [editForm, setEditForm] = useState({ name: "", phone: "", role: "STAFF" as Role, is_active: true, new_password: "" });
  const [editErrors, setEditErrors] = useState<Record<string, string>>({});
  const [editError, setEditError] = useState<string | null>(null);
  const [savingEdit, setSavingEdit] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      if (roleFilter) params.set("role", roleFilter);
      if (q) params.set("q", q);
      setUsers(await api<User[]>(`/admin/users?${params.toString()}`));
    } catch (err) {
      setError(errorMessage(err, "No se pudieron cargar los usuarios."));
    } finally {
      setLoading(false);
    }
  }, [roleFilter, q]);

  useEffect(() => {
    void load();
  }, [load]);

  const openCreate = () => {
    setCreateForm(EMPTY_CREATE);
    setCreateErrors({});
    setCreateError(null);
    setCreateOpen(true);
  };

  const submitCreate = async (event: FormEvent) => {
    event.preventDefault();
    setCreating(true);
    setCreateErrors({});
    setCreateError(null);
    try {
      await api<User>("/admin/users", {
        method: "POST",
        body: {
          name: createForm.name.trim(),
          email: createForm.email.trim(),
          phone: createForm.phone.trim() || null,
          role: createForm.role,
          password: createForm.password,
        },
      });
      toast.success("Usuario creado correctamente.");
      setCreateOpen(false);
      await load();
    } catch (err) {
      if (err instanceof ApiError) {
        setCreateErrors(err.fieldErrors);
        setCreateError(err.message);
      } else {
        setCreateError(errorMessage(err, "No se pudo crear el usuario."));
      }
    } finally {
      setCreating(false);
    }
  };

  const openEdit = (target: User) => {
    setEditing(target);
    setEditForm({
      name: target.name,
      phone: target.phone ?? "",
      role: target.role,
      is_active: target.is_active,
      new_password: "",
    });
    setEditErrors({});
    setEditError(null);
  };

  const submitEdit = async (event: FormEvent) => {
    event.preventDefault();
    if (!editing) return;
    setSavingEdit(true);
    setEditErrors({});
    setEditError(null);
    const payload: Record<string, unknown> = {
      name: editForm.name.trim(),
      phone: editForm.phone.trim() || null,
      role: editForm.role,
      is_active: editForm.is_active,
    };
    if (editForm.new_password.trim()) payload.new_password = editForm.new_password;
    try {
      await api<User>(`/admin/users/${editing.id}`, { method: "PATCH", body: payload });
      toast.success("Usuario actualizado. Sus sesiones activas fueron revocadas si cambió la contraseña o se desactivó.");
      setEditing(null);
      await load();
    } catch (err) {
      if (err instanceof ApiError) {
        setEditErrors(err.fieldErrors);
        setEditError(err.message);
      } else {
        setEditError(errorMessage(err, "No se pudo actualizar el usuario."));
      }
    } finally {
      setSavingEdit(false);
    }
  };

  const isSelf = editing?.id === currentUser?.id;

  return (
    <div className="space-y-5">
      <AdminPageHeader
        title="Usuarios y roles"
        description="Gestiona quién puede acceder al panel. Los administradores controlan la configuración y los empleados operan pedidos e inventario."
        actions={
          <button type="button" className="btn-primary btn-sm" onClick={openCreate}>
            <Plus className="size-4" /> Nuevo usuario
          </button>
        }
      />

      <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <AdminTabs
          tabs={[
            { value: "", label: "Todos" },
            { value: "ADMIN", label: "Administradores" },
            { value: "STAFF", label: "Empleados" },
            { value: "CUSTOMER", label: "Clientes" },
          ]}
          value={roleFilter}
          onChange={(value) => setRoleFilter(value as RoleFilter)}
        />
        <form
          className="relative w-full lg:max-w-xs"
          onSubmit={(event) => {
            event.preventDefault();
            setQ(searchInput.trim());
          }}
        >
          <Search className="pointer-events-none absolute top-1/2 left-3.5 size-4 -translate-y-1/2 text-ink-soft/60" />
          <input
            type="search"
            value={searchInput}
            onChange={(event) => setSearchInput(event.target.value)}
            placeholder="Buscar por nombre o correo…"
            aria-label="Buscar usuarios"
            className="input rounded-full py-2 pr-20 pl-9 text-sm"
          />
          <button type="submit" className="btn-primary btn-sm absolute top-1/2 right-1 -translate-y-1/2">
            Buscar
          </button>
        </form>
      </div>

      <AdminSection bodyClassName="p-0">
        {error ? (
          <div className="p-5">
            <ErrorState message={error} onRetry={() => void load()} />
          </div>
        ) : loading ? (
          <InlineLoader label="Cargando usuarios…" />
        ) : users.length === 0 ? (
          <EmptyState icon={<UserCog className="size-7" />} title="Sin usuarios" description="No hay usuarios con estos criterios." />
        ) : (
          <TableWrap>
            <thead className="bg-brand-50/60">
              <tr>
                <th className="table-th">Usuario</th>
                <th className="table-th">Rol</th>
                <th className="table-th">Estado</th>
                <th className="table-th">Último ingreso</th>
                <th className="table-th">Registro</th>
                <th className="table-th text-right">Acciones</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-brand-50">
              {users.map((item) => (
                <tr key={item.id} className="hover:bg-brand-50/40">
                  <td className="table-td">
                    <p className="font-bold text-ink">
                      {item.name}
                      {item.id === currentUser?.id ? (
                        <span className="ml-2 rounded-full bg-brand-100 px-2 py-0.5 text-[10px] font-bold text-brand-800">
                          Tú
                        </span>
                      ) : null}
                    </p>
                    <p className="text-xs text-ink-soft">{item.email}</p>
                  </td>
                  <td className="table-td">
                    <span
                      className={`pill ${
                        item.role === "ADMIN"
                          ? "bg-brand-700 text-white"
                          : item.role === "STAFF"
                            ? "bg-sky-100 text-sky-800"
                            : "bg-slate-100 text-slate-700"
                      }`}
                    >
                      {ROLE_LABELS[item.role]}
                    </span>
                  </td>
                  <td className="table-td">
                    <span
                      className={`pill ${
                        item.is_active ? "bg-emerald-100 text-emerald-800" : "bg-rose-100 text-rose-700"
                      }`}
                    >
                      {item.is_active ? "Activo" : "Inactivo"}
                    </span>
                  </td>
                  <td className="table-td text-xs text-ink-soft">{formatDate(item.last_login_at)}</td>
                  <td className="table-td text-xs text-ink-soft">{formatDate(item.created_at, false)}</td>
                  <td className="table-td text-right">
                    <button type="button" className="btn-secondary btn-sm" onClick={() => openEdit(item)}>
                      Editar
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </TableWrap>
        )}
      </AdminSection>

      {/* Crear usuario */}
      <Modal
        open={createOpen}
        onClose={() => !creating && setCreateOpen(false)}
        title="Nuevo usuario interno"
        size="sm"
      >
        <form onSubmit={submitCreate} className="grid gap-4" noValidate>
          <div className="flex items-start gap-2.5 rounded-2xl bg-brand-50 p-3.5 text-xs text-ink-soft">
            <ShieldCheck className="mt-0.5 size-4 shrink-0 text-brand-700" />
            <span>
              Los <strong className="text-ink">empleados</strong> gestionan pedidos, catálogo e inventario.
              Los <strong className="text-ink">administradores</strong> además configuran la tienda y los usuarios.
            </span>
          </div>
          <div>
            <label htmlFor="user-name" className="label">Nombre completo</label>
            <input id="user-name" className="input" required minLength={2} value={createForm.name} onChange={(e) => setCreateForm({ ...createForm, name: e.target.value })} />
            <FieldError message={createErrors.name} />
          </div>
          <div>
            <label htmlFor="user-email" className="label">Correo electrónico</label>
            <input id="user-email" type="email" className="input" required value={createForm.email} onChange={(e) => setCreateForm({ ...createForm, email: e.target.value })} />
            <FieldError message={createErrors.email} />
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="user-role" className="label">Rol</label>
              <select id="user-role" className="input" value={createForm.role} onChange={(e) => setCreateForm({ ...createForm, role: e.target.value as Role })}>
                <option value="STAFF">Empleado</option>
                <option value="ADMIN">Administrador</option>
                <option value="CUSTOMER">Cliente</option>
              </select>
              <FieldError message={createErrors.role} />
            </div>
            <div>
              <label htmlFor="user-phone" className="label">Teléfono (opcional)</label>
              <input id="user-phone" className="input" value={createForm.phone} onChange={(e) => setCreateForm({ ...createForm, phone: e.target.value })} />
              <FieldError message={createErrors.phone} />
            </div>
          </div>
          <div>
            <label htmlFor="user-password" className="label">Contraseña temporal</label>
            <input id="user-password" type="password" className="input" required minLength={8} autoComplete="new-password" value={createForm.password} onChange={(e) => setCreateForm({ ...createForm, password: e.target.value })} />
            <p className="mt-1 text-xs text-ink-soft">Mínimo 8 caracteres, con letras y números.</p>
            <FieldError message={createErrors.password} />
          </div>
          {createError ? (
            <p role="alert" className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-medium text-rose-700">
              {createError}
            </p>
          ) : null}
          <div className="flex justify-end gap-2 border-t border-brand-50 pt-4">
            <button type="button" className="btn-ghost" onClick={() => setCreateOpen(false)} disabled={creating}>
              Cancelar
            </button>
            <button type="submit" className="btn-primary" disabled={creating}>
              {creating ? "Creando…" : "Crear usuario"}
            </button>
          </div>
        </form>
      </Modal>

      {/* Editar usuario */}
      <Modal open={Boolean(editing)} onClose={() => !savingEdit && setEditing(null)} title="Editar usuario" size="sm">
        {editing ? (
          <form onSubmit={submitEdit} className="grid gap-4" noValidate>
            <p className="text-xs text-ink-soft">
              {editing.email}
            </p>
            <div>
              <label htmlFor="edit-user-name" className="label">Nombre completo</label>
              <input id="edit-user-name" className="input" required minLength={2} value={editForm.name} onChange={(e) => setEditForm({ ...editForm, name: e.target.value })} />
              <FieldError message={editErrors.name} />
            </div>
            <div>
              <label htmlFor="edit-user-phone" className="label">Teléfono</label>
              <input id="edit-user-phone" className="input" value={editForm.phone} onChange={(e) => setEditForm({ ...editForm, phone: e.target.value })} />
              <FieldError message={editErrors.phone} />
            </div>
            <div>
              <label htmlFor="edit-user-role" className="label">Rol</label>
              <select
                id="edit-user-role"
                className="input"
                value={editForm.role}
                disabled={isSelf}
                onChange={(e) => setEditForm({ ...editForm, role: e.target.value as Role })}
              >
                <option value="ADMIN">Administrador</option>
                <option value="STAFF">Empleado</option>
                <option value="CUSTOMER">Cliente</option>
              </select>
              {isSelf ? (
                <p className="mt-1 text-xs text-ink-soft">No puedes cambiar tu propio rol.</p>
              ) : null}
              <FieldError message={editErrors.role} />
            </div>
            <div className="rounded-2xl border border-brand-100 bg-brand-50/40 p-3.5">
              <Toggle
                checked={editForm.is_active}
                onChange={(value) => setEditForm({ ...editForm, is_active: value })}
                label="Cuenta activa"
                description="Al desactivarla se cierran todas sus sesiones."
                disabled={isSelf}
              />
            </div>
            <div>
              <label htmlFor="edit-user-password" className="label">
                <KeyRound className="mr-1 inline size-3.5" /> Nueva contraseña (opcional)
              </label>
              <input
                id="edit-user-password"
                type="password"
                className="input"
                autoComplete="new-password"
                value={editForm.new_password}
                onChange={(e) => setEditForm({ ...editForm, new_password: e.target.value })}
                placeholder="Déjala vacía para no cambiarla"
              />
              <FieldError message={editErrors.new_password} />
            </div>
            {editError ? (
              <p role="alert" className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-medium text-rose-700">
                {editError}
              </p>
            ) : null}
            <div className="flex justify-end gap-2 border-t border-brand-50 pt-4">
              <button type="button" className="btn-ghost" onClick={() => setEditing(null)} disabled={savingEdit}>
                Cancelar
              </button>
              <button type="submit" className="btn-primary" disabled={savingEdit}>
                {savingEdit ? "Guardando…" : "Guardar cambios"}
              </button>
            </div>
          </form>
        ) : null}
      </Modal>
    </div>
  );
}
