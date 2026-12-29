import { createContext, useContext, useEffect, useMemo, useState } from 'react';

import {
  getBackendSnapshot,
  retryBackendConnection,
  startBackendMonitor,
  stopBackendMonitor,
  subscribeBackend,
} from '../services/backendConnection';

const BackendContext = createContext(null);

export function BackendProvider({ children }) {
  const [backend, setBackend] = useState(getBackendSnapshot);

  useEffect(() => {
    const unsubscribe = subscribeBackend(setBackend);
    startBackendMonitor();
    return () => {
      unsubscribe();
      stopBackendMonitor();
    };
  }, []);

  const value = useMemo(
    () => ({
      ...backend,
      retry: retryBackendConnection,
    }),
    [backend],
  );

  return <BackendContext.Provider value={value}>{children}</BackendContext.Provider>;
}

export function useBackend() {
  const context = useContext(BackendContext);
  if (!context) throw new Error('useBackend must be used inside <BackendProvider>');
  return context;
}
