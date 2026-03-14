import { Link } from 'react-router-dom';
import { Card, Container, H1, Pill, Sub } from '../ui';
import { useAuth } from '../auth/authContext';

export function Dashboard() {
  const { user } = useAuth();
  return (
    <Container>
      <div className="py-10">
        <H1>Crop Disease Detection</H1>
        <Sub>
          Smart agricultural decision-support: multi-image diagnosis, hotspot spread map (DBSCAN), recovery simulator, and a crop doctor chat assistant.
        </Sub>
        <div className="mt-5 flex flex-wrap gap-2">
          <Pill>EfficientNet CNN</Pill>
          <Pill>Multi-image feature fusion</Pill>
          <Pill>DBSCAN hotspots</Pill>
          <Pill>FastAPI backend</Pill>
        </div>

        <div className="mt-8 grid gap-4 md:grid-cols-2">
          <Link to={user ? "/diagnose" : "/login"} className="block">
            <Card>
              <div className="text-lg font-extrabold">Multi-Image Plant Health Diagnosis</div>
              <div className="mt-2 text-sm text-slate-700">
                Upload leaf, stem, fruit, and whole-plant images. See per-part predictions plus an overall health score and disease stage.
              </div>
            </Card>
          </Link>
          <Link to={user ? "/map" : "/login"} className="block">
            <Card>
              <div className="text-lg font-extrabold">Disease Spread Prediction Map</div>
              <div className="mt-2 text-sm text-slate-700">
                Aggregates community reports and clusters outbreaks using DBSCAN. Shows hotspots with predicted spread radius and expected spread time.
              </div>
            </Card>
          </Link>
          <Link to={user ? "/recovery" : "/login"} className="block">
            <Card>
              <div className="text-lg font-extrabold">AI Crop Recovery Simulator</div>
              <div className="mt-2 text-sm text-slate-700">
                Compare treatment options with predicted recovery probability and recovery time (demo engine, designed to be swapped with real datasets).
              </div>
            </Card>
          </Link>
          <Link to={user ? "/chat" : "/login"} className="block">
            <Card>
              <div className="text-lg font-extrabold">AI Crop Doctor Chat</div>
              <div className="mt-2 text-sm text-slate-700">
                Ask questions using your last diagnosis as context. Uses OpenAI if configured, otherwise falls back to the local knowledge base.
              </div>
            </Card>
          </Link>
        </div>
      </div>
    </Container>
  );
}
