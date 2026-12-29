import axios from 'axios';

import { config } from '../constants/config';
import {
  BACKEND_KIND,
  detectBackend,
  getBackendSnapshot,
  getSelectedBaseUrl,
} from './backendConnection';

export const CONNECTION_ERROR_MESSAGE =
  'Unable to connect to server. Please check your network connection.';
export const SESSION_EXPIRED_MESSAGE = 'Your session has expired. Please sign in again.';

export const ERROR_TYPES = {
  NETWORK: 'network',
  TIMEOUT: 'timeout',
  SERVER: 'server',
  NOT_FOUND: 'not_found',
  INVALID_RESPONSE: 'invalid_response',
  UNAUTHORIZED: 'unauthorized', // 401: missing / invalid / expired token or bad credentials
  FORBIDDEN: 'forbidden', // 403: signed in, but this role may not do that
  CONFLICT: 'conflict', // 409: duplicate value or invalid workflow transition
  VALIDATION: 'validation', // 400 / 422: the request was rejected as invalid
};

/** Every failure surfaced to the UI is an ApiError, so screens never see raw Axios errors. */
export class ApiError extends Error {
  constructor(type, message, status, fieldErrors) {
    super(message);
    this.name = 'ApiError';
    this.type = type;
    this.status = status;
    /** `{ fieldName: message }` for 422 responses, so forms can mark individual inputs. */
    this.fieldErrors = fieldErrors ?? {};
  }

  /** True when the failure means the backend could not be reached at all. */
  get isConnectionError() {
    return this.type === ERROR_TYPES.NETWORK || this.type === ERROR_TYPES.TIMEOUT;
  }
}

function fieldErrorsFrom(data) {
  if (!Array.isArray(data?.errors)) return {};
  return data.errors.reduce((acc, item) => {
    if (item?.field && item?.message && !acc[item.field]) acc[item.field] = item.message;
    return acc;
  }, {});
}

function toApiError(error) {
  if (error instanceof ApiError) return error;

  if (error.code === 'ECONNABORTED' || error.code === 'ETIMEDOUT') {
    return new ApiError(ERROR_TYPES.TIMEOUT, CONNECTION_ERROR_MESSAGE);
  }
  if (!error.response) {
    return new ApiError(ERROR_TYPES.NETWORK, CONNECTION_ERROR_MESSAGE);
  }

  const { status, data } = error.response;
  const detail = typeof data?.detail === 'string' ? data.detail : null;

  switch (status) {
    case 400:
    case 422:
      return new ApiError(
        ERROR_TYPES.VALIDATION,
        detail ?? 'Please check the entered values and try again.',
        status,
        fieldErrorsFrom(data),
      );
    case 401:
      return new ApiError(ERROR_TYPES.UNAUTHORIZED, detail ?? SESSION_EXPIRED_MESSAGE, status);
    case 403:
      return new ApiError(
        ERROR_TYPES.FORBIDDEN,
        detail ?? 'You do not have permission to do that.',
        status,
      );
    case 404:
      return new ApiError(
        ERROR_TYPES.NOT_FOUND,
        detail ?? 'The requested record was not found.',
        status,
      );
    case 409:
      return new ApiError(
        ERROR_TYPES.CONFLICT,
        detail ?? 'This conflicts with existing data.',
        status,
      );
    default:
      // 5xx: never show server internals, only the generic text.
      return new ApiError(
        ERROR_TYPES.SERVER,
        status >= 500
          ? 'The server could not process the request. Please try again later.'
          : (detail ?? 'The server could not process the request. Please try again later.'),
        status,
      );
  }
}

function selectedApiBaseUrl() {
  return `${getSelectedBaseUrl()}${config.apiPrefix}`;
}

function isSafeRetryMethod(method) {
  return String(method || 'get').toLowerCase() === 'get';
}

// --- session wiring ---------------------------------------------------------------
// The token is kept in memory for requests (reading the keystore per request
// would be slow); tokenStorage persists it. AuthContext owns both.

let authToken = null;
let unauthorizedHandler = null;

export function setAuthToken(token) {
  authToken = token ?? null;
}

/** AuthContext registers what happens when the server rejects the current session. */
export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = handler;
}

// Centralised client; every request carries the Bearer token when signed in.
// eslint-disable-next-line import/no-named-as-default-member -- axios is a default-export-only factory in RN
export const apiClient = axios.create({
  baseURL: `${config.localApiBaseUrl}${config.apiPrefix}`,
  timeout: config.apiTimeoutMs,
  headers: { Accept: 'application/json' },
});

apiClient.interceptors.request.use((request) => {
  request.baseURL = selectedApiBaseUrl();
  if (authToken) {
    request.headers.Authorization = `Bearer ${authToken}`;
    request.sentToken = authToken;
  }
  return request;
});

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const apiError = toApiError(error);
    const request = error.config;

    // Connection failures trigger a backend re-check. GET may retry once after a
    // switch; POST / PUT / PATCH / DELETE are never replayed automatically.
    if (apiError.isConnectionError && request && !request.skipBackendFailover) {
      const previousKind = getBackendSnapshot().kind;
      await detectBackend();
      const next = getBackendSnapshot();
      if (
        isSafeRetryMethod(request.method) &&
        !request.backendRetried &&
        next.kind !== BACKEND_KIND.NONE &&
        next.kind !== previousKind
      ) {
        request.backendRetried = true;
        request.baseURL = selectedApiBaseUrl();
        return apiClient.request(request);
      }
    }

    // A 401 on a request that carried the *current* token means the session is
    // over (expired, user deactivated). Requests that carried an older token
    // (e.g. in flight during logout) and the login call itself are ignored.
    const sentToken = request?.sentToken;
    if (apiError.type === ERROR_TYPES.UNAUTHORIZED && sentToken && sentToken === authToken) {
      authToken = null;
      unauthorizedHandler?.();
    }
    return Promise.reject(apiError);
  },
);

const SHAPES = {
  object: (data) => data !== null && typeof data === 'object' && !Array.isArray(data),
  array: (data) => Array.isArray(data),
};

function checkShape(data, expect) {
  if (!SHAPES[expect](data)) {
    throw new ApiError(ERROR_TYPES.INVALID_RESPONSE, 'The server returned an unexpected response.');
  }
  return data;
}

/**
 * Request helpers that validate the payload shape ("object" | "array") so a
 * malformed response becomes a handled error instead of a render-time crash.
 */
export async function apiGet(path, { expect = 'object', params } = {}) {
  const { data } = await apiClient.get(path, { params });
  return checkShape(data, expect);
}

export async function apiPost(path, body, { expect = 'object' } = {}) {
  const { data } = await apiClient.post(path, body);
  return checkShape(data, expect);
}

export async function apiPut(path, body, { expect = 'object' } = {}) {
  const { data } = await apiClient.put(path, body);
  return checkShape(data, expect);
}

export async function apiPatch(path, body, { expect = 'object' } = {}) {
  const { data } = await apiClient.patch(path, body);
  return checkShape(data, expect);
}

export const endpoints = {
  health: '/health',
  login: '/auth/login',
  register: '/auth/register',
  registrationOptions: '/auth/registration-options',
  me: '/auth/me',
  dashboard: '/dashboard',
  suppliers: '/suppliers',
  supplier: (id) => `/suppliers/${id}`,
  supplierStatus: (id) => `/suppliers/${id}/status`,
  qualityIssues: '/quality-issues',
  qualityIssue: (id) => `/quality-issues/${id}`,
  qualityIssueStatus: (id) => `/quality-issues/${id}/status`,
  qualityIssueAssign: (id) => `/quality-issues/${id}/assign`,
  assignees: '/quality-issues/assignees',
  users: '/users',
  user: (id) => `/users/${id}`,
  userStatus: (id) => `/users/${id}/status`,
};

/** Connectivity test: resolves with the /api/health payload. */
export function checkHealth() {
  return apiGet(endpoints.health);
}
