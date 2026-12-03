import type { ReactNode } from "react";
import { Navigate, Outlet, useLocation } from "react-router-dom";
import type { Role } from "../api/types";
import { useAuth } from "./AuthContext";
import { hasRole } from "./permissions";

interface ProtectedRouteProps {
  roles?: Role[];
  children?: ReactNode;
}

export default function ProtectedRoute({ roles, children }: ProtectedRouteProps) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return <div className="p-8 text-sm text-slate-500">Loading session...</div>;
  }
  if (!user) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }
  if (roles && !hasRole(user, roles)) {
    return (
      <div className="card m-8 text-rose-600" role="alert">
        You do not have permission to view this page.
      </div>
    );
  }
  return <>{children ?? <Outlet />}</>;
}
