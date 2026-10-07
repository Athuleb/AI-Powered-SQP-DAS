// The JWT lives in the platform keystore (iOS Keychain / Android Keystore) via
// expo-secure-store, never in AsyncStorage or plain files. Only the token is
// persisted; the user profile is always re-fetched from GET /auth/me so role
// and active-status changes made by an admin take effect on the next launch.

import * as SecureStore from 'expo-secure-store';

const TOKEN_KEY = 'sqai.accessToken';

// SecureStore does not exist on every platform (e.g. a web preview). Fall back
// to memory only, which never persists a token insecurely, so such a session
// simply ends when the app closes.
let memoryToken = null;
let secureStoreAvailable;

async function isSecureStoreAvailable() {
  if (secureStoreAvailable === undefined) {
    try {
      secureStoreAvailable = await SecureStore.isAvailableAsync();
    } catch {
      secureStoreAvailable = false;
    }
  }
  return secureStoreAvailable;
}

export async function saveToken(token) {
  memoryToken = token;
  if (await isSecureStoreAvailable()) {
    await SecureStore.setItemAsync(TOKEN_KEY, token);
  }
}

export async function loadToken() {
  if (await isSecureStoreAvailable()) {
    try {
      return (await SecureStore.getItemAsync(TOKEN_KEY)) ?? null;
    } catch {
      return null; // unreadable keystore entry: treat as signed out
    }
  }
  return memoryToken;
}

export async function clearToken() {
  memoryToken = null;
  if (await isSecureStoreAvailable()) {
    try {
      await SecureStore.deleteItemAsync(TOKEN_KEY);
    } catch {
      // Nothing useful to do: the in-memory token is already gone.
    }
  }
}
