import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import ErrorBanner from "./ErrorBanner";

describe("ErrorBanner", () => {
  it("renders nothing when there is no error", () => {
    const { container } = render(<ErrorBanner error={null} />);
    expect(container).toBeEmptyDOMElement();
  });

  it("shows the API detail message in an alert", () => {
    const error = Object.assign(new Error("Request failed"), {
      isAxiosError: true,
      response: { status: 401, data: { detail: "Invalid email or password" } },
    });
    render(<ErrorBanner error={error} />);
    expect(screen.getByRole("alert")).toHaveTextContent("Invalid email or password");
  });
});
