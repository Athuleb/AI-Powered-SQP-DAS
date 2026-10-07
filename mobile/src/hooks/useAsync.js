import { useCallback, useEffect, useRef, useState } from 'react';

import { ApiError, ERROR_TYPES } from '../services/api';

function normalizeError(error) {
  if (error instanceof ApiError) return error;
  return new ApiError(ERROR_TYPES.SERVER, 'Something went wrong. Please try again.');
}

/**
 * Runs an async loader and tracks loading / error / data.
 *
 * - `key` (string | number): when it changes, the loader runs again. Pass the
 *   id(s) the loader depends on, e.g. `useAsync(() => getSupplier(id), id)`.
 * - `reload({ silent })` retries; `silent` keeps the current UI (no spinner).
 * - `refresh()` powers pull-to-refresh and exposes `refreshing`.
 */
export function useAsync(loader, key = 'default') {
  const [state, setState] = useState({ data: null, error: null, loading: true });
  const [refreshing, setRefreshing] = useState(false);
  const loaderRef = useRef(loader);
  const latestRequest = useRef(0);

  useEffect(() => {
    loaderRef.current = loader;
  });

  const run = useCallback(async ({ silent = false } = {}) => {
    const requestId = ++latestRequest.current;
    if (!silent) setState((prev) => ({ ...prev, loading: true, error: null }));
    try {
      const data = await loaderRef.current();
      if (requestId === latestRequest.current) setState({ data, error: null, loading: false });
    } catch (error) {
      if (requestId === latestRequest.current) {
        setState((prev) => ({ data: prev.data, error: normalizeError(error), loading: false }));
      }
    }
  }, []);

  useEffect(() => {
    run();
    return () => {
      latestRequest.current += 1; // ignore results that arrive after unmount / key change
    };
  }, [run, key]);

  const refresh = useCallback(async () => {
    setRefreshing(true);
    await run({ silent: true });
    setRefreshing(false);
  }, [run]);

  return { ...state, refreshing, reload: run, refresh };
}
