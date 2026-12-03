import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { AuthState } from "../auth/AuthContext";
import { AuthContext } from "../auth/AuthContext";
import LoginPage from "./LoginPage";

const loginMock = vi.fn();

vi.mock("../api/endpoints", () => ({
  authApi: { login: (...args: unknown[]) => loginMock(...args) },
}));

const user = { id: "1", name: "Asha Rao", email: "admin@vendorops.in", role: "admin" as const, created_at: "2026-01-01" };

function renderPage(setSession = vi.fn()) {
  const auth: AuthState = { user: null, loading: false, setSession, logout: vi.fn() };
  const queryClient = new QueryClient({ defaultOptions: { mutations: { retry: false, throwOnError: false } } });
  render(
    <QueryClientProvider client={queryClient}>
      <AuthContext.Provider value={auth}>
        <MemoryRouter initialEntries={["/login"]}>
          <LoginPage />
        </MemoryRouter>
      </AuthContext.Provider>
    </QueryClientProvider>
  );
  return { setSession };
}

describe("LoginPage", () => {
  beforeEach(() => loginMock.mockReset());
  afterEach(() => vi.clearAllMocks());

  it("renders email and password fields", () => {
    renderPage();
    expect(screen.getByLabelText("Email")).toBeInTheDocument();
    expect(screen.getByLabelText("Password")).toBeInTheDocument();
  });

  it("submits credentials and stores the session on success", async () => {
    loginMock.mockResolvedValue({ access_token: "token-123", token_type: "bearer", user });
    const { setSession } = renderPage();

    await userEvent.type(screen.getByLabelText("Email"), "admin@vendorops.in");
    await userEvent.type(screen.getByLabelText("Password"), "Demo@12345");
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));

    await waitFor(() => expect(setSession).toHaveBeenCalledWith("token-123", user));
    expect(loginMock).toHaveBeenCalledWith("admin@vendorops.in", "Demo@12345");
  });

  it("links to registration", () => {
    renderPage();
    expect(screen.getByRole("link", { name: "Create an account" })).toHaveAttribute("href", "/register");
  });
});
