// Data access used by every screen. Users, suppliers, quality issues and the
// dashboard come from the FastAPI backend (PostgreSQL). Documents and
// notifications have no backend until later phases and are still mock data.
// Screens never import mockData or axios directly.

import { mockDocuments, mockNotifications } from '../utils/mockData';
import { apiGet, apiPatch, apiPost, apiPut, endpoints } from './api';

/** Drops empty filter values so they are not sent as `?search=`. */
function cleanParams(params) {
  return Object.fromEntries(
    Object.entries(params).filter(
      ([, value]) => value !== undefined && value !== null && value !== '',
    ),
  );
}

// --- dashboard ----------------------------------------------------------------------

export function getDashboard() {
  return apiGet(endpoints.dashboard);
}

// --- suppliers ----------------------------------------------------------------------

export function getSuppliers({ search, status } = {}) {
  return apiGet(endpoints.suppliers, { expect: 'array', params: cleanParams({ search, status }) });
}

export function getSupplier(id) {
  return apiGet(endpoints.supplier(id));
}

export function createSupplier(payload) {
  return apiPost(endpoints.suppliers, payload);
}

export function updateSupplier(id, payload) {
  return apiPut(endpoints.supplier(id), payload);
}

export function setSupplierStatus(id, status) {
  return apiPatch(endpoints.supplierStatus(id), { status });
}

// --- quality issues -----------------------------------------------------------------

/** Resolves with `{ items, total, page, limit, pages }`. */
export function getQualityIssues({
  page = 1,
  limit = 20,
  status,
  severity,
  supplierId,
  search,
} = {}) {
  return apiGet(endpoints.qualityIssues, {
    params: cleanParams({ page, limit, status, severity, supplier_id: supplierId, search }),
  });
}

export function getQualityIssue(id) {
  return apiGet(endpoints.qualityIssue(id));
}

export function createQualityIssue(payload) {
  return apiPost(endpoints.qualityIssues, payload);
}

export function updateQualityIssue(id, payload) {
  return apiPut(endpoints.qualityIssue(id), payload);
}

export function changeQualityIssueStatus(id, status) {
  return apiPatch(endpoints.qualityIssueStatus(id), { status });
}

/** `engineerId` null un-assigns the issue. */
export function assignQualityIssue(id, engineerId) {
  return apiPatch(endpoints.qualityIssueAssign(id), { assignedEngineerId: engineerId });
}

/** Quality engineers an issue can be assigned to (managers and admins only). */
export function getAssignees() {
  return apiGet(endpoints.assignees, { expect: 'array' });
}

// --- users (admin only) -------------------------------------------------------------

export function getUsers({ search, role, isActive } = {}) {
  return apiGet(endpoints.users, {
    expect: 'array',
    params: cleanParams({ search, role, is_active: isActive }),
  });
}

export function getUser(id) {
  return apiGet(endpoints.user(id));
}

export function createUser(payload) {
  return apiPost(endpoints.users, payload);
}

export function updateUser(id, payload) {
  return apiPut(endpoints.user(id), payload);
}

export function setUserActive(id, isActive) {
  return apiPatch(endpoints.userStatus(id), { isActive });
}

// --- mock data for later phases -----------------------------------------------------
// No backend yet (Phase 3 documents, notifications), so these stay mocked.

export async function getDocuments({ supplierId, issueId } = {}) {
  return mockDocuments.filter(
    (doc) =>
      (supplierId === undefined || doc.supplierId === Number(supplierId)) &&
      (issueId === undefined || doc.issueId === Number(issueId)),
  );
}

export async function getNotifications() {
  return mockNotifications.map((notification) => ({ ...notification }));
}

/** In-memory only until notifications have a backend. */
export async function markNotificationsRead(ids) {
  const idSet = new Set(ids);
  mockNotifications.forEach((notification) => {
    if (idSet.has(notification.id)) notification.read = true;
  });
}
