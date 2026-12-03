import { Navigate, Route, Routes } from "react-router-dom";
import ProtectedRoute from "./auth/ProtectedRoute";
import { ADMIN_ROLES } from "./auth/permissions";
import Layout from "./components/Layout";
import DashboardPage from "./pages/DashboardPage";
import InvoicesPage from "./pages/InvoicesPage";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import RostersPage from "./pages/RostersPage";
import SuppliesPage from "./pages/SuppliesPage";
import UsersPage from "./pages/UsersPage";
import VendorDetailPage from "./pages/VendorDetailPage";
import VendorsPage from "./pages/VendorsPage";

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route element={<ProtectedRoute />}>
        <Route element={<Layout />}>
          <Route index element={<DashboardPage />} />
          <Route path="vendors" element={<VendorsPage />} />
          <Route path="vendors/:id" element={<VendorDetailPage />} />
          <Route path="supplies" element={<SuppliesPage />} />
          <Route path="rosters" element={<RostersPage />} />
          <Route path="invoices" element={<InvoicesPage />} />
          <Route
            path="users"
            element={
              <ProtectedRoute roles={ADMIN_ROLES}>
                <UsersPage />
              </ProtectedRoute>
            }
          />
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
