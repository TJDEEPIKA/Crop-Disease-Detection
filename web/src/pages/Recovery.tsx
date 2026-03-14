import { useMemo, useState } from 'react';
import { recovery, type RecoveryResponse } from '../api';
import { useAppState } from '../state';
import { Button, Card, Container, H1, Pill, Sub } from '../ui';

export function RecoveryPage() {
  const { lastDiagnosis } = useAppState();
  const [loading, setLoading] = useState(false);
  const [out, setOut] = useState<RecoveryResponse | null>(null);
  const [risk, setRisk] = useState<number>(50);

  const seed = useMemo(() => {
    const r = lastDiagnosis?.overall?.rich;
    return r
      ? {
          crop_type: r.crop_type,
          disease_name: r.disease_name,
          severity_level: r.severity.level,
        }
      : null;
  }, [lastDiagnosis]);

  async function run() {
    setLoading(true);
    try {
      if (!seed) throw new Error('Run a diagnosis first (or provide seed data).');
      const resp = await recovery({
        crop_type: seed.crop_type,
        disease_name: seed.disease_name,
        severity_level: seed.severity_level,
        weather_risk_pct: risk,
      });
      setOut(resp);
    } finally {
      setLoading(false);
    }
  }

  return (
    <Container>
      <div className="py-10">
        <H1>AI Crop Recovery Simulator</H1>
        <Sub>
          Predicts recovery probability and expected recovery time for different treatments. This is a demo engine designed to be replaced by a regression model trained on treatment outcome datasets.
        </Sub>
        <div className="mt-4 flex flex-wrap gap-2">
          <Pill>Predictive ML (heuristic baseline)</Pill>
          <Pill>Treatment options</Pill>
        </div>

        <div className="mt-6 grid gap-4 lg:grid-cols-2">
          <Card>
            <div className="text-sm font-extrabold">Inputs</div>
            <div className="mt-3 text-sm text-slate-700">
              Uses your last diagnosis: <span className="font-bold">{seed ? `${seed.crop_type} - ${seed.disease_name}` : 'none'}</span>
            </div>
            <div className="mt-4 grid gap-2 text-sm">
              <label className="grid gap-1">
                <span className="font-semibold text-slate-700">Weather risk (0-100)</span>
                <input
                  type="range"
                  min={0}
                  max={100}
                  value={risk}
                  onChange={(e) => setRisk(Number(e.target.value))}
                />
                <div className="text-xs text-slate-600">Current: {risk}%</div>
              </label>
              <div className="pt-2">
                <Button onClick={run} disabled={loading || !seed}>
                  {loading ? 'Simulating...' : 'Simulate Recovery'}
                </Button>
              </div>
            </div>
          </Card>

          <Card>
            <div className="text-sm font-extrabold">Results</div>
            {!out ? (
              <div className="mt-3 text-sm text-slate-700">Run simulation to see treatment outcomes.</div>
            ) : (
              <div className="mt-4 grid gap-3">
                {out.options.map((o) => (
                  <div key={o.treatment} className="rounded-2xl border border-black/10 bg-white px-4 py-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="text-sm font-black">{o.treatment}</div>
                      <div className="text-sm font-extrabold text-emerald-800">{Math.round(o.recovery_probability * 100)}%</div>
                    </div>
                    <div className="mt-1 text-xs text-slate-700">Expected recovery time: {o.recovery_time_days} days</div>
                    <div className="mt-2 text-xs text-slate-500">{o.notes}</div>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>
      </div>
    </Container>
  );
}
