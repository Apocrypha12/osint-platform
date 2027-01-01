import React, { createContext, useState, useCallback } from 'react';

export const AuthContext = createContext();

export function AuthProvider({ children }) {
  const [userId, setUserId] = useState(localStorage.getItem('userId') || null);
  const [selectedTargetId, setSelectedTargetId] = useState(localStorage.getItem('selectedTargetId') || null);
  const [creditsBalance, setCreditsBalance] = useState(0);

  const login = useCallback((id) => {
    setUserId(id);
    localStorage.setItem('userId', id);
  }, []);

  const logout = useCallback(() => {
    setUserId(null);
    setSelectedTargetId(null);
    localStorage.removeItem('userId');
    localStorage.removeItem('selectedTargetId');
  }, []);

  const selectTarget = useCallback((targetId) => {
    if (!userId) return;
    setSelectedTargetId(targetId);
    localStorage.setItem('selectedTargetId', targetId);
  }, [userId]);

  return (
    <AuthContext.Provider
      value={{
        userId,
        selectedTargetId,
        creditsBalance,
        setCreditsBalance,
        login,
        logout,
        selectTarget,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}
