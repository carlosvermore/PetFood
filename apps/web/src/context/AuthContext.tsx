import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { api, clearSession, hasRefreshToken, refreshSession, setSession } from "../lib/api";
import type { TokenPair, User } from "../types";

interface RegisterInput {
  name: string;
  email: string;
  phone?: string;
  password: string;
}

interface AuthContextValue {
  user: User | null;
  initializing: boolean;
  isAdmin: boolean;
  isStaff: boolean;
  login: (email: string, password: string) => Promise<User>;
  register: (payload: RegisterInput) => Promise<User>;
  logout: () => Promise<void>;
  updateUser: (user: User) => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [initializing, setInitializing] = useState(true);

  useEffect(() => {
    let cancelled = false;
    const bootstrap = async () => {
      if (!hasRefreshToken()) {
        setInitializing(false);
        return;
      }
      const pair = await refreshSession();
      if (!cancelled) {
        if (pair) setUser(pair.user);
        setInitializing(false);
      }
    };
    void bootstrap();

    const onExpired = () => {
      setUser(null);
    };
    window.addEventListener("petfood:session-expired", onExpired);
    return () => {
      cancelled = true;
      window.removeEventListener("petfood:session-expired", onExpired);
    };
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const pair = await api<TokenPair>("/auth/login", {
      method: "POST",
      body: { email, password },
      auth: false,
    });
    setSession(pair);
    setUser(pair.user);
    return pair.user;
  }, []);

  const register = useCallback(async (payload: RegisterInput) => {
    const pair = await api<TokenPair>("/auth/register", {
      method: "POST",
      body: payload,
      auth: false,
    });
    setSession(pair);
    setUser(pair.user);
    return pair.user;
  }, []);

  const logout = useCallback(async () => {
    const refreshToken = window.localStorage.getItem("petfood.refresh");
    try {
      if (refreshToken) {
        await api("/auth/logout", { method: "POST", body: { refresh_token: refreshToken } });
      }
    } catch {
      // el cierre de sesión local siempre debe completarse
    } finally {
      clearSession();
      setUser(null);
    }
  }, []);

  const updateUser = useCallback((next: User) => setUser(next), []);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      initializing,
      isAdmin: user?.role === "ADMIN",
      isStaff: user?.role === "ADMIN" || user?.role === "STAFF",
      login,
      register,
      logout,
      updateUser,
    }),
    [user, initializing, login, register, logout, updateUser],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth debe usarse dentro de AuthProvider");
  return context;
}
