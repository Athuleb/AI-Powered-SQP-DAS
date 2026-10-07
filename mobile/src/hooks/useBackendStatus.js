import { useCallback, useEffect } from 'react';

import { config } from '../constants/config';
import { checkHealth } from '../services/api';
import { useAsync } from './useAsync';

export const BACKEND_STATUS = {
  CHECKING: 'checking',
  CONNECTED: 'connected',
  DEGRADED: 'degraded', // API reachable but PostgreSQL is not
  DISCONNECTED: 'disconnected',
};

/** Polls GET /api/health and reports API + database connectivity. */
export function useBackendStatus() {
  const { data, error, loading, reload } = useAsync(checkHealth);

  // Background polling is silent so the indicator does not flicker.
  useEffect(() => {
    const timer = setInterval(() => reload({ silent: true }), config.healthCheckIntervalMs);
    return () => clearInterval(timer);
  }, [reload]);

  // Manual re-check (tap on the indicator, pull-to-refresh) shows "Checking…".
  const check = useCallback(() => reload(), [reload]);

  let status = BACKEND_STATUS.CHECKING;
  if (error) status = BACKEND_STATUS.DISCONNECTED;
  else if (!loading && data) {
    status = data.status === 'ok' ? BACKEND_STATUS.CONNECTED : BACKEND_STATUS.DEGRADED;
  }

  return { status, health: error ? null : data, check };
}
