// UI-level role checks, used only to decide what to SHOW. The backend enforces
// every rule regardless of what the app displays. Record-level permissions
// (may this user edit / re-status / assign THIS issue) come from the backend in
// the issue's `permissions` object rather than being re-derived here.

export const ROLE = {
  ADMIN: 'ADMIN',
  QUALITY_MANAGER: 'QUALITY_MANAGER',
  QUALITY_ENGINEER: 'QUALITY_ENGINEER',
  SUPPLIER_USER: 'SUPPLIER_USER',
};

const MANAGER_ROLES = [ROLE.ADMIN, ROLE.QUALITY_MANAGER];
const INTERNAL_ROLES = [ROLE.ADMIN, ROLE.QUALITY_MANAGER, ROLE.QUALITY_ENGINEER];

export const canManageUsers = (user) => user?.role === ROLE.ADMIN;
export const canManageSuppliers = (user) => MANAGER_ROLES.includes(user?.role);
export const canCreateIssues = (user) => INTERNAL_ROLES.includes(user?.role);
export const canAssignIssues = (user) => MANAGER_ROLES.includes(user?.role);
export const isSupplierUser = (user) => user?.role === ROLE.SUPPLIER_USER;
