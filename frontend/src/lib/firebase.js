import { initializeApp } from "firebase/app";
import { getAuth, GoogleAuthProvider } from "firebase/auth";

/**
 * VITE_AUTH_MODE=dev runs the app without a Firebase project: "Sign in"
 * creates a local session and no token is sent. It only works against a
 * backend started with AUTH_MODE=dev, which the backend refuses in
 * production, so this cannot open up a deployed API.
 */
export const DEV_AUTH = import.meta.env.VITE_AUTH_MODE === "dev";

const firebaseConfig = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN,
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID,
  storageBucket: import.meta.env.VITE_FIREBASE_STORAGE_BUCKET,
  messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID,
  appId: import.meta.env.VITE_FIREBASE_APP_ID,
};

export const auth = DEV_AUTH ? null : getAuth(initializeApp(firebaseConfig));
export const googleProvider = DEV_AUTH ? null : new GoogleAuthProvider();
