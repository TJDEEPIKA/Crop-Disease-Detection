import { NavLink, Route, Routes } from 'react-router-dom';
import { Dashboard } from './pages/Dashboard';
import { Diagnose } from './pages/Diagnose';
import { MapPage } from './pages/Map';
import { RecoveryPage } from './pages/Recovery';
import { ChatPage } from './pages/Chat';
import { Container, Shell } from './ui';
import { LoginPage } from './pages/Login';
import { RequireAuth } from './auth/RequireAuth';
import { useAuth } from './auth/authContext';

function Nav() {
  const { user, logout } = useAuth();
  const link =
    'rounded-xl px-3 py-2 text-sm font-extrabold text-slate-700 transition hover:bg-black/[0.04]';
  const active = 'bg-black/[0.06] text-slate-900';
  return (
    <div className="sticky top-0 z-20 border-b border-black/10 bg-white/60 backdrop-blur">
      <Container>
        <div className="flex items-center justify-between py-3">
          <NavLink to="/" className="text-sm font-black tracking-tight text-slate-900">
            AgriSense
          </NavLink>
          <div className="flex flex-wrap items-center gap-1">
            <NavLink to="/diagnose" className={({ isActive }) => `${link} ${isActive ? active : ''}`}>
              Diagnose
            </NavLink>
            <NavLink to="/map" className={({ isActive }) => `${link} ${isActive ? active : ''}`}>
              Spread Map
            </NavLink>
            <NavLink to="/recovery" className={({ isActive }) => `${link} ${isActive ? active : ''}`}>
              Recovery
            </NavLink>
            <NavLink to="/chat" className={({ isActive }) => `${link} ${isActive ? active : ''}`}>
              Crop Doctor
            </NavLink>
            <div className="ml-2 hidden items-center gap-2 md:flex">
              <div className="text-xs font-bold text-slate-600">{user ? user.identifier : ''}</div>
              {user ? (
                <button
                  className="rounded-xl border border-black/10 bg-white px-3 py-2 text-xs font-extrabold text-slate-700 hover:bg-black/[0.03]"
                  onClick={() => logout().catch(() => {})}
                >
                  Sign out
                </button>
              ) : (
                <NavLink to="/login" className={({ isActive }) => `${link} ${isActive ? active : ''}`}>
                  Sign in
                </NavLink>
              )}
            </div>
          </div>
        </div>
      </Container>
    </div>
  );
}

export default function App() {
  return (
    <Shell>
      <Nav />
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/login" element={<LoginPage />} />
        <Route
          path="/diagnose"
          element={
            <RequireAuth>
              <Diagnose />
            </RequireAuth>
          }
        />
        <Route
          path="/map"
          element={
            <RequireAuth>
              <MapPage />
            </RequireAuth>
          }
        />
        <Route
          path="/recovery"
          element={
            <RequireAuth>
              <RecoveryPage />
            </RequireAuth>
          }
        />
        <Route
          path="/chat"
          element={
            <RequireAuth>
              <ChatPage />
            </RequireAuth>
          }
        />
      </Routes>
      <footer className="border-t border-black/10 bg-white/50 py-6">
        <Container>
          <div className="text-xs text-slate-600">
            Disclaimer: This tool is for demo/decision support only. Always consult local agricultural experts before applying treatments.
          </div>
        </Container>
      </footer>
    </Shell>
  );
}
