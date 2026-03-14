export type PredictRich = {
  crop_type: string;
  disease_name: string;
  confidence: number;
  severity: { score: number; level: 'None' | 'Low' | 'Medium' | 'High' };
  symptoms: string[];
  causes: string[];
  treatment_recommendations: string[];
  prevention_methods: string[];
};

export type MultiDiagnoseResponse = {
  per_part: Record<
    string,
    {
      label: string;
      confidence: number;
      rich: PredictRich;
    }
  >;
  overall: {
    label: string;
    confidence: number;
    health_score: number;
    disease_stage: 'Early' | 'Mid' | 'Late';
    rich: PredictRich;
  };
  fusion: { method: string; parts_used: string[] };
};

export type Report = {
  id: number;
  created_at: string;
  lat: number;
  lon: number;
  region?: string | null;
  crop: string;
  label: string;
  confidence: number;
};

export type SpreadCluster = {
  id: number;
  label: string;
  count: number;
  center_lat: number;
  center_lon: number;
  spread_radius_km: number;
  risk_level: 'LOW' | 'MEDIUM' | 'HIGH';
  expected_spread_days: number;
};

export type SpreadResponse = {
  clusters: SpreadCluster[];
  noise: Report[];
  params: Record<string, unknown>;
};

export type RecoveryResponse = {
  crop_type: string;
  disease_name: string;
  severity_level: string;
  weather_risk_pct: number | null;
  options: Array<{
    treatment: string;
    recovery_probability: number;
    recovery_time_days: number;
    notes: string;
  }>;
};

export type ChatResponse = {
  provider: 'openai' | 'fallback';
  reply: string;
  error?: string;
};

const BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

async function j<T>(res: Response): Promise<T> {
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  return (await res.json()) as T;
}

export async function multiDiagnose(files: {
  leaf?: File | null;
  stem?: File | null;
  fruit?: File | null;
  whole?: File | null;
}): Promise<MultiDiagnoseResponse> {
  const form = new FormData();
  if (files.leaf) form.append('leaf', files.leaf);
  if (files.stem) form.append('stem', files.stem);
  if (files.fruit) form.append('fruit', files.fruit);
  if (files.whole) form.append('whole', files.whole);
  const res = await fetch(`${BASE}/multi_diagnose`, { method: 'POST', body: form });
  return await j<MultiDiagnoseResponse>(res);
}

export async function listReports(limit = 500, label?: string): Promise<Report[]> {
  const qs = new URLSearchParams({ limit: String(limit) });
  if (label) qs.set('label', label);
  return await j<Report[]>(await fetch(`${BASE}/reports?${qs.toString()}`));
}

export async function addReport(payload: {
  lat: number;
  lon: number;
  region?: string;
  crop: string;
  label: string;
  confidence: number;
}): Promise<{ id: number }> {
  return await j<{ id: number }>(
    await fetch(`${BASE}/reports`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    })
  );
}

export async function getSpread(params?: {
  epsKm?: number;
  minSamples?: number;
  withinDays?: number;
  label?: string;
}): Promise<SpreadResponse> {
  const qs = new URLSearchParams();
  if (params?.epsKm != null) qs.set('eps_km', String(params.epsKm));
  if (params?.minSamples != null) qs.set('min_samples', String(params.minSamples));
  if (params?.withinDays != null) qs.set('within_days', String(params.withinDays));
  if (params?.label) qs.set('label', params.label);
  const url = `${BASE}/spread${qs.toString() ? `?${qs.toString()}` : ''}`;
  return await j<SpreadResponse>(await fetch(url));
}

export async function recovery(payload: {
  crop_type: string;
  disease_name: string;
  severity_level: string;
  weather_risk_pct?: number;
}): Promise<RecoveryResponse> {
  return await j<RecoveryResponse>(
    await fetch(`${BASE}/recovery`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    })
  );
}

export async function chat(payload: {
  message: string;
  diagnosis?: unknown;
  weather?: unknown;
}): Promise<ChatResponse> {
  return await j<ChatResponse>(
    await fetch(`${BASE}/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    })
  );
}
