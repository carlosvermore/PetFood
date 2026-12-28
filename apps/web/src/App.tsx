import type { ReactNode } from "react";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import { AccountLayout } from "./layouts/AccountLayout";
import { AdminLayout } from "./layouts/AdminLayout";
import { StoreLayout } from "./layouts/StoreLayout";
import { PageLoader } from "./components/ui";
import { useAuth } from "./context/AuthContext";
import { HomePage } from "./pages/Home";
import { CatalogPage } from "./pages/Catalog";
import { ProductDetailPage } from "./pages/ProductDetail";
import { CartPage } from "./pages/Cart";
import { CheckoutPage } from "./pages/Checkout";
import { LoginPage } from "./pages/Login";
import { RegisterPage } from "./pages/Register";
import { NotFoundPage } from "./pages/NotFound";
import { ProfilePage } from "./pages/account/ProfilePage";
import { OrdersPage } from "./pages/account/OrdersPage";
import { OrderDetailPage } from "./pages/account/OrderDetailPage";
import { AddressesPage } from "./pages/account/AddressesPage";
import { FavoritesPage } from "./pages/account/FavoritesPage";
import { AdminDashboard } from "./pages/admin/AdminDashboard";
import { AdminOrders } from "./pages/admin/AdminOrders";
import { AdminProducts } from "./pages/admin/AdminProducts";
import { AdminCategories } from "./pages/admin/AdminCategories";
import { AdminInventory } from "./pages/admin/AdminInventory";
import { AdminCustomers } from "./pages/admin/AdminCustomers";
import { AdminUsers } from "./pages/admin/AdminUsers";
import { AdminReports } from "./pages/admin/AdminReports";
import { AdminSettings } from "./pages/admin/AdminSettings";
import { AdminAudit } from "./pages/admin/AdminAudit";

function FullPageLoader() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-cream">
      <PageLoader label="Verificando tu sesión…" />
    </div>
  );
}

function RequireAuth({ children }: { children: ReactNode }) {
  const { user, initializing } = useAuth();
  const location = useLocation();
  if (initializing) return <FullPageLoader />;
  if (!user) {
    return (
      <Navigate
        to="/ingresar"
        replace
        state={{ from: `${location.pathname}${location.search}` }}
      />
    );
  }
  return <>{children}</>;
}

function RequireStaff({ children }: { children: ReactNode }) {
  const { user, initializing, isStaff } = useAuth();
  if (initializing) return <FullPageLoader />;
  if (!user) return <Navigate to="/ingresar" replace state={{ from: "/admin" }} />;
  if (!isStaff) return <Navigate to="/" replace />;
  return <>{children}</>;
}

export default function App() {
  return (
    <Routes>
      <Route element={<StoreLayout />}>
        <Route path="/" element={<HomePage />} />
        <Route path="/tienda" element={<CatalogPage />} />
        <Route path="/producto/:slug" element={<ProductDetailPage />} />
        <Route path="/carrito" element={<CartPage />} />
        <Route
          path="/checkout"
          element={
            <RequireAuth>
              <CheckoutPage />
            </RequireAuth>
          }
        />
        <Route path="/ingresar" element={<LoginPage />} />
        <Route path="/registro" element={<RegisterPage />} />
        <Route
          path="/cuenta"
          element={
            <RequireAuth>
              <AccountLayout />
            </RequireAuth>
          }
        >
          <Route index element={<ProfilePage />} />
          <Route path="pedidos" element={<OrdersPage />} />
          <Route path="pedidos/:orderId" element={<OrderDetailPage />} />
          <Route path="direcciones" element={<AddressesPage />} />
          <Route path="favoritos" element={<FavoritesPage />} />
        </Route>
        <Route path="*" element={<NotFoundPage />} />
      </Route>

      <Route
        path="/admin"
        element={
          <RequireStaff>
            <AdminLayout />
          </RequireStaff>
        }
      >
        <Route index element={<AdminDashboard />} />
        <Route path="pedidos" element={<AdminOrders />} />
        <Route path="productos" element={<AdminProducts />} />
        <Route path="categorias" element={<AdminCategories />} />
        <Route path="inventario" element={<AdminInventory />} />
        <Route path="clientes" element={<AdminCustomers />} />
        <Route path="usuarios" element={<AdminUsers />} />
        <Route path="reportes" element={<AdminReports />} />
        <Route path="configuracion" element={<AdminSettings />} />
        <Route path="auditoria" element={<AdminAudit />} />
      </Route>
    </Routes>
  );
}
