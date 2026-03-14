import { initializeApp, type FirebaseApp } from 'firebase/app';
import { getAuth } from 'firebase/auth';

function env(name: string): string | undefined {
  const v = (import.meta.env as Record<string, string | undefined>)[name];
  return typeof v === 'string' && v.trim() ? v : undefined;
}

export function hasFirebaseConfig(): boolean {
  return !!(env('VITE_FIREBASE_API_KEY') && env('VITE_FIREBASE_AUTH_DOMAIN') && env('VITE_FIREBASE_PROJECT_ID') && env('VITE_FIREBASE_APP_ID'));
}

let app: FirebaseApp | null = null;

export function firebaseApp(): FirebaseApp {
  if (app) return app;
  app = initializeApp({
    apiKey: env('VITE_FIREBASE_API_KEY'),
    authDomain: env('VITE_FIREBASE_AUTH_DOMAIN'),
    projectId: env('VITE_FIREBASE_PROJECT_ID'),
    appId: env('VITE_FIREBASE_APP_ID'),
    storageBucket: env('VITE_FIREBASE_STORAGE_BUCKET'),
    messagingSenderId: env('VITE_FIREBASE_MESSAGING_SENDER_ID'),
  });
  return app;
}

export function firebaseAuth() {
  return getAuth(firebaseApp());
}
