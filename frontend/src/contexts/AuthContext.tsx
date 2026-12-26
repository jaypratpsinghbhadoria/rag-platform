import React, { createContext, useContext, useEffect, useState } from 'react';
import { api, getToken, setToken, clearToken } from '../services/api';
import type { User } from '../types';

type AuthCtx = { user: User | null; loading: boolean; login: (e: string, p: string) => Promise<void>; register: (e: string, p: string, n: string) => Promise<void>; logout: () => void; };
const Ctx = createContext<AuthCtx>(null as any);

async function ensureSession(): Promise<User> {
  const t = getToken();
  if (t) {
    try { return await api.me(); } catch { clearToken(); }
  }
  // Auto sign-in to default local workspace (no login UI).
  try {
    const r = await api.login('admin@example.com', 'changeme123');
    setToken(r.access_token);
    return await api.me();
  } catch {
    // If default user missing, create it then login.
    await api.register('admin@example.com', 'changeme123', 'Workspace');
    const r = await api.login('admin@example.com', 'changeme123');
    setToken(r.access_token);
    return await api.me();
  }
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  useEffect(() => { (async () => {
    try { setUser(await ensureSession()); }
    catch { /* backend may be starting; leave null and let app retry via refresh */ }
    finally { setLoading(false); }
  })(); }, []);
  const login = async (email: string, password: string) => { const r = await api.login(email, password); setToken(r.access_token); setUser(await api.me()); };
  const register = async (email: string, password: string, name: string) => { await api.register(email, password, name); await login(email, password); };
  const logout = () => { clearToken(); setUser(null); };
  return <Ctx.Provider value={{ user, loading, login, register, logout }}>{children}</Ctx.Provider>;
}
export function useAuth() { return useContext(Ctx); }
