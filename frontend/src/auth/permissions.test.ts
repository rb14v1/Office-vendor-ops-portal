import { describe, expect, it } from "vitest";
import type { User } from "../api/types";
import { canRequest, canWrite, hasRole, isAdmin } from "./permissions";

const makeUser = (role: User["role"]): User => ({
  id: "1",
  name: "Test User",
  email: "test@vendorops.in",
  role,
  created_at: "2026-01-01T00:00:00Z",
});

describe("permissions", () => {
  it("admin has every capability", () => {
    const admin = makeUser("admin");
    expect(isAdmin(admin)).toBe(true);
    expect(canWrite(admin)).toBe(true);
    expect(canRequest(admin)).toBe(true);
  });

  it("ops manager can write but is not admin", () => {
    const ops = makeUser("ops_manager");
    expect(canWrite(ops)).toBe(true);
    expect(isAdmin(ops)).toBe(false);
  });

  it("employee can request but not write", () => {
    const employee = makeUser("employee");
    expect(canRequest(employee)).toBe(true);
    expect(canWrite(employee)).toBe(false);
  });

  it("viewer has no write or request capability", () => {
    const viewer = makeUser("viewer");
    expect(canWrite(viewer)).toBe(false);
    expect(canRequest(viewer)).toBe(false);
    expect(isAdmin(viewer)).toBe(false);
  });

  it("signed-out users have no capability", () => {
    expect(hasRole(null, ["admin"])).toBe(false);
    expect(canWrite(undefined)).toBe(false);
  });
});
