// Display metadata (label + colour tone) for every status-like value.
// Keys are the exact strings the backend sends (and accepts).

export const SEVERITY = {
  LOW: { label: 'Low', tone: 'info' },
  MEDIUM: { label: 'Medium', tone: 'warning' },
  HIGH: { label: 'High', tone: 'orange' },
  CRITICAL: { label: 'Critical', tone: 'error' },
};

// Order matches the workflow: OPEN -> ... -> CLOSED (REJECTED branches off).
export const ISSUE_STATUS = {
  OPEN: { label: 'Open', tone: 'info' },
  UNDER_REVIEW: { label: 'Under Review', tone: 'warning' },
  CONTAINMENT: { label: 'Containment', tone: 'orange' },
  CORRECTIVE_ACTION: { label: 'Corrective Action', tone: 'primary' },
  VERIFICATION: { label: 'Verification', tone: 'primary' },
  CLOSED: { label: 'Closed', tone: 'success' },
  REJECTED: { label: 'Rejected', tone: 'neutral' },
};

export const SUPPLIER_STATUS = {
  ACTIVE: { label: 'Active', tone: 'success' },
  INACTIVE: { label: 'Inactive', tone: 'neutral' },
  SUSPENDED: { label: 'Suspended', tone: 'error' },
};

export const ROLES = {
  ADMIN: { label: 'Admin', tone: 'error' },
  QUALITY_MANAGER: { label: 'Quality Manager', tone: 'primary' },
  QUALITY_ENGINEER: { label: 'Quality Engineer', tone: 'info' },
  SUPPLIER_USER: { label: 'Supplier User', tone: 'neutral' },
};

export const USER_ACTIVE_STATUS = {
  true: { label: 'Active', tone: 'success' },
  false: { label: 'Inactive', tone: 'neutral' },
};

export const DOCUMENT_STATUS = {
  Ready: { label: 'Ready', tone: 'success' },
  'Pending Processing': { label: 'Pending Processing', tone: 'neutral' },
};

export const CORRECTIVE_ACTION_STATUS = ['Open', 'In Progress', 'Verified', 'Closed'];

export function toOptions(map) {
  return Object.entries(map).map(([value, { label }]) => ({ value, label }));
}
