import { useCallback, useEffect, useRef, useState } from 'react';

import { ApiError, ERROR_TYPES } from '../services/api';

function normalizeError(error) {
  if (error instanceof ApiError) return error;
  return new ApiError(ERROR_TYPES.SERVER, 'Something went wrong. Please try again.');
}

const INITIAL = {
  items: [],
  page: 0,
  pages: 1,
  total: 0,
  loading: true, // first page
  loadingMore: false,
  error: null, // first-page failure
  moreError: null, // load-more failure (the list stays visible)
};

/**
 * Server-side pagination for list screens.
 *
 * `loader(page)` resolves with `{ items, page, pages, total }`. Whenever `key`
 * changes (filters / search text) the list restarts from page 1; results of
 * superseded requests are ignored. `loadMore` appends the next page.
 */
export function usePagedQuery(loader, key) {
  const [state, setState] = useState(INITIAL);
  const [refreshing, setRefreshing] = useState(false);
  const loaderRef = useRef(loader);
  const latestRequest = useRef(0);
  const stateRef = useRef(state);

  useEffect(() => {
    loaderRef.current = loader;
    stateRef.current = state;
  });

  const loadFirstPage = useCallback(async ({ silent = false } = {}) => {
    const requestId = ++latestRequest.current;
    if (!silent) setState((prev) => ({ ...prev, loading: true, error: null, moreError: null }));
    try {
      const result = await loaderRef.current(1);
      if (requestId !== latestRequest.current) return;
      setState({
        items: result.items,
        page: result.page,
        pages: result.pages,
        total: result.total,
        loading: false,
        loadingMore: false,
        error: null,
        moreError: null,
      });
    } catch (error) {
      if (requestId !== latestRequest.current) return;
      setState((prev) => ({ ...prev, loading: false, error: normalizeError(error) }));
    }
  }, []);

  useEffect(() => {
    loadFirstPage();
    return () => {
      latestRequest.current += 1;
    };
  }, [loadFirstPage, key]);

  const loadMore = useCallback(async () => {
    const current = stateRef.current;
    if (current.loading || current.loadingMore || current.error || current.page >= current.pages) {
      return;
    }
    const requestId = ++latestRequest.current;
    setState((prev) => ({ ...prev, loadingMore: true, moreError: null }));
    try {
      const result = await loaderRef.current(current.page + 1);
      if (requestId !== latestRequest.current) return;
      setState((prev) => ({
        ...prev,
        items: [...prev.items, ...result.items],
        page: result.page,
        pages: result.pages,
        total: result.total,
        loadingMore: false,
      }));
    } catch (error) {
      if (requestId !== latestRequest.current) return;
      setState((prev) => ({ ...prev, loadingMore: false, moreError: normalizeError(error) }));
    }
  }, []);

  const refresh = useCallback(async () => {
    setRefreshing(true);
    await loadFirstPage({ silent: true });
    setRefreshing(false);
  }, [loadFirstPage]);

  return { ...state, refreshing, reload: loadFirstPage, refresh, loadMore };
}
