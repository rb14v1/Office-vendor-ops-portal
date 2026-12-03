import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it } from "vitest";
import type { AuthState } from "./AuthContext";
import { AuthContext } from "./AuthContext";
import ProtectedRoute from "./ProtectedRoute";
import type { User } from "../api/types";

const makeUser = (role: User["role"]): User => ({
  id: "1",
  name: "Test",
  email: "t@vendorops.in",
  role,
  created_at: "2026-01-01",
});

function renderAt(path: string, auth: Partial<AuthState>) {
  const value: AuthState = { user: null, loading: false, setSession: () => {}, logout: () => {}, ...auth };
  return render(
    <AuthContext.Provider value={value}>
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/login" element={<div>Login screen</div>} />
          <Route
            path="/admin"
            element={
              <ProtectedRoute roles={["admin"]}>
                <div>Admin content</div>
              </ProtectedRoute>
            }
          />
          <Route path="/home" element={<ProtectedRoute><div>Home content</div></ProtectedRoute>} />
        </Routes>
      </MemoryRouter>
    </AuthContext.Provider>
  );
}

describe("ProtectedRoute", () => {
  it("shows a loading state while the session is being restored", () => {
    renderAt("/home", { loading: true, user: null });
    expect(screen.getByText("Loading session...")).toBeInTheDocument();
  });

  it("redirects anonymous users to login", () => {
    renderAt("/home", { user: null });
    expect(screen.getByText("Login screen")).toBeInTheDocument();
  });

  it("renders children for any signed-in user when no role is required", () => {
    renderAt("/home", { user: makeUser("viewer") });
    expect(screen.getByText("Home content")).toBeInTheDocument();
  });

  it("renders children when the role is allowed", () => {
    renderAt("/admin", { user: makeUser("admin") });
    expect(screen.getByText("Admin content")).toBeInTheDocument();
  });

  it("blocks signed-in users whose role is not allowed", () => {
    renderAt("/admin", { user: makeUser("ops_manager") });
    expect(screen.getByRole("alert")).toHaveTextContent("You do not have permission");
    expect(screen.queryByText("Admin content")).not.toBeInTheDocument();
  });
});
