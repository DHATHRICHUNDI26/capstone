import { createContext, useContext, useState } from "react";
import { apiRequest, setAccessToken } from "../services/api";
const AuthContext = createContext(null);
export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(false);
  async function login(email, password) {
    setLoading(true);
    try {
      const result = await apiRequest("/auth/login", {
        method: "POST",
        body: { email, password },
      });
      setAccessToken(result.access_token);
      const currentUser = await apiRequest("/auth/me");
      setUser(currentUser);
      return currentUser;
    } catch (error) {
      setAccessToken(null);
      setUser(null);
      throw error;
    } finally {
      setLoading(false);
    }
  }
  function logout() {
    setAccessToken(null);
    setUser(null);
  }
  return (
    <AuthContext.Provider
      value={{ user, loading, login, logout, isAuthenticated: !!user }}
    >
      {children}
    </AuthContext.Provider>
  );
}
export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return context;
}
