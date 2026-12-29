import Constants from 'expo-constants';
import { Platform } from 'react-native';

const API_PORT = process.env.EXPO_PUBLIC_API_PORT || '8000';
const LOOPBACK_HOSTS = ['localhost', '127.0.0.1'];
const CLOUD_API_URL = 'https://ai-powered-sqp-das.onrender.com';

function stripTrailingSlash(url) {
  return url.replace(/\/+$/, '');
}

/**
 * Resolve the local FastAPI base URL without hardcoding a machine-specific address.
 *
 * 1. EXPO_PUBLIC_API_URL (mobile/.env) pins the local address when set.
 * 2. In development, reuse the host that serves the JS bundle: it is the dev
 *    machine, which also runs the API, so physical devices work out of the box.
 * 3. Fallback: the Android emulator reaches the host through 10.0.2.2.
 */
export function resolveDetectedLocalApiBaseUrl() {
  const devHost = Constants.expoConfig?.hostUri?.split(':')[0];
  const emulatorLoopback = Platform.OS === 'android' && LOOPBACK_HOSTS.includes(devHost);
  if (devHost && !emulatorLoopback) {
    return `http://${devHost}:${API_PORT}`;
  }

  return Platform.OS === 'android' ? `http://10.0.2.2:${API_PORT}` : `http://localhost:${API_PORT}`;
}

export function resolveLocalApiBaseUrl() {
  const explicit = process.env.EXPO_PUBLIC_API_URL?.trim();
  if (explicit) {
    return stripTrailingSlash(explicit);
  }
  return resolveDetectedLocalApiBaseUrl();
}

/** Local URLs to probe, override first, then the existing Expo / emulator detection. */
export function resolveLocalApiCandidates() {
  const urls = [];
  const explicit = process.env.EXPO_PUBLIC_API_URL?.trim();
  if (explicit) urls.push(stripTrailingSlash(explicit));
  const detected = resolveDetectedLocalApiBaseUrl();
  if (!urls.includes(detected)) urls.push(detected);
  return urls;
}

const localApiBaseUrl = resolveLocalApiBaseUrl();

export const config = {
  appName: 'Supplier Quality AI',
  appVersion: Constants.expoConfig?.version ?? '0.3.0',
  // Kept for existing screens; runtime requests use the selected backend URL.
  apiBaseUrl: localApiBaseUrl,
  localApiBaseUrl,
  localApiCandidates: resolveLocalApiCandidates(),
  cloudApiBaseUrl: CLOUD_API_URL,
  apiPrefix: '/api',
  apiTimeoutMs: 10000,
  localHealthTimeoutMs: 2500,
  cloudHealthTimeoutMs: 7000,
  issuesPageSize: 20,
  splashDurationMs: 1800,
  healthCheckIntervalMs: 30000,
  disconnectedRetryIntervalMs: 15000,
  backendSwitchCooldownMs: 10000,
  localRecoverySuccesses: 2,
  backendReadyTimeoutMs: 10000,
};

// Roadmap phases referenced by "coming soon" messages.
export const PHASES = {
  CORE_MANAGEMENT: 2,
  DOCUMENTS: 3,
  AI_ANALYSIS: 4,
  REPORT_GENERATION: 5,
};
