import { describe, expect, it } from "vitest";
import { formatDate, formatDateTime, formatINR, roleLabel, statusLabel } from "./format";

describe("formatINR", () => {
  it("uses Indian digit grouping with the rupee symbol", () => {
    expect(formatINR(125000)).toBe("₹1,25,000");
  });

  it("formats zero", () => {
    expect(formatINR(0)).toBe("₹0");
  });

  it("rounds to whole rupees", () => {
    expect(formatINR(1234.56)).toBe("₹1,235");
  });

  it("formats crores", () => {
    expect(formatINR(20000000)).toBe("₹2,00,00,000");
  });
});

describe("formatDate", () => {
  it("formats an ISO date-only string without timezone shift", () => {
    expect(formatDate("2026-03-05")).toContain("Mar");
    expect(formatDate("2026-03-05")).toContain("2026");
    expect(formatDate("2026-03-05")).toMatch(/^05/);
  });
});

describe("formatDateTime", () => {
  it("returns a non-empty string for an ISO timestamp", () => {
    expect(formatDateTime("2026-03-05T10:30:00Z").length).toBeGreaterThan(0);
  });
});

describe("statusLabel", () => {
  it("converts snake_case to sentence case", () => {
    expect(statusLabel("cab_transport")).toBe("Cab transport");
    expect(statusLabel("expiring_soon")).toBe("Expiring soon");
  });

  it("leaves single words capitalised", () => {
    expect(statusLabel("paid")).toBe("Paid");
  });
});

describe("roleLabel", () => {
  it("labels ops manager role", () => {
    expect(roleLabel("ops_manager")).toBe("Ops manager");
  });
});
