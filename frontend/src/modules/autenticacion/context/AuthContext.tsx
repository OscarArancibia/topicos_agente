import React, { createContext, useState, useEffect, ReactNode } from 'react';
import { User, LoginCredentials } from '../types/auth.types';
import { authApi } from '../services/authApi';
import { tokens } from '@/shared/http/tokens';

export interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  loading: boolean;
  login: (credentials: LoginCredentials, mantenerSesion?: boolean) => Promise<void>;
  logout: () => void;
}

export const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  useEffect(() => {
    const initAuth = async () => {
      const token = tokens.acceso();
      if (token) {
        try {
          const currentUser = await authApi.getCurrentUser();
          setUser(currentUser);
        } catch {
          tokens.limpiar();
          setUser(null);
        }
      }
      setLoading(false);
    };

    initAuth();
  }, []);

  const login = async (credentials: LoginCredentials, mantenerSesion = true) => {
    const data = await authApi.login(credentials);
    tokens.guardar(data.tokens.access, data.tokens.refresh, mantenerSesion);
    setUser(data.user);
  };

  const logout = () => {
    tokens.limpiar();
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: !!user,
        loading,
        login,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};
