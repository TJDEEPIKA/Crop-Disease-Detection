import { useLocation, useNavigate } from 'react-router-dom';
import { Button, Card, Container, H1, Pill, Sub } from '../ui';
import { useAuth } from '../auth/authContext';
import { useEffect, useMemo, useState } from 'react';
import { getBackendBaseUrl, setBackendBaseUrl } from '../auth/backend';

export function LoginPage() {
  const { googleEnabled, user, loginWithGoogle, loginWithPassword, registerWithPassword } = useAuth();
  const nav = useNavigate();
  const loc = useLocation();
  const from = ((loc.state as { from?: string } | null)?.from as string | undefined) || '/';
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [identifier, setIdentifier] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [password, setPassword] = useState('');
  const [password2, setPassword2] = useState('');
  const [busy, setBusy] = useState(false);

  const apiBase = useMemo(() => {
    return getBackendBaseUrl();
  }, []);
  const [apiBaseEdit, setApiBaseEdit] = useState(apiBase);
  const [apiStatus, setApiStatus] = useState<'checking' | 'ok' | 'fail'>('checking');
  const [apiErr, setApiErr] = useState<string>('');

  useEffect(() => {
    const url = getBackendBaseUrl();
    setApiStatus('checking');
    fetch(`${url}/health`)
      .then(async (r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        setApiStatus('ok');
        setApiErr('');
      })
      .catch((e) => {
        setApiStatus('fail');
        setApiErr(String((e as any)?.message || e));
      });
  }, []);

  async function go() {
    setBusy(true);
    try {
      await loginWithGoogle();
      nav(from);
    } finally {
      setBusy(false);
    }
  }

  async function submit() {
    const ident = identifier.trim();
    if (!ident) return alert('Enter email or phone number.');
    if ((password || '').trim().length < 6) return alert('Password must be at least 6 characters.');
    setBusy(true);
    try {
      if (mode === 'register') {
        if (password !== password2) return alert('Passwords do not match.');
        await registerWithPassword(ident, password, (displayName || 'User').trim());
      } else {
        await loginWithPassword(ident, password);
      }
      nav(from);
    } catch (e: any) {
      alert(String(e?.message || e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Container>
      <div className="py-12">
        <H1>Sign In</H1>
        <Sub>Login with email/phone.</Sub>

        <div className="mt-4 flex flex-wrap gap-2">
          <Pill>Email/Phone login</Pill>
          <Pill>Role-ready</Pill>
        </div>

        <div className="mt-8 max-w-xl">
          <Card>
            {user ? (
              <div className="text-sm text-slate-800">Signed in as {user.displayName}.</div>
            ) : (
              <div className="grid gap-5">
                <div>
                  <div className="flex items-center gap-2">
                    <button
                      className={`rounded-lg px-3 py-1 text-xs font-bold ${mode === 'login' ? 'bg-black/5' : 'hover:bg-black/5'}`}
                      onClick={() => setMode('login')}
                      type="button"
                    >
                      Login
                    </button>
                    <button
                      className={`rounded-lg px-3 py-1 text-xs font-bold ${mode === 'register' ? 'bg-black/5' : 'hover:bg-black/5'}`}
                      onClick={() => setMode('register')}
                      type="button"
                    >
                      Register
                    </button>
                  </div>

                  <div className="mt-4 grid gap-3">
                    {mode === 'register' ? (
                      <div>
                        <div className="text-xs font-bold text-slate-700">Full name</div>
                        <input
                          className="mt-1 w-full rounded-xl border border-black/10 bg-white px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-emerald-200"
                          value={displayName}
                          onChange={(e) => setDisplayName(e.target.value)}
                          placeholder="Your name"
                        />
                      </div>
                    ) : null}

                    <div>
                      <div className="text-xs font-bold text-slate-700">Email or phone</div>
                      <input
                        className="mt-1 w-full rounded-xl border border-black/10 bg-white px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-emerald-200"
                        value={identifier}
                        onChange={(e) => setIdentifier(e.target.value)}
                        placeholder="name@gmail.com or +91xxxxxxxxxx"
                        autoCapitalize="none"
                      />
                    </div>

                    <div>
                      <div className="text-xs font-bold text-slate-700">Password</div>
                      <input
                        className="mt-1 w-full rounded-xl border border-black/10 bg-white px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-emerald-200"
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                        placeholder="Minimum 6 characters"
                        type="password"
                      />
                    </div>

                    {mode === 'register' ? (
                      <div>
                        <div className="text-xs font-bold text-slate-700">Confirm password</div>
                        <input
                          className="mt-1 w-full rounded-xl border border-black/10 bg-white px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-emerald-200"
                          value={password2}
                          onChange={(e) => setPassword2(e.target.value)}
                          placeholder="Re-enter password"
                          type="password"
                        />
                      </div>
                    ) : null}

                    <div className="flex items-center gap-2">
                      <Button onClick={() => submit().catch(() => {})} disabled={busy}>
                        {mode === 'register' ? 'Create account' : 'Login'}
                      </Button>
                      <div className="text-xs text-slate-600">
                        Backend: <span className="font-mono">{getBackendBaseUrl()}</span>
                      </div>
                    </div>
                    <div className="text-xs text-slate-600">
                      Status:{' '}
                      {apiStatus === 'ok' ? (
                        <span className="font-bold text-emerald-700">OK</span>
                      ) : apiStatus === 'fail' ? (
                        <span className="font-bold text-rose-700">UNREACHABLE ({apiErr})</span>
                      ) : (
                        <span className="font-bold">checking...</span>
                      )}
                    </div>

                    <div className="rounded-xl border border-black/10 bg-white/60 p-3">
                      <div className="text-xs font-bold text-slate-700">API base URL</div>
                      <div className="mt-2 flex flex-col gap-2 sm:flex-row sm:items-center">
                        <input
                          className="w-full flex-1 rounded-xl border border-black/10 bg-white px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-emerald-200"
                          value={apiBaseEdit}
                          onChange={(e) => setApiBaseEdit(e.target.value)}
                          placeholder="http://localhost:8000"
                        />
                        <Button
                          kind="ghost"
                          disabled={busy}
                          onClick={() => {
                            try {
                              setBackendBaseUrl(apiBaseEdit);
                              location.reload();
                            } catch (e: any) {
                              alert(String(e?.message || e));
                            }
                          }}
                        >
                          Save
                        </Button>
                      </div>
                      <div className="mt-2 text-xs text-slate-600">
                        If the backend runs on another PC or port, set it here (example: <span className="font-mono">http://192.168.1.10:8000</span>).
                      </div>
                    </div>
                  </div>
                </div>

                <div className="border-t border-black/10 pt-4">
                  {!googleEnabled ? (
                    <div className="text-sm text-slate-800">
                       <span className="font-mono">web/.env</span> (see{' '}
                      <span className="font-mono">web/.env.example</span>) and restart <span className="font-mono">npm run dev</span>.
                    </div>
                  ) : (
                    <div className="grid gap-3">
                      <Button onClick={() => go().catch((e) => alert(String(e?.message || e)))} disabled={busy}>
                        Continue with Google
                      </Button>
                      <div className="text-xs text-slate-600">
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}
          </Card>
        </div>
      </div>
    </Container>
  );
}
