import React, { createContext, useContext, useState, useEffect } from 'react';
import {
  claimTelegram, panelLogin, logout as apiLogout, fetchJSON, refreshAccessToken, clearTokens,
} from '../services/api';

const AuthContext = createContext();

// Panel shef (admin) va operator uchun; boshqa rol bilan kirgan sessiya yopiladi.
// Operator faqat Dashboard → Foydalanuvchilar (qo'ng'iroq ro'yxati) ni ko'radi.
const NOT_ADMIN = 'Bu panel faqat shef va operator uchun.';

function isAdmin(user) {
  return user?.role === 'admin' || user?.role === 'operator';
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    // Dastur ochilganda refresh token bilan foydalanuvchini tekshirish
    const initAuth = async () => {
      const refreshed = await refreshAccessToken();
      if (refreshed) {
        try {
          const userData = await fetchJSON('/auth/me/');
          if (isAdmin(userData)) setUser(userData);
          else await apiLogout();
        } catch {
          clearTokens();
        }
      }
      setIsLoading(false);
    };
    initAuth();
  }, []);

  /** Bot tasdiqlagan Telegram sessiyasi bilan kirish. */
  const loginWithTelegram = async (token) => {
    const data = await claimTelegram(token);
    if (!isAdmin(data.user)) {
      await apiLogout();
      throw new Error(NOT_ADMIN);
    }
    setUser(data.user);
    return data;
  };

  /** Login (telefon) + parol bilan kirish. */
  const loginWithPassword = async (login, password) => {
    const data = await panelLogin(login, password);
    if (!isAdmin(data.user)) {
      await apiLogout();
      throw new Error(NOT_ADMIN);
    }
    setUser(data.user);
    return data;
  };

  const logout = async () => {
    await apiLogout();
    setUser(null);
  };

  if (isLoading) {
    return <div className="min-h-screen flex items-center justify-center bg-gray-900 text-white">Yuklanmoqda...</div>;
  }

  return (
    <AuthContext.Provider value={{ user, isOperator: user?.role === 'operator', loginWithTelegram, loginWithPassword, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
