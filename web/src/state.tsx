import React, { createContext, useContext, useMemo, useState } from 'react';
import type { MultiDiagnoseResponse } from './api';

type AppState = {
  lastDiagnosis: MultiDiagnoseResponse | null;
  setLastDiagnosis: (d: MultiDiagnoseResponse | null) => void;
};

const Ctx = createContext<AppState | null>(null);

export function AppStateProvider({ children }: { children: React.ReactNode }) {
  const [lastDiagnosis, setLastDiagnosis] = useState<MultiDiagnoseResponse | null>(null);
  const value = useMemo(() => ({ lastDiagnosis, setLastDiagnosis }), [lastDiagnosis]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAppState(): AppState {
  const v = useContext(Ctx);
  if (!v) throw new Error('AppStateProvider missing');
  return v;
}

