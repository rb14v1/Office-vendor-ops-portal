import type { Role, User } from "../api/types";

export const ADMIN_ROLES: Role[] = ["admin"];
export const WRITE_ROLES: Role[] = ["admin", "ops_manager"];
export const REQUEST_ROLES: Role[] = ["admin", "ops_manager", "employee"];

export function hasRole(user: User | null | undefined, roles: Role[]): boolean {
  return !!user && roles.includes(user.role);
}

export const canWrite = (user: User | null | undefined) => hasRole(user, WRITE_ROLES);
export const canRequest = (user: User | null | undefined) => hasRole(user, REQUEST_ROLES);
export const isAdmin = (user: User | null | undefined) => hasRole(user, ADMIN_ROLES);
