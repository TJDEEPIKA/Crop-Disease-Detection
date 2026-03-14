import { useEffect, useMemo, useState } from 'react';
import { Circle, MapContainer, Marker, Popup, TileLayer } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import { getSpread, listReports, type Report, type SpreadCluster } from '../api';
import { Card, Container, H1, Pill, Sub, Button } from '../ui';
import { useAppState } from '../state';

function colorForRisk(level: string) {
  const l = (level || '').toUpperCase();
  if (l === 'HIGH') return '#e11d48';
  if (l === 'MEDIUM') return '#f59e0b';
  return '#059669';
}

export function MapPage() {
  const { lastDiagnosis } = useAppState();
  const [reports, setReports] = useState<Report[]>([]);
  const [clusters, setClusters] = useState<SpreadCluster[]>([]);
  const [loading, setLoading] = useState(false);
  const [filterLabel, setFilterLabel] = useState<string>('');

  const center = useMemo(() => {
    if (reports.length === 0) return { lat: 12.9716, lon: 77.5946 };
    const lat = reports.reduce((a, r) => a + r.lat, 0) / reports.length;
    const lon = reports.reduce((a, r) => a + r.lon, 0) / reports.length;
    return { lat, lon };
  }, [reports]);

  async function refresh() {
    setLoading(true);
    try {
      const label = filterLabel.trim() || undefined;
      const [r, s] = await Promise.all([listReports(600, label), getSpread({ epsKm: 15, minSamples: 3, withinDays: 14, label })]);
      setReports(r);
      setClusters(s.clusters || []);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    refresh().catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <Container>
      <div className="py-10">
        <H1>Disease Spread Prediction Map</H1>
        <Sub>
          Hotspots are computed using <span className="font-bold">DBSCAN clustering</span> over GPS reports. Each hotspot includes risk level, predicted spread radius, and expected spread time.
        </Sub>

        <div className="mt-4 flex flex-wrap gap-2">
          <Pill>GIS mapping (Leaflet)</Pill>
          <Pill>DBSCAN clustering</Pill>
          <Pill>FastAPI + SQLite</Pill>
        </div>

        <div className="mt-6 grid gap-4 lg:grid-cols-3">
          <div className="lg:col-span-1">
            <Card>
              <div className="text-sm font-extrabold">Filters</div>
              <div className="mt-3 grid gap-2 text-sm">
                <label className="grid gap-1">
                  <span className="font-semibold text-slate-700">Disease label (optional)</span>
                  <input
                    className="rounded-xl border border-black/10 bg-white px-3 py-2 outline-none focus:ring-2 focus:ring-emerald-600/20"
                    value={filterLabel}
                    onChange={(e) => setFilterLabel(e.target.value)}
                    placeholder={lastDiagnosis?.overall?.label || 'Tomato___Early_blight'}
                  />
                </label>
                <div className="flex flex-wrap gap-2 pt-1">
                  <Button onClick={refresh} disabled={loading}>
                    {loading ? 'Loading...' : 'Refresh'}
                  </Button>
                  <Button kind="ghost" onClick={() => setFilterLabel(lastDiagnosis?.overall?.label || '')} disabled={loading}>
                    Use last diagnosis
                  </Button>
                </div>
              </div>
            </Card>

            <div className="mt-4 grid gap-3">
              {clusters.slice(0, 6).map((c) => (
                <Card key={`${c.id}_${c.label}`}>
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="text-sm font-black">{c.label.replace(/___/g, ' - ').replace(/_/g, ' ')}</div>
                      <div className="mt-1 text-xs text-slate-700">{c.count} nearby reports</div>
                    </div>
                    <span
                      className="rounded-full px-3 py-1 text-xs font-black text-white"
                      style={{ backgroundColor: colorForRisk(c.risk_level) }}
                    >
                      {c.risk_level}
                    </span>
                  </div>
                  <div className="mt-3 grid grid-cols-2 gap-2 text-xs text-slate-700">
                    <div className="rounded-xl border border-black/10 bg-white px-3 py-2">
                      <div className="font-bold">Spread radius</div>
                      <div className="text-sm font-black">{c.spread_radius_km.toFixed(1)} km</div>
                    </div>
                    <div className="rounded-xl border border-black/10 bg-white px-3 py-2">
                      <div className="font-bold">Expected time</div>
                      <div className="text-sm font-black">{c.expected_spread_days} days</div>
                    </div>
                  </div>
                </Card>
              ))}
            </div>
          </div>

          <div className="lg:col-span-2">
            <Card>
              <div className="text-sm font-extrabold">Hotspot Map</div>
              <div className="mt-4 overflow-hidden rounded-2xl border border-black/10">
                <MapContainer center={[center.lat, center.lon]} zoom={6} style={{ height: 520, width: '100%' }}>
                  <TileLayer attribution="&copy; OpenStreetMap contributors" url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />

                  {clusters.map((c) => (
                    <Circle
                      key={`cluster_${c.id}_${c.label}`}
                      center={[c.center_lat, c.center_lon]}
                      radius={Math.max(500, c.spread_radius_km * 1000)}
                      pathOptions={{ color: colorForRisk(c.risk_level), fillColor: colorForRisk(c.risk_level), fillOpacity: 0.12 }}
                    />
                  ))}

                  {reports.slice(0, 200).map((r) => (
                    <Marker key={r.id} position={[r.lat, r.lon]}>
                      <Popup>
                        <div className="text-sm font-bold">{r.label.replace(/___/g, ' - ').replace(/_/g, ' ')}</div>
                        <div className="text-xs text-slate-700">Confidence: {Math.round(r.confidence * 100)}%</div>
                        {r.region ? <div className="text-xs text-slate-700">Region: {r.region}</div> : null}
                        <div className="text-xs text-slate-700">Crop: {r.crop}</div>
                        <div className="text-xs text-slate-500">{r.created_at}</div>
                      </Popup>
                    </Marker>
                  ))}
                </MapContainer>
              </div>
            </Card>
          </div>
        </div>
      </div>
    </Container>
  );
}
