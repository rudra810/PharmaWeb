import React, { createContext, useContext, useEffect, useState, useCallback } from 'react';
import { apiRequest, clearTokens, getToken, setTokens } from '../lib/api';

export interface AuthUser {
  id: string;
  full_name: string;
  email: string;
  phone: string;
  role_name: 'super_admin' | 'pharmacy_owner' | 'pharmacist' | 'pharmacy_staff';
  company_id: string | null;
  branch_id: string | null;
  is_active: boolean;
  company: {
    id: string;
    name: string;
    slug: string;
    status: string;
    plan_type: string;
    is_demo?: boolean;
  } | null;
  branch: {
    id: string;
    name: string;
    slug: string;
    city: string;
    state: string;
  } | null;
  subscription: {
    id: string;
    product_type: string;
    status: string;
    price_inr: number;
    staff_limit: number;
    branch_limit: number;
    starts_at?: string | null;
    activated_at?: string | null;
    expires_at: string | null;
    auto_renew?: boolean;
  } | null;
  entitlements?: {
    tier: 'locked' | 'basic' | 'pro';
    product_type: string;
    status: string;
    payment_state?: string;
    has_verified_payment?: boolean;
    is_expired: boolean;
    expires_at: string | null;
    activated_at?: string | null;
    upgrade_price_inr: number;
    one_time_price_inr: number;
    features: Record<string, boolean>;
  };
}

interface AuthContextValue {
  user: AuthUser | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<AuthUser>;
  register: (payload: Record<string, any>) => Promise<AuthUser>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshUser = useCallback(async () => {
    const token = getToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await apiRequest<AuthUser>('/auth/me');
      setUser(me);
    } catch {
      clearTokens();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  const login = async (email: string, password: string) => {
    const data = await apiRequest<{
      access_token: string;
      refresh_token: string;
      user: AuthUser;
    }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
    setTokens(data.access_token, data.refresh_token);
    setUser(data.user);
    return data.user;
  };

  const register = async (payload: Record<string, any>) => {
    const data = await apiRequest<{
      access_token: string;
      refresh_token: string;
      user: AuthUser;
    }>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    setTokens(data.access_token, data.refresh_token);
    setUser(data.user);
    return data.user;
  };

  const logout = async () => {
    const token = getToken();
    if (token) {
      try {
        await apiRequest('/auth/logout', { method: 'POST' });
      } catch {
        // Proceed with local token cleanup even if the token already expired or network failed.
      }
    }
    clearTokens();
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
