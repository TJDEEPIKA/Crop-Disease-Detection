import { useMemo, useState } from 'react';
import { addReport, multiDiagnose } from '../api';
import { useAppState } from '../state';
import { Button, Card, Container, H1, Pill, Sub } from '../ui';

function errMsg(e: unknown) {
  if (e instanceof Error) return e.message;
  // GeolocationPositionError is not always an Error instance.
  if (e && typeof e === 'object') {
    const anyE = e as any;
    const msg = anyE.message ? String(anyE.message) : '';
    const code = anyE.code != null ? `code=${String(anyE.code)}` : '';
    const name = anyE.name ? String(anyE.name) : '';
    const out = [name, msg, code].filter(Boolean).join(' ');
    if (out) return out;
  }
  return String(e);
}

async function getBrowserPosition(): Promise<GeolocationPosition> {
  if (!('geolocation' in navigator)) {
    throw new Error('Geolocation not supported in this browser.');
  }
  try {
    return await new Promise<GeolocationPosition>((resolve, reject) =>
      navigator.geolocation.getCurrentPosition(resolve, reject, {
        enableHighAccuracy: false,
        timeout: 6000,
        maximumAge: 10 * 60 * 1000,
      })
    );
  } catch {
    // try again
  }
  return await new Promise<GeolocationPosition>((resolve, reject) =>
    navigator.geolocation.getCurrentPosition(resolve, reject, {
      enableHighAccuracy: true,
      timeout: 30000,
      maximumAge: 0,
    })
  );
}

function riskBadge(level: string) {
  const l = (level || '').toUpperCase();
  const cls =
    l === 'HIGH'
      ? 'bg-rose-600 text-white'
      : l === 'MEDIUM'
        ? 'bg-amber-500 text-white'
        : l === 'LOW'
          ? 'bg-emerald-600 text-white'
          : 'bg-slate-700 text-white';
  return <span className={`inline-flex rounded-full px-3 py-1 text-xs font-bold ${cls}`}>{l}</span>;
}

export function Diagnose() {
  const { lastDiagnosis, setLastDiagnosis } = useAppState();
  const [leaf, setLeaf] = useState<File | null>(null);
  const [stem, setStem] = useState<File | null>(null);
  const [fruit, setFruit] = useState<File | null>(null);
  const [whole, setWhole] = useState<File | null>(null);
  const [region, setRegion] = useState('');
  const [crop, setCrop] = useState('');
  const [manualLat, setManualLat] = useState('');
  const [manualLon, setManualLon] = useState('');
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const canRun = useMemo(() => !!(leaf || stem || fruit || whole) && !loading, [leaf, stem, fruit, whole, loading]);

  async function run() {
    setErr(null);
    setLoading(true);
    try {
      const out = await multiDiagnose({ leaf, stem, fruit, whole });
      setLastDiagnosis(out);
      setCrop(out.overall.rich.crop_type);
    } catch (e: unknown) {
      setErr(errMsg(e));
    } finally {
      setLoading(false);
    }
  }

  async function report() {
    if (!lastDiagnosis) return;
    setErr(null);
    setLoading(true);
    try {
      let lat: number | null = null;
      let lon: number | null = null;

      const mlat = Number(manualLat);
      const mlon = Number(manualLon);
      if (Number.isFinite(mlat) && Number.isFinite(mlon) && Math.abs(mlat) <= 90 && Math.abs(mlon) <= 180) {
        lat = mlat;
        lon = mlon;
      } else {
        const pos = await getBrowserPosition();
        lat = pos.coords.latitude;
        lon = pos.coords.longitude;
      }
      await addReport({
        lat: lat!,
        lon: lon!,
        region: region.trim() || undefined,
        crop: crop.trim() || lastDiagnosis.overall.rich.crop_type,
        label: lastDiagnosis.overall.label,
        confidence: lastDiagnosis.overall.confidence,
      });
      alert('Report submitted. Open the Spread Map to view hotspots.');
    } catch (e: unknown) {
      setErr(
        `${errMsg(e)}\n\nTips:\n- On Windows: Settings > Privacy & security > Location ON.\n- Turn OFF VPN.\n- Try on a phone browser.\n- If it still times out, enter manual latitude/longitude below (for demo).`
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <Container>
      <div className="py-10">
        <div className="flex items-start justify-between gap-4">
          <div>
            <H1>Multi-Image Plant Health Diagnosis</H1>
            <Sub>
              Upload up to 4 plant-part images. The backend runs a CNN on each part, extracts features, fuses embeddings, and generates an overall report.
            </Sub>
            <div className="mt-4 flex flex-wrap gap-2">
              <Pill>Leaf</Pill>
              <Pill>Stem</Pill>
              <Pill>Fruit</Pill>
              <Pill>Whole Plant</Pill>
            </div>
          </div>
        </div>

        {err ? (
          <div className="mt-6 rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">{err}</div>
        ) : null}

        <div className="mt-6 grid gap-4 lg:grid-cols-2">
          <Card>
            <div className="text-sm font-extrabold">Upload images</div>
            <div className="mt-4 grid gap-3">
              <label className="grid gap-1 text-sm">
                <span className="font-semibold text-slate-700">Leaf image</span>
                <input type="file" accept="image/*" onChange={(e) => setLeaf(e.target.files?.[0] || null)} />
              </label>
              <label className="grid gap-1 text-sm">
                <span className="font-semibold text-slate-700">Stem image</span>
                <input type="file" accept="image/*" onChange={(e) => setStem(e.target.files?.[0] || null)} />
              </label>
              <label className="grid gap-1 text-sm">
                <span className="font-semibold text-slate-700">Fruit image</span>
                <input type="file" accept="image/*" onChange={(e) => setFruit(e.target.files?.[0] || null)} />
              </label>
              <label className="grid gap-1 text-sm">
                <span className="font-semibold text-slate-700">Whole plant image</span>
                <input type="file" accept="image/*" onChange={(e) => setWhole(e.target.files?.[0] || null)} />
              </label>
            </div>

            <div className="mt-5 flex flex-wrap gap-2">
              <Button onClick={run} disabled={!canRun}>
                {loading ? 'Running...' : 'Run Diagnosis'}
              </Button>
              <Button kind="ghost" onClick={() => setLastDiagnosis(null)} disabled={loading}>
                Clear
              </Button>
            </div>
          </Card>

          <Card>
            <div className="text-sm font-extrabold">Overall report</div>
            {!lastDiagnosis ? (
              <div className="mt-3 text-sm text-slate-700">Run diagnosis to generate the plant health report.</div>
            ) : (
              <div className="mt-4 grid gap-3">
                <div className="flex flex-wrap items-center gap-3">
                  <div className="text-lg font-black">
                    {lastDiagnosis.overall.rich.crop_type} · {lastDiagnosis.overall.rich.disease_name}
                  </div>
                  {riskBadge(lastDiagnosis.overall.rich.severity.level)}
                </div>
                <div className="grid grid-cols-2 gap-2 text-sm">
                  <div className="rounded-xl border border-black/10 bg-white px-3 py-2">
                    <div className="text-xs font-bold text-slate-600">Confidence</div>
                    <div className="text-base font-extrabold">{Math.round(lastDiagnosis.overall.confidence * 100)}%</div>
                  </div>
                  <div className="rounded-xl border border-black/10 bg-white px-3 py-2">
                    <div className="text-xs font-bold text-slate-600">Health score</div>
                    <div className="text-base font-extrabold">{lastDiagnosis.overall.health_score}/100</div>
                  </div>
                </div>
                <div className="rounded-xl border border-black/10 bg-white px-3 py-2 text-sm">
                  <div className="text-xs font-bold text-slate-600">Disease stage</div>
                  <div className="font-extrabold">{lastDiagnosis.overall.disease_stage}</div>
                </div>

                <div className="grid gap-2 text-sm">
                  <div className="font-extrabold">Symptoms</div>
                  <ul className="list-disc pl-5 text-slate-700">
                    {lastDiagnosis.overall.rich.symptoms.map((s, i) => (
                      <li key={`sym_${i}`}>{s}</li>
                    ))}
                  </ul>
                  <div className="font-extrabold">Causes</div>
                  <ul className="list-disc pl-5 text-slate-700">
                    {lastDiagnosis.overall.rich.causes.map((s, i) => (
                      <li key={`cause_${i}`}>{s}</li>
                    ))}
                  </ul>
                </div>
              </div>
            )}
          </Card>
        </div>

        {lastDiagnosis ? (
          <div className="mt-6 grid gap-4 lg:grid-cols-2">
            <Card>
              <div className="text-sm font-extrabold">Per-part predictions</div>
              <div className="mt-4 grid gap-3">
                {Object.entries(lastDiagnosis.per_part).map(([part, v]) => (
                  <div key={part} className="rounded-xl border border-black/10 bg-white px-3 py-3">
                    <div className="flex items-center justify-between gap-2">
                      <div className="text-sm font-black capitalize">{part}</div>
                      <div className="text-xs font-bold text-slate-600">{Math.round(v.confidence * 100)}%</div>
                    </div>
                    <div className="mt-1 text-sm text-slate-800">{v.rich.crop_type + ' · ' + v.rich.disease_name}</div>
                  </div>
                ))}
              </div>
            </Card>

            <Card>
              <div className="text-sm font-extrabold">Report outbreak (community)</div>
              <div className="mt-3 text-sm text-slate-700">
                Stores disease type + GPS location + timestamp in the database. Used for hotspot clustering and heatmap.
              </div>
              <div className="mt-4 grid gap-3">
                <div className="grid grid-cols-2 gap-2">
                  <label className="grid gap-1 text-sm">
                    <span className="font-semibold text-slate-700">Latitude (optional)</span>
                    <input
                      className="rounded-xl border border-black/10 bg-white px-3 py-2 outline-none focus:ring-2 focus:ring-emerald-600/20"
                      value={manualLat}
                      onChange={(e) => setManualLat(e.target.value)}
                      placeholder="12.9716"
                      inputMode="decimal"
                    />
                  </label>
                  <label className="grid gap-1 text-sm">
                    <span className="font-semibold text-slate-700">Longitude (optional)</span>
                    <input
                      className="rounded-xl border border-black/10 bg-white px-3 py-2 outline-none focus:ring-2 focus:ring-emerald-600/20"
                      value={manualLon}
                      onChange={(e) => setManualLon(e.target.value)}
                      placeholder="77.5946"
                      inputMode="decimal"
                    />
                  </label>
                </div>
                <label className="grid gap-1 text-sm">
                  <span className="font-semibold text-slate-700">Crop type (optional override)</span>
                  <input
                    className="rounded-xl border border-black/10 bg-white px-3 py-2 outline-none focus:ring-2 focus:ring-emerald-600/20"
                    value={crop}
                    onChange={(e) => setCrop(e.target.value)}
                    placeholder={lastDiagnosis.overall.rich.crop_type}
                  />
                </label>
                <label className="grid gap-1 text-sm">
                  <span className="font-semibold text-slate-700">Region (optional, e.g. Kerala)</span>
                  <input
                    className="rounded-xl border border-black/10 bg-white px-3 py-2 outline-none focus:ring-2 focus:ring-emerald-600/20"
                    value={region}
                    onChange={(e) => setRegion(e.target.value)}
                    placeholder="Kerala"
                  />
                </label>
                <div className="flex flex-wrap gap-2">
                  <Button onClick={report} disabled={loading}>
                    {loading ? 'Submitting...' : 'Submit Report (uses GPS)'}
                  </Button>
                </div>
                <div className="text-xs text-slate-600">
                  If GPS fails, you can enter coordinates manually (for demo). Disclaimer: Always consult local agricultural experts before applying treatments.
                </div>
              </div>
            </Card>
          </div>
        ) : null}
      </div>
    </Container>
  );
}
