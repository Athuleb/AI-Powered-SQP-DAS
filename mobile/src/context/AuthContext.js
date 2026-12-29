import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
} from 'react';

import { config } from '../constants/config';
import {
  CONNECTION_ERROR_MESSAGE,
  SESSION_EXPIRED_MESSAGE,
  setUnauthorizedHandler,
} from '../services/api';
import * as authService from '../services/authService';
import {
  BACKEND_KIND,
  subscribeBackend,
  subscribeBackendSwitch,
  waitForBackendReady,
} from '../services/backendConnection';

export const BACKEND_SWITCH_MESSAGE =
  'The app switched servers. Local and cloud accounts can differ, so please sign in again.';

const AuthContext = createContext(null);

/**
 * Resolves with the persisted session, or `{ session: null }`. When the server
 * cannot be reached a `notice` explains why the user is being asked to sign in.
 */
async function lookUpSession() {
  try {
    return { session: await authService.restoreSession(), notice: null };
  } catch (error) {
    return { session: null, notice: error.message };
  }
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  // A message for the Login screen: "session expired" or "server unreachable".
  const [sessionNotice, setSessionNotice] = useState(null);
  const switchingBackend = useRef(false);
  const sessionRef = useRef({ isLoading: true, token: null, sessionNotice: null });

  const applySession = useCallback((session) => {
    setUser(session?.user ?? null);
    setToken(session?.token ?? null);
  }, []);

  /** Checks secure storage for a token and validates it with GET /auth/me. */
  const restoreSession = useCallback(async () => {
    const { session, notice } = await lookUpSession();
    applySession(session);
    if (notice) setSessionNotice(notice);
  }, [applySession]);

  // Splash stays visible for a short, fixed time while the backend and session are restored.
  useEffect(() => {
    let active = true;
    const minimumSplash = new Promise((resolve) => setTimeout(resolve, config.splashDurationMs));
    Promise.all([waitForBackendReady(), minimumSplash])
      .then(() => lookUpSession())
      .then(({ session, notice }) => {
        if (!active) return;
        applySession(session);
        if (notice) setSessionNotice(notice);
        setIsLoading(false);
      });
    return () => {
      active = false;
    };
  }, [applySession]);

  const logout = useCallback(async () => {
    await authService.logout();
    applySession(null);
    setSessionNotice(null);
  }, [applySession]);

  // The API layer reports a rejected session (expired token, deactivated user);
  // clear it and let the navigator fall back to Login.
  useEffect(() => {
    setUnauthorizedHandler(() => {
      if (switchingBackend.current) return;
      authService.logout().finally(() => {
        applySession(null);
        setSessionNotice(SESSION_EXPIRED_MESSAGE);
      });
    });
    return () => setUnauthorizedHandler(null);
  }, [applySession]);

  // Local and cloud databases are independent. After a switch, keep the session
  // only when the new server accepts the current token.
  useEffect(() => {
    return subscribeBackendSwitch(async (next, previous) => {
      if (!token) return;
      if (previous.kind === BACKEND_KIND.NONE || next.kind === BACKEND_KIND.NONE) return;
      if (previous.kind === next.kind) return;
      switchingBackend.current = true;
      try {
        const user = await authService.fetchCurrentUser();
        setUser(user);
      } catch {
        await authService.logout();
        applySession(null);
        setSessionNotice(BACKEND_SWITCH_MESSAGE);
      } finally {
        switchingBackend.current = false;
      }
    });
  }, [token, applySession]);

  useEffect(() => {
    sessionRef.current = { isLoading, token, sessionNotice };
  }, [isLoading, token, sessionNotice]);

  // If launch happened while both servers were down, restore the stored session
  // once a backend becomes reachable again.
  useEffect(() => {
    return subscribeBackend((next) => {
      const current = sessionRef.current;
      if (
        current.isLoading ||
        current.token ||
        current.sessionNotice !== CONNECTION_ERROR_MESSAGE
      ) {
        return;
      }
      if (next.kind === BACKEND_KIND.NONE) return;
      restoreSession();
    });
  }, [restoreSession]);

  const login = useCallback(
    async (credentials) => {
      const session = await authService.login(credentials);
      setSessionNotice(null);
      applySession(session);
    },
    [applySession],
  );

  /** Re-reads the user from the server (role / profile may have changed). */
  const refreshUser = useCallback(async () => {
    setUser(await authService.fetchCurrentUser());
  }, []);

  const value = useMemo(
    () => ({
      user,
      token,
      isAuthenticated: Boolean(user && token),
      isLoading,
      sessionNotice,
      login,
      logout,
      restoreSession,
      refreshUser,
    }),
    [user, token, isLoading, sessionNotice, login, logout, restoreSession, refreshUser],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used inside <AuthProvider>');
  return context;
}
