import React, { createContext, useContext, useEffect, useMemo, useState } from 'react';
import { GoogleAuthProvider, onAuthStateChanged, signInWithPopup, signOut, type User } from 'firebase/auth';
import { firebaseAuth, hasFirebaseConfig } from './firebase';
import { backendLogin, backendRegister, loadBackendSession, saveBackendSession, type BackendAuthResponse } from './backend';

type AuthState = {
  ready: boolean;
  googleEnabled: boolean;
  user: { source: 'firebase'; firebase: User; identifier: string; displayName: string } | { source: 'backend'; backend: BackendAuthResponse['user']; token: string; identifier: string; displayName: string } | null;
  loginWithGoogle: () => Promise<void>;
  loginWithPassword: (identifier: string, password: string) => Promise<void>;
  registerWithPassword: (identifier: string, password: string, displayName: string) => Promise<void>;
  logout: () => Promise<void>;
};

const Ctx = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const googleEnabled = hasFirebaseConfig();
  const [ready, setReady] = useState(false);
  const [user, setUser] = useState<AuthState['user']>(null);

  useEffect(() => {
    // Always try to restore backend session (works even without Firebase).
    const s = loadBackendSession();
    if (s) {
      setUser({
        source: 'backend',
        backend: s.user,
        token: s.token,
        identifier: s.user.identifier,
        displayName: s.user.display_name || s.user.identifier,
      });
    }

    if (!googleEnabled) {
      setReady(true);
      return;
    }

    const auth = firebaseAuth();
    const unsub = onAuthStateChanged(auth, (u) => {
      if (u) {
        setUser({
          source: 'firebase',
          firebase: u,
          identifier: u.email || u.uid,
          displayName: u.displayName || u.email || 'User',
        });
      } else {
        // Keep backend user if present.
        setUser((prev) => (prev?.source === 'backend' ? prev : null));
      }
      setReady(true);
    });
    return () => unsub();
  }, [googleEnabled]);

  const value = useMemo<AuthState>(
    () => ({
      ready,
      googleEnabled,
      user,
      loginWithGoogle: async () => {
        if (!googleEnabled) throw new Error('Firebase config missing. Set env vars in web/.env then restart dev server.');
        const auth = firebaseAuth();
        const provider = new GoogleAuthProvider();
        await signInWithPopup(auth, provider);
      },
      loginWithPassword: async (identifier: string, password: string) => {
        const s = await backendLogin({ identifier, password });
        saveBackendSession(s);
        setUser({
          source: 'backend',
          backend: s.user,
          token: s.token,
          identifier: s.user.identifier,
          displayName: s.user.display_name || s.user.identifier,
        });
      },
      registerWithPassword: async (identifier: string, password: string, displayName: string) => {
        const s = await backendRegister({ identifier, password, display_name: displayName });
        saveBackendSession(s);
        setUser({
          source: 'backend',
          backend: s.user,
          token: s.token,
          identifier: s.user.identifier,
          displayName: s.user.display_name || s.user.identifier,
        });
      },
      logout: async () => {
        saveBackendSession(null);
        setUser(null);
        if (googleEnabled) {
          try {
            await signOut(firebaseAuth());
          } catch {
            // ignore
          }
        }
      },
    }),
    [ready, googleEnabled, user]
  );

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAuth(): AuthState {
  const v = useContext(Ctx);
  if (!v) throw new Error('AuthProvider missing');
  return v;
}
