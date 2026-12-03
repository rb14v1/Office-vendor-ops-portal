import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { useAuth } from "../auth/AuthContext";
import { isAdmin } from "../auth/permissions";
import { roleLabel } from "../lib/format";

const baseLinks = [
  { to: "/", label: "Dashboard", end: true },
  { to: "/vendors", label: "Vendors" },
  { to: "/supplies", label: "Supplies" },
  { to: "/rosters", label: "Cab rosters" },
  { to: "/invoices", label: "Invoices" },
];

const linkClass = ({ isActive }: { isActive: boolean }) =>
  `whitespace-nowrap rounded-lg px-3 py-2 text-sm ${isActive ? "bg-indigo-600 text-white" : "text-slate-300 hover:bg-slate-800"}`;

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const links = isAdmin(user) ? [...baseLinks, { to: "/users", label: "Users" }] : baseLinks;

  const handleLogout = () => {
    logout();
    queryClient.clear();
    navigate("/login");
  };

  return (
    <div className="flex min-h-screen bg-slate-50">
      <aside className="hidden w-60 shrink-0 flex-col bg-slate-900 p-4 md:flex">
        <div className="mb-6 px-2 text-lg font-semibold text-white">Vendor Ops</div>
        <nav aria-label="Main navigation" className="flex flex-col gap-1">
          {links.map((link) => (
            <NavLink key={link.to} to={link.to} end={link.end} className={linkClass}>
              {link.label}
            </NavLink>
          ))}
        </nav>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="border-b border-slate-200 bg-white px-4 py-3 md:px-8">
          <div className="flex items-center justify-between gap-4">
            <nav aria-label="Mobile navigation" className="flex gap-2 overflow-x-auto md:hidden">
              {links.map((link) => (
                <NavLink
                  key={link.to}
                  to={link.to}
                  end={link.end}
                  className={({ isActive }) =>
                    `whitespace-nowrap rounded-lg px-3 py-1.5 text-sm ${isActive ? "bg-indigo-600 text-white" : "bg-slate-100 text-slate-700"}`
                  }
                >
                  {link.label}
                </NavLink>
              ))}
            </nav>
            <div className="ml-auto flex items-center gap-3 text-sm">
              <span className="font-medium">{user?.name}</span>
              <span className="rounded bg-slate-100 px-2 py-0.5 text-xs text-slate-600">
                {user ? roleLabel(user.role) : ""}
              </span>
              <button type="button" className="btn-secondary" onClick={handleLogout}>
                Log out
              </button>
            </div>
          </div>
        </header>
        <main className="flex-1 p-4 md:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
