import { createContext, useContext, useEffect, useState } from "react";
import { signInWithPopup, signOut, onAuthStateChanged } from "firebase/auth";

import { auth, DEV_AUTH, googleProvider } from "../lib/firebase";

const AuthContext = createContext();

const DEV_USER = { uid: "local-dev-user", displayName: "Local Developer", email: "dev mode (no Firebase)" };
const DEV_SESSION_KEY = "research-compass-dev-signed-in";

export function AuthProvider({ children }) {
  const [currentUser, setCurrentUser] = useState(() =>
    DEV_AUTH && sessionStorage.getItem(DEV_SESSION_KEY) ? DEV_USER : null
  );
  const [loading, setLoading] = useState(!DEV_AUTH);

  async function login() {
    if (DEV_AUTH) {
      sessionStorage.setItem(DEV_SESSION_KEY, "1");
      setCurrentUser(DEV_USER);
      return;
    }
    await signInWithPopup(auth, googleProvider);
  }

  async function logout() {
    if (DEV_AUTH) {
      sessionStorage.removeItem(DEV_SESSION_KEY);
      setCurrentUser(null);
      return;
    }
    await signOut(auth);
  }

  useEffect(() => {
    if (DEV_AUTH) return undefined;
    return onAuthStateChanged(auth, (user) => {
      setCurrentUser(user);
      setLoading(false);
    });
  }, []);

  return (
    <AuthContext.Provider value={{ currentUser, login, logout }}>
      {!loading && children}
    </AuthContext.Provider>
  );
}

// Hook lives next to its context provider by design.
// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  return useContext(AuthContext);
}
