import { BACKEND_KIND, CONNECTION_STATUS } from '../services/backendConnection';
import { useBackend } from '../context/BackendContext';

export const BACKEND_STATUS = {
  CHECKING: 'checking',
  CONNECTED: 'connected',
  DEGRADED: 'degraded', // API reachable but PostgreSQL is not
  DISCONNECTED: 'disconnected',
};

export const BACKEND_LABEL = {
  [BACKEND_KIND.LOCAL]: 'LOCAL SERVER',
  [BACKEND_KIND.CLOUD]: 'CLOUD SERVER',
  [BACKEND_KIND.NONE]: 'SERVER DISCONNECTED',
};

/** Shared local / cloud connection state. One monitor serves the whole app. */
export function useBackendStatus() {
  const backend = useBackend();

  let status = BACKEND_STATUS.CHECKING;
  if (backend.status === CONNECTION_STATUS.DISCONNECTED) status = BACKEND_STATUS.DISCONNECTED;
  else if (backend.status === CONNECTION_STATUS.CONNECTED) status = BACKEND_STATUS.CONNECTED;
  else if (backend.status === CONNECTION_STATUS.DEGRADED) status = BACKEND_STATUS.DEGRADED;
  else if (backend.checking) status = BACKEND_STATUS.CHECKING;

  const label =
    backend.kind === BACKEND_KIND.NONE && backend.status === CONNECTION_STATUS.CHECKING
      ? 'Checking…'
      : (BACKEND_LABEL[backend.kind] ?? BACKEND_LABEL[BACKEND_KIND.NONE]);

  return {
    status,
    health: backend.health,
    check: backend.retry,
    kind: backend.kind,
    label,
    baseUrl: backend.baseUrl,
    lastSuccessAt: backend.lastSuccessAt,
    checking: backend.checking,
  };
}
