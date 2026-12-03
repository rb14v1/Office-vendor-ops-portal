import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import StatusBadge from "./StatusBadge";

describe("StatusBadge", () => {
  it("renders a readable label", () => {
    render(<StatusBadge status="expiring_soon" />);
    expect(screen.getByText("Expiring soon")).toBeInTheDocument();
  });

  it("applies the warning colour for low stock", () => {
    render(<StatusBadge status="low_stock" />);
    expect(screen.getByText("Low stock")).toHaveClass("bg-amber-100");
  });

  it("applies the danger colour for out of stock", () => {
    render(<StatusBadge status="out_of_stock" />);
    expect(screen.getByText("Out of stock")).toHaveClass("bg-rose-100");
  });

  it("falls back to a neutral style for unknown statuses", () => {
    render(<StatusBadge status="mystery" />);
    expect(screen.getByText("Mystery")).toHaveClass("bg-slate-100");
  });
});
