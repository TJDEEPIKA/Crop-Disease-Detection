import { useMemo, useState } from 'react';
import { chat } from '../api';
import { useAppState } from '../state';
import { Button, Card, Container, H1, Pill, Sub } from '../ui';

type Msg = { role: 'user' | 'assistant'; text: string };

function errMsg(e: unknown) {
  return e instanceof Error ? e.message : String(e);
}

export function ChatPage() {
  const { lastDiagnosis } = useAppState();
  const [messages, setMessages] = useState<Msg[]>([
    {
      role: 'assistant',
      text:
        'Ask me about symptoms, causes, prevention, and what to do next. If you ran diagnosis, I will use it as context.',
    },
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [useContext, setUseContext] = useState(true);

  const ctx = useMemo(() => {
    if (!useContext) return null;
    const r = lastDiagnosis?.overall?.rich;
    if (!r) return null;
    return {
      crop_type: r.crop_type,
      disease_name: r.disease_name,
      confidence: lastDiagnosis?.overall?.confidence,
      severity: r.severity,
    };
  }, [lastDiagnosis, useContext]);

  async function send() {
    const text = input.trim();
    if (!text) return;
    setInput('');
    setMessages((m) => [...m, { role: 'user', text }]);
    setLoading(true);
    try {
      const resp = await chat({ message: text, diagnosis: ctx || undefined });
      const extra = resp.provider === 'fallback' && resp.error ? `\n\n(LLM unavailable: ${resp.error})` : '';
      setMessages((m) => [...m, { role: 'assistant', text: resp.reply + extra }]);
    } catch (e: unknown) {
      setMessages((m) => [...m, { role: 'assistant', text: `Error: ${errMsg(e)}` }]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <Container>
      <div className="py-10">
        <H1>AI Crop Doctor Chat</H1>
        <Sub>
          Context-aware assistant. Uses OpenAI Responses API if `OPENAI_API_KEY` is set on the server, otherwise uses a local knowledge-base fallback.
        </Sub>
        <div className="mt-4 flex flex-wrap gap-2">
          <Pill>LLM (optional)</Pill>
          <Pill>Knowledge base fallback</Pill>
          <Pill>FastAPI</Pill>
        </div>

        <div className="mt-6 grid gap-4 lg:grid-cols-3">
          <div className="lg:col-span-2">
            <Card>
              <div className="flex items-center justify-between gap-3">
                <div className="text-sm font-extrabold">Conversation</div>
                <label className="flex items-center gap-2 text-xs font-bold text-slate-700">
                  <input type="checkbox" checked={useContext} onChange={(e) => setUseContext(e.target.checked)} />
                  Use last diagnosis context
                </label>
              </div>
              <div className="mt-4 max-h-[420px] space-y-3 overflow-auto rounded-2xl border border-black/10 bg-white px-4 py-4">
                {messages.map((m, i) => (
                  <div
                    key={i}
                    className={
                      m.role === 'user'
                        ? 'ml-auto w-fit max-w-[92%] rounded-2xl bg-emerald-700 px-4 py-2 text-sm font-semibold text-white'
                        : 'mr-auto w-fit max-w-[92%] rounded-2xl bg-black/[0.04] px-4 py-2 text-sm text-slate-800'
                    }
                  >
                    {m.text}
                  </div>
                ))}
              </div>
              <div className="mt-4 flex gap-2">
                <input
                  className="flex-1 rounded-xl border border-black/10 bg-white px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-emerald-600/20"
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  placeholder="Ask a question..."
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') send().catch(() => {});
                  }}
                />
                <Button onClick={() => send().catch(() => {})} disabled={loading}>
                  {loading ? '...' : 'Send'}
                </Button>
              </div>
              <div className="mt-3 text-xs text-slate-600">
                Disclaimer: for exact pesticide/fertilizer dosing, consult local agricultural experts and product labels.
              </div>
            </Card>
          </div>

          <div className="lg:col-span-1">
            <Card>
              <div className="text-sm font-extrabold">Context</div>
              <div className="mt-3 text-sm text-slate-700">
                {ctx ? (
                  <>
                    <div className="font-bold">{ctx.crop_type + ' - ' + ctx.disease_name}</div>
                    <div className="mt-1 text-xs text-slate-600">Severity: {ctx.severity.level}</div>
                  </>
                ) : (
                  <>Run a diagnosis first to attach crop/disease context.</>
                )}
              </div>
            </Card>
          </div>
        </div>
      </div>
    </Container>
  );
}
