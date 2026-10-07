import Constants from 'expo-constants';
import { Platform } from 'react-native';

const API_PORT = process.env.EXPO_PUBLIC_API_PORT || '8000';
const LOOPBACK_HOSTS = ['localhost', '127.0.0.1'];

/**
 * Resolve the FastAPI base URL without hardcoding a machine-specific address.
 *
 * 1. EXPO_PUBLIC_API_URL (mobile/.env) always wins.
 * 2. In development, reuse the host that serves the JS bundle: it is the dev
 *    machine, which also runs the API, so physical devices work out of the box.
 * 3. Fallback: the Android emulator reaches the host through 10.0.2.2.
 */
function resolveApiBaseUrl() {
  const explicit = process.env.EXPO_PUBLIC_API_URL;
  if (explicit) {
    return explicit.replace(/\/+$/, '');
  }

  const devHost = Constants.expoConfig?.hostUri?.split(':')[0];
  const emulatorLoopback = Platform.OS === 'android' && LOOPBACK_HOSTS.includes(devHost);
  if (devHost && !emulatorLoopback) {
    return `http://${devHost}:${API_PORT}`;
  }

  return Platform.OS === 'android' ? `http://10.0.2.2:${API_PORT}` : `http://localhost:${API_PORT}`;
}

export const config = {
  appName: 'Supplier Quality AI',
  appVersion: Constants.expoConfig?.version ?? '0.3.0',
  apiBaseUrl: resolveApiBaseUrl(),
  apiPrefix: '/api',
  apiTimeoutMs: 10000,
  issuesPageSize: 20,
  splashDurationMs: 1800,
  healthCheckIntervalMs: 30000,
};

// Roadmap phases referenced by "coming soon" messages.
export const PHASES = {
  CORE_MANAGEMENT: 2,
  DOCUMENTS: 3,
  AI_ANALYSIS: 4,
  REPORT_GENERATION: 5,
};
