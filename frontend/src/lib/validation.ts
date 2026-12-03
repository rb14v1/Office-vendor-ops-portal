// Browser-side mirror of the backend rules in backend/app/schemas/common.py.
// The API remains the authority; these keep the forms and the server in step.

export const ALNUM_SPACE_PATTERN = "[A-Za-z0-9]+( [A-Za-z0-9]+)*";
export const LETTER_SPACE_PATTERN = "[A-Za-z]+( [A-Za-z]+)*";
export const EMPLOYEE_CODE_PATTERN = "[A-Za-z0-9]{2,20}";
export const UNIT_PATTERN = "[A-Za-z]{1,20}";
export const VEHICLE_PATTERN = "[A-Za-z0-9]+(-[A-Za-z0-9]+)*";
export const PHONE_PATTERN = "[0-9]{10}";
export const INVOICE_NUMBER_PATTERN = "[A-Za-z0-9][A-Za-z0-9/_-]{2,39}";
export const EMAIL_PATTERN = "[^@\\s]+@[^@\\s]+\\.([iI][nN]|[cC][oO][mM]|[oO][rR][gG])";

export const NOT_ALNUM_SPACE = /[^A-Za-z0-9 ]/g;
export const NOT_LETTER_SPACE = /[^A-Za-z ]/g;
export const NOT_ALNUM = /[^A-Za-z0-9]/g;
export const NOT_LETTER = /[^A-Za-z]/g;
export const NOT_VEHICLE = /[^A-Za-z0-9-]/g;
export const NOT_DIGIT = /\D/g;
export const NOT_INVOICE_NUMBER = /[^A-Za-z0-9/_-]/g;

/** Removes disallowed characters as the user types, then collapses repeated spaces. */
export function stripDisallowed(value: string, disallowed: RegExp): string {
  return value.replace(disallowed, "").replace(/ {2,}/g, " ");
}

/** Today's date as YYYY-MM-DD, matching the backend's UTC date. */
export function todayIso(): string {
  return new Date().toISOString().slice(0, 10);
}
