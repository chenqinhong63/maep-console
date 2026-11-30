"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { api, type User } from "@/lib/api";

const TOKEN_KEY = "maep_token";

type AuthState = {
  token: string | null;
  user: User | null;
  bootstrapping: boolean;
  error: string | null;
  setError: (msg: string | null) => void;
  login: (email: string, password: string) => Promise<void>;
  register: (body: {
    organization_name: string;
    organization_slug: string;
    email: string;
    password: string;
    display_name: string;
  }) => Promise<void>;
  logout: () => void;
  refreshMe: () => Promise<void>;
};

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<User | null>(null);
  const [bootstrapping, setBootstrapping] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const logout = useCallback(() => {
    localStorage.removeItem(TOKEN_KEY);
    setToken(null);
    setUser(null);
  }, []);

  const refreshMe = useCallback(async () => {
    const saved = localStorage.getItem(TOKEN_KEY);
    if (!saved) {
      setToken(null);
      setUser(null);
      return;
    }
    const me = await api.me(saved);
    setToken(saved);
    setUser(me);
  }, []);

  useEffect(() => {
    refreshMe()
      .catch(() => {
        localStorage.removeItem(TOKEN_KEY);
        setToken(null);
        setUser(null);
      })
      .finally(() => setBootstrapping(false));
  }, [refreshMe]);

  const login = useCallback(async (email: string, password: string) => {
    const bundle = await api.login({ email, password });
    localStorage.setItem(TOKEN_KEY, bundle.access_token);
    setToken(bundle.access_token);
    setUser(bundle.user);
    setError(null);
  }, []);

  const register = useCallback(
    async (body: {
      organization_name: string;
      organization_slug: string;
      email: string;
      password: string;
      display_name: string;
    }) => {
      const bundle = await api.register(body);
      localStorage.setItem(TOKEN_KEY, bundle.access_token);
      setToken(bundle.access_token);
      setUser(bundle.user);
      setError(null);
    },
    [],
  );

  const value = useMemo(
    () => ({
      token,
      user,
      bootstrapping,
      error,
      setError,
      login,
      register,
      logout,
      refreshMe,
    }),
    [token, user, bootstrapping, error, login, register, logout, refreshMe],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth 必须在 AuthProvider 内使用");
  return ctx;
}
