import React, { createContext, useContext, useEffect, useState } from 'react';
import { api } from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    const saved = localStorage.getItem('stagepass_user');
    return saved ? JSON.parse(saved) : null;
  });
  const [loading, setLoading] = useState(Boolean(localStorage.getItem('stagepass_token')));

  useEffect(() => {
    const token = localStorage.getItem('stagepass_token');
    if (!token) {
      setLoading(false);
      return;
    }
    api
      .me()
      .then((profile) => {
        setUser(profile);
        localStorage.setItem('stagepass_user', JSON.stringify(profile));
      })
      .catch(() => {
        localStorage.removeItem('stagepass_token');
        localStorage.removeItem('stagepass_user');
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const persistSession = (authResponse) => {
    localStorage.setItem('stagepass_token', authResponse.access_token);
    localStorage.setItem('stagepass_user', JSON.stringify(authResponse.user));
    setUser(authResponse.user);
  };

  const login = async (credentials) => {
    const res = await api.login(credentials);
    persistSession(res);
    return res.user;
  };

  const register = async (payload) => {
    const res = await api.register(payload);
    persistSession(res);
    return res.user;
  };

  const logout = () => {
    localStorage.removeItem('stagepass_token');
    localStorage.removeItem('stagepass_user');
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside AuthProvider');
  }
  return ctx;
}
