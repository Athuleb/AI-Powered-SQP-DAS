// Authentication against the FastAPI backend (JWT bearer tokens).
// This module owns token persistence; nothing else reads or writes the token.

import { ApiError, apiGet, apiPost, endpoints, ERROR_TYPES, setAuthToken } from './api';
import { clearToken, loadToken, saveToken } from './tokenStorage';

/** Public registration. Does not store a token; the user signs in afterwards. */
export function register(payload) {
  return apiPost(endpoints.register, payload);
}

/** Roles and suppliers the registration form may offer. Never includes the verification code. */
export function fetchRegistrationOptions() {
  return apiGet(endpoints.registrationOptions);
}

/** Signs in and persists the token. Resolves with `{ user, token }`. */
export async function login({ email, password }) {
  const data = await apiPost(endpoints.login, { email, password });
  if (typeof data.access_token !== 'string' || !data.user) {
    throw new ApiError(ERROR_TYPES.INVALID_RESPONSE, 'The server returned an unexpected response.');
  }
  await saveToken(data.access_token);
  setAuthToken(data.access_token);
  return { user: data.user, token: data.access_token };
}

/** Forgets the session on this device. Tokens are stateless, so there is nothing to revoke. */
export async function logout() {
  setAuthToken(null);
  await clearToken();
}

/**
 * Restores a persisted session at app start. Resolves with `{ user, token }`
 * or `null` when there is no valid session.
 *
 * A rejected token (expired, user deactivated) is discarded. If the server
 * simply cannot be reached the error is rethrown and the stored token is kept,
 * so a brief outage does not force a re-login next time.
 */
export async function restoreSession() {
  const token = await loadToken();
  if (!token) return null;

  setAuthToken(token);
  try {
    const user = await apiGet(endpoints.me);
    return { user, token };
  } catch (error) {
    setAuthToken(null);
    if (error instanceof ApiError && error.isConnectionError) throw error;
    await clearToken();
    return null;
  }
}

/** Re-reads the signed-in user (e.g. after the profile or role changed). */
export function fetchCurrentUser() {
  return apiGet(endpoints.me);
}
