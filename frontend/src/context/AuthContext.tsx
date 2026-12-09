import React, { createContext, useContext, useEffect, useState } from "react";
import { authApi } from "../api/endpoints";
import type { User } from "../types";

interface AuthContextValue {
  user: User | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (payload: {
    email: string;
    username: string;
    full_name: string;
    password: string;
  }) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  useEffect(() => {
    const initAuth = async () => {
      const token = localStorage.getItem("aegisops_access_token");
      if (!token) {
        setIsLoading(false);
        return;
      }
      try {
        const me = await authApi.me();
        setUser(me);
      } catch {
        localStorage.removeItem("aegisops_access_token");
        localStorage.removeItem("aegisops_refresh_token");
        setUser(null);
      } finally {
        setIsLoading(false);
      }
    };
    initAuth();
  }, []);

  const login = async (email: string, password: string) => {
    const res = await authApi.login({ email, password });
    localStorage.setItem("aegisops_access_token", res.access_token);
    localStorage.setItem("aegisops_refresh_token", res.refresh_token);
    setUser(res.user);
  };

  const register = async (payload: {
    email: string;
    username: string;
    full_name: string;
    password: string;
  }) => {
    const res = await authApi.register(payload);
    localStorage.setItem("aegisops_access_token", res.access_token);
    localStorage.setItem("aegisops_refresh_token", res.refresh_token);
    setUser(res.user);
  };

  const logout = async () => {
    const refreshToken = localStorage.getItem("aegisops_refresh_token");
    if (refreshToken) {
      try {
        await authApi.logout(refreshToken);
      } catch {
        // Proceed with local token cleanup even if server session already expired
      }
    }
    localStorage.removeItem("aegisops_access_token");
    localStorage.removeItem("aegisops_refresh_token");
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isLoading,
        isAuthenticated: Boolean(user),
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return ctx;
}
