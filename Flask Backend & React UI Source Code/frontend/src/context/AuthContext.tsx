import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import type { ReactNode } from 'react';
import { apiClient, setApiToken, setOnUnauthorized } from '../api/client';
import type { User, UserRole } from '../types';

interface RegisterPayload {
  fullName: string;
  email: string;
  password: string;
  role: UserRole;
  phone?: string;
  address?: string;
  restaurantName?: string;
  cuisine?: string;
}

interface AuthContextValue {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<User>;
  register: (payload: RegisterPayload) => Promise<User>;
  logout: () => Promise<void>;
  updateProfile: (payload: { fullName: string; phone: string; address: string }) => Promise<User>;
  homePathForRole: (role: UserRole) => string;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function homePathForRole(role: UserRole): string {
  if (role === 'RESTAURANT') return '/restaurant';
  if (role === 'DELIVERY_PARTNER') return '/delivery';
  return '/customer';
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);

  const clearSession = useCallback(() => {
    setApiToken(null);
    setToken(null);
    setUser(null);
  }, []);

  useEffect(() => {
    setOnUnauthorized(clearSession);
    return () => setOnUnauthorized(null);
  }, [clearSession]);

  const login = useCallback(async (email: string, password: string): Promise<User> => {
    const { data } = await apiClient.post<{ token: string; user: User }>('/auth/login', {
      email,
      password,
    });
    setApiToken(data.token);
    setToken(data.token);
    setUser(data.user);
    return data.user;
  }, []);

  const register = useCallback(async (payload: RegisterPayload): Promise<User> => {
    const { data } = await apiClient.post<{ token: string; user: User }>('/auth/register', payload);
    setApiToken(data.token);
    setToken(data.token);
    setUser(data.user);
    return data.user;
  }, []);

  const logout = useCallback(async () => {
    try {
      if (token) {
        await apiClient.post('/auth/logout');
      }
    } catch {
      // Clear local session even if server token already expired
    } finally {
      clearSession();
    }
  }, [token, clearSession]);

  const updateProfile = useCallback(
    async (payload: { fullName: string; phone: string; address: string }): Promise<User> => {
      const { data } = await apiClient.put<{ user: User }>('/auth/me', payload);
      setUser(data.user);
      return data.user;
    },
    []
  );

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated: Boolean(user && token),
        login,
        register,
        logout,
        updateProfile,
        homePathForRole,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
