import { createContext, useContext, useState, useCallback, useEffect } from "react";
import api from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const checkAuth = useCallback(async () => {
    const token = sessionStorage.getItem("access_token");
    if (token) {
      try {
        // Optionally fetch user profile from backend
        // For now, we'll assume the token is valid if it exists
        // and we'll decode the username or just set a placeholder
        // Since we don't have a /me endpoint shown, we'll just set the user
        // normally you'd verify the token or fetch user details
        setUser({ username: "User" }); // Placeholder or decoded from token
      } catch (err) {
        sessionStorage.removeItem("access_token");
        sessionStorage.removeItem("refresh_token");
      }
    }
    setLoading(false);
  }, []);

  useEffect(() => {
    checkAuth();
  }, [checkAuth]);

  const login = useCallback(async (username, password) => {
    const { data } = await api.post("/token/", { username, password });
    sessionStorage.setItem("access_token", data.access);
    sessionStorage.setItem("refresh_token", data.refresh);
    setUser({ username });
  }, []);

  const logout = useCallback(() => {
    sessionStorage.removeItem("access_token");
    sessionStorage.removeItem("refresh_token");
    setUser(null);
  }, []);

  const register = useCallback(
    async (username, password) => {
      await api.post("/register/", { username, password });
      await login(username, password);
    },
    [login]
  );

  return (
    <AuthContext.Provider value={{ user, login, logout, register, loading }}>
      {!loading && children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
