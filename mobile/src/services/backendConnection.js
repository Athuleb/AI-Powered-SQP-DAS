// Single source of truth for local / cloud backend selection.
// Health probes use fetch so they never share Axios auth interceptors.

import { AppState } from 'react-native';

import { config } from '../constants/config';

export const BACKEND_KIND = {
  LOCAL: 'local',
  CLOUD: 'cloud',
  NONE: 'none',
};

export const CONNECTION_STATUS = {
  CHECKING: 'checking',
  CONNECTED: 'connected',
  DEGRADED: 'degraded',
  DISCONNECTED: 'disconnected',
};

const listeners = new Set();
const switchListeners = new Set();

let snapshot = createSnapshot({
  kind: BACKEND_KIND.NONE,
  status: CONNECTION_STATUS.CHECKING,
  baseUrl: config.localApiBaseUrl,
  health: null,
  lastSuccessAt: null,
});

let detectPromise = null;
let monitorStarted = false;
let intervalId = null;
let intervalDelay = null;
let appStateSub = null;
let lastSwitchAt = 0;
let localRecoveryHits = 0;
let readyResolved = false;
let resolveReady = null;
const readyPromise = new Promise((resolve) => {
  resolveReady = resolve;
});

function createSnapshot(partial) {
  return {
    kind: BACKEND_KIND.NONE,
    status: CONNECTION_STATUS.CHECKING,
    baseUrl: config.localApiBaseUrl,
    health: null,
    lastSuccessAt: null,
    checking: false,
    ...partial,
  };
}

function emit() {
  listeners.forEach((listener) => listener(snapshot));
}

function emitSwitch(previous, next) {
  switchListeners.forEach((listener) => listener(next, previous));
}

function markReady() {
  if (readyResolved) return;
  readyResolved = true;
  resolveReady?.(snapshot);
}

function urlsMatch(a, b) {
  return strip(a) === strip(b);
}

function strip(url) {
  return String(url || '').replace(/\/+$/, '');
}

function isCloudUrl(url) {
  return urlsMatch(url, config.cloudApiBaseUrl);
}

/** Local candidate: env override if present, otherwise Expo / emulator detection. */
export function getLocalBaseUrl() {
  return snapshot.kind === BACKEND_KIND.LOCAL ? snapshot.baseUrl : config.localApiBaseUrl;
}

function getLocalCandidates() {
  return config.localApiCandidates?.length ? config.localApiCandidates : [config.localApiBaseUrl];
}

async function probeLocal() {
  for (const url of getLocalCandidates()) {
    if (isCloudUrl(url)) continue;
    const result = await probeHealth(url, config.localHealthTimeoutMs);
    if (result.ok) return { ...result, url };
  }
  return { ok: false, url: config.localApiBaseUrl };
}

export function getCloudBaseUrl() {
  return config.cloudApiBaseUrl;
}

export function getBackendSnapshot() {
  return snapshot;
}

export function getSelectedBaseUrl() {
  return snapshot.baseUrl || config.localApiBaseUrl;
}

export function subscribeBackend(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function subscribeBackendSwitch(listener) {
  switchListeners.add(listener);
  return () => switchListeners.delete(listener);
}

export function waitForBackendReady(timeoutMs = config.backendReadyTimeoutMs) {
  startBackendMonitor();
  if (readyResolved) return Promise.resolve(snapshot);
  return Promise.race([
    readyPromise,
    new Promise((resolve) => {
      setTimeout(() => resolve(snapshot), timeoutMs);
    }),
  ]);
}

export function isValidHealthPayload(data) {
  return Boolean(
    data &&
    typeof data === 'object' &&
    (data.status === 'ok' || data.status === 'degraded') &&
    typeof data.service === 'string' &&
    (data.database === 'connected' || data.database === 'disconnected'),
  );
}

async function probeHealth(baseUrl, timeoutMs) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch(`${strip(baseUrl)}${config.apiPrefix}/health`, {
      method: 'GET',
      headers: { Accept: 'application/json' },
      signal: controller.signal,
    });
    if (!response.ok) return { ok: false };
    const data = await response.json();
    if (!isValidHealthPayload(data)) return { ok: false };
    return { ok: true, health: data };
  } catch {
    return { ok: false };
  } finally {
    clearTimeout(timer);
  }
}

function statusFromHealth(health) {
  return health?.status === 'ok' ? CONNECTION_STATUS.CONNECTED : CONNECTION_STATUS.DEGRADED;
}

function applySelection(next, { switched = false } = {}) {
  const previous = snapshot;
  snapshot = createSnapshot({
    ...snapshot,
    ...next,
    checking: false,
  });
  emit();
  markReady();
  if (switched && previous.kind !== snapshot.kind) {
    lastSwitchAt = Date.now();
    localRecoveryHits = 0;
    emitSwitch(previous, snapshot);
  }
}

function selectBackend(kind, baseUrl, health) {
  const switched = snapshot.kind !== BACKEND_KIND.NONE && snapshot.kind !== kind;
  applySelection(
    {
      kind,
      baseUrl,
      health,
      status: statusFromHealth(health),
      lastSuccessAt: Date.now(),
    },
    { switched },
  );
}

function selectDisconnected() {
  const switched = snapshot.kind !== BACKEND_KIND.NONE;
  applySelection(
    {
      kind: BACKEND_KIND.NONE,
      status: CONNECTION_STATUS.DISCONNECTED,
      health: null,
      baseUrl: snapshot.baseUrl || config.localApiBaseUrl,
    },
    { switched },
  );
}

function cooldownActive() {
  return Date.now() - lastSwitchAt < config.backendSwitchCooldownMs;
}

async function detectInternal({ manual = false } = {}) {
  snapshot = createSnapshot({ ...snapshot, checking: true, status: snapshot.status });
  emit();

  const cloudUrl = getCloudBaseUrl();
  const localIsCloud = getLocalCandidates().every((url) => isCloudUrl(url));

  // A configured URL that already points at Render is treated as the cloud backend.
  if (localIsCloud) {
    const cloud = await probeHealth(cloudUrl, config.cloudHealthTimeoutMs);
    if (cloud.ok) selectBackend(BACKEND_KIND.CLOUD, cloudUrl, cloud.health);
    else selectDisconnected();
    return snapshot;
  }

  const preferLocal = snapshot.kind !== BACKEND_KIND.CLOUD || manual;
  if (preferLocal || snapshot.kind === BACKEND_KIND.NONE) {
    const local = await probeLocal();
    if (local.ok) {
      selectBackend(BACKEND_KIND.LOCAL, local.url, local.health);
      return snapshot;
    }

    // One short retry before leaving LOCAL, so a brief blip does not flip servers.
    if (snapshot.kind === BACKEND_KIND.LOCAL && !manual) {
      const localRetry = await probeLocal();
      if (localRetry.ok) {
        selectBackend(BACKEND_KIND.LOCAL, localRetry.url, localRetry.health);
        return snapshot;
      }
    }

    const cloud = await probeHealth(cloudUrl, config.cloudHealthTimeoutMs);
    if (cloud.ok) selectBackend(BACKEND_KIND.CLOUD, cloudUrl, cloud.health);
    else selectDisconnected();
    return snapshot;
  }

  // Currently on CLOUD: look for a stable local recovery before switching back.
  const local = await probeLocal();
  if (local.ok) {
    localRecoveryHits += 1;
    if (localRecoveryHits >= config.localRecoverySuccesses && !cooldownActive()) {
      selectBackend(BACKEND_KIND.LOCAL, local.url, local.health);
      return snapshot;
    }
  } else {
    localRecoveryHits = 0;
  }

  const cloud = await probeHealth(cloudUrl, config.cloudHealthTimeoutMs);
  if (cloud.ok) {
    applySelection({
      kind: BACKEND_KIND.CLOUD,
      baseUrl: cloudUrl,
      health: cloud.health,
      status: statusFromHealth(cloud.health),
      lastSuccessAt: Date.now(),
    });
    return snapshot;
  }

  const localFallback = await probeLocal();
  if (localFallback.ok) selectBackend(BACKEND_KIND.LOCAL, localFallback.url, localFallback.health);
  else selectDisconnected();
  return snapshot;
}

/** Run detection once; concurrent callers share the same in-flight check. */
export function detectBackend(options = {}) {
  if (detectPromise) return detectPromise;
  detectPromise = detectInternal(options).finally(() => {
    detectPromise = null;
  });
  return detectPromise;
}

export function retryBackendConnection() {
  return detectBackend({ manual: true });
}

function scheduleMonitor() {
  const delay =
    snapshot.kind === BACKEND_KIND.NONE
      ? config.disconnectedRetryIntervalMs
      : config.healthCheckIntervalMs;
  if (intervalId && intervalDelay === delay) return;
  if (intervalId) clearInterval(intervalId);
  intervalDelay = delay;
  intervalId = setInterval(() => {
    detectBackend();
  }, delay);
}

export function startBackendMonitor() {
  if (monitorStarted) return;
  monitorStarted = true;
  detectBackend().finally(scheduleMonitor);

  appStateSub = AppState.addEventListener('change', (nextState) => {
    if (nextState === 'active') detectBackend();
  });
}

export function stopBackendMonitor() {
  monitorStarted = false;
  if (intervalId) {
    clearInterval(intervalId);
    intervalId = null;
    intervalDelay = null;
  }
  appStateSub?.remove();
  appStateSub = null;
}

subscribeBackend(() => {
  if (monitorStarted) scheduleMonitor();
});
