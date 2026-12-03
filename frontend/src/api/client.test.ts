import { AxiosError, AxiosHeaders } from "axios";
import { describe, expect, it } from "vitest";
import { errorMessage } from "./client";

function axiosError(status: number, data: unknown): AxiosError {
  return new AxiosError("Request failed", "ERR_BAD_REQUEST", undefined, undefined, {
    status,
    data,
    statusText: "",
    headers: {},
    config: { headers: new AxiosHeaders() },
  } as never);
}

describe("errorMessage", () => {
  it("returns the string detail from the API", () => {
    expect(errorMessage(axiosError(409, { detail: "Invoice number already exists" }))).toBe("Invoice number already exists");
  });

  it("joins validation error messages from a 422 response", () => {
    const error = axiosError(422, {
      detail: [{ msg: "Field required" }, { msg: "Input should be less than or equal to 5" }],
    });
    expect(errorMessage(error)).toBe("Field required; Input should be less than or equal to 5");
  });

  it("removes the pydantic 'Value error' prefix from custom validation messages", () => {
    const error = axiosError(422, {
      detail: [{ msg: "Value error, Email must end in .in, .com or .org" }],
    });
    expect(errorMessage(error)).toBe("Email must end in .in, .com or .org");
  });

  it("gives a permission message for 403 without a detail", () => {
    expect(errorMessage(axiosError(403, {}))).toBe("You do not have permission for this action");
  });

  it("falls back to the axios message when no detail is present", () => {
    expect(errorMessage(axiosError(500, undefined))).toBe("Request failed");
  });

  it("returns the message of a plain Error", () => {
    expect(errorMessage(new Error("Network down"))).toBe("Network down");
  });

  it("returns a generic message for unknown values", () => {
    expect(errorMessage({ anything: true })).toBe("Something went wrong");
    expect(errorMessage(null)).toBe("Something went wrong");
  });
});
