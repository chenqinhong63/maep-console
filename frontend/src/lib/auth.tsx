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
import { DEMO_TOKEN, type User } from "@/lib/api";
import { DEMO_USER } from "@/lib/demo-store";

type AuthState = {
  token: string | null;
  user: User | null;
  bootstrapping: boolean;
  guest: boolean;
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

/** Always enter as guest — no login gate for the published console. */
export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<User | null>(null);
  const [bootstrapping, setBootstrapping] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const enterGuest = useCallback(() => {
    setToken(DEMO_TOKEN);
    setUser(DEMO_USER);
    setError(null);
  }, []);

  const logout = useCallback(() => {
    enterGuest();
  }, [enterGuest]);

  const refreshMe = useCallback(async () => {
    enterGuest();
  }, [enterGuest]);

  useEffect(() => {
    enterGuest();
    setBootstrapping(false);
  }, [enterGuest]);

  const login = useCallback(async () => {
    enterGuest();
  }, [enterGuest]);

  const register = useCallback(async () => {
    enterGuest();
  }, [enterGuest]);

  const value = useMemo(
    () => ({
      token,
      user,
      bootstrapping,
      guest: true,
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
