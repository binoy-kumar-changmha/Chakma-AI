import { useEffect, useState } from 'react';
import { RefreshCw, Search, X } from 'lucide-react';
import { API_BASE } from '../lib/format';

export default function ToolsModal({
  activeTool,
  onClose,
  settings,
  onUpdateSettings,
}) {
  const [convInput, setConvInput] = useState('');
  const [convResult, setConvResult] = useState({
    detected_script: '—',
    chakma: '—',
    bangla: '—',
    roman: '—',
  });

  const [dsQuery, setDsQuery] = useState('');
  const [dsRows, setDsRows] = useState([]);
  const [dsLoading, setDsLoading] = useState(false);

  const [ollamaStatus, setOllamaStatus] = useState({
    state: 'idle',
    text: 'Checking local Ollama...',
  });

  useEffect(() => {
    if (!activeTool) return undefined;
    const onKeyDown = (e) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [activeTool, onClose]);

  useEffect(() => {
    if (activeTool === 'dataset' && dsRows.length === 0) {
      fetchDataset('');
    }
    if (activeTool === 'settings') {
      checkOllamaStatus(settings.ollama_url);
    }
  }, [activeTool]);

  async function handleConvert(value) {
    setConvInput(value);
    if (!value.trim()) {
      setConvResult({ detected_script: '—', chakma: '—', bangla: '—', roman: '—' });
      return;
    }
    try {
      const res = await fetch(`${API_BASE}/api/transliterate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: value }),
      });
      if (!res.ok) return;
      const data = await res.json();
      setConvResult({
        detected_script: data.detected_script || '—',
        chakma: data.chakma || '—',
        bangla: data.bangla || '—',
        roman: data.roman || '—',
      });
    } catch (_) {}
  }

  async function fetchDataset(query) {
    setDsLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/dataset?limit=40&q=${encodeURIComponent(query)}`);
      if (!res.ok) return;
      const data = await res.json();
      setDsRows(data.rows || []);
    } catch (_) {
    } finally {
      setDsLoading(false);
    }
  }

  async function checkOllamaStatus(url) {
    const target = (url || 'http://localhost:11434').trim();
    setOllamaStatus({ state: 'idle', text: 'Checking Ollama...' });
    try {
      const res = await fetch(`${API_BASE}/api/ollama-status?url=${encodeURIComponent(target)}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const d = await res.json();
      if (d.running && d.has_chakma_model) {
        setOllamaStatus({
          state: 'ready',
          text: 'Connected: Local Ollama is running with chakma-ai ready.',
        });
      } else if (d.running) {
        setOllamaStatus({
          state: 'warn',
          text: `Ollama is running, but model chakma-ai was not found (${(d.models || []).join(', ') || 'none'}).`,
        });
      } else {
        setOllamaStatus({
          state: 'warn',
          text: `Local Ollama is not reachable at ${target}.`,
        });
      }
    } catch (_) {
      setOllamaStatus({ state: 'warn', text: 'Could not check Ollama status.' });
    }
  }

  if (!activeTool) return null;

  const titles = {
    convert: 'Script converter',
    dataset: 'Dataset explorer',
    settings: 'Settings',
  };

  return (
    <div
      id="toolModal"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/65 p-4 backdrop-blur-xs"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="toolModalTitle"
        className="flex max-h-[85dvh] w-full max-w-3xl flex-col overflow-hidden rounded-2xl border border-white/15 bg-[#171717] shadow-2xl"
      >
        <div className="flex items-center justify-between border-b border-white/10 px-5 py-3.5">
          <h2 id="toolModalTitle" className="text-base font-semibold text-[#ececec]">
            {titles[activeTool] || 'Tool'}
          </h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close"
            className="inline-flex h-8 w-8 items-center justify-center rounded-lg text-[#9b9b9b] hover:bg-[#2a2a2a] hover:text-[#ececec] transition-colors"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-5">
          {activeTool === 'convert' && (
            <section id="panel-convert" className="grid grid-cols-1 gap-4 md:grid-cols-2">
              <div className="rounded-xl border border-white/10 bg-[#212121] p-4">
                <label htmlFor="convInput" className="mb-2 block text-xs font-medium text-[#9b9b9b]">
                  Input (any script)
                </label>
                <textarea
                  id="convInput"
                  rows={6}
                  value={convInput}
                  onChange={(e) => handleConvert(e.target.value)}
                  placeholder="Paste Chakma Unicode, Bangla-script Chakma, or Romanized..."
                  className="w-full rounded-lg border border-white/10 bg-[#171717] px-3 py-2 text-sm text-[#ececec] placeholder-[#737373] outline-none focus:border-white/30"
                />
                <div className="mt-2 text-xs text-[#9b9b9b]">
                  Detected: {convResult.detected_script}
                </div>
              </div>

              <div className="flex flex-col gap-3 rounded-xl border border-white/10 bg-[#212121] p-4">
                <div className="rounded-lg border border-white/10 bg-[#171717] p-3">
                  <div className="mb-1 text-[11px] font-medium uppercase tracking-wider text-[#9b9b9b]">
                    Chakma Unicode
                  </div>
                  <div className="font-chakma text-base leading-relaxed text-[#ececec]">
                    {convResult.chakma}
                  </div>
                </div>
                <div className="rounded-lg border border-white/10 bg-[#171717] p-3">
                  <div className="mb-1 text-[11px] font-medium uppercase tracking-wider text-[#9b9b9b]">
                    Bangla script
                  </div>
                  <div className="font-bangla text-sm leading-relaxed text-[#ececec]">
                    {convResult.bangla}
                  </div>
                </div>
                <div className="rounded-lg border border-white/10 bg-[#171717] p-3">
                  <div className="mb-1 text-[11px] font-medium uppercase tracking-wider text-[#9b9b9b]">
                    Romanized
                  </div>
                  <div className="text-sm leading-relaxed text-[#ececec]">
                    {convResult.roman}
                  </div>
                </div>
              </div>
            </section>
          )}

          {activeTool === 'dataset' && (
            <section id="panel-dataset" className="flex flex-col gap-3">
              <div className="flex gap-2">
                <input
                  id="dsSearch"
                  value={dsQuery}
                  onChange={(e) => setDsQuery(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') fetchDataset(dsQuery);
                  }}
                  placeholder="Search English, Bangla, Chakma, or Romanized..."
                  className="flex-1 rounded-lg border border-white/10 bg-[#212121] px-3 py-2 text-sm text-[#ececec] placeholder-[#737373] outline-none focus:border-white/30"
                />
                <button
                  type="button"
                  onClick={() => fetchDataset(dsQuery)}
                  className="inline-flex items-center gap-2 rounded-lg bg-[#ececec] px-4 py-2 text-sm font-medium text-[#171717] hover:bg-white transition-colors"
                >
                  <Search className="h-4 w-4" />
                  <span>{dsLoading ? 'Searching...' : 'Search'}</span>
                </button>
              </div>

              <div className="max-h-[52dvh] overflow-y-auto rounded-xl border border-white/10 bg-[#212121]">
                <table className="w-full border-collapse text-left text-sm">
                  <thead className="sticky top-0 bg-[#1b1b1b] text-xs uppercase text-[#9b9b9b]">
                    <tr>
                      <th className="border-b border-white/10 px-3 py-2.5">English</th>
                      <th className="border-b border-white/10 px-3 py-2.5">Bangla</th>
                      <th className="border-b border-white/10 px-3 py-2.5">Chakma</th>
                      <th className="border-b border-white/10 px-3 py-2.5">Bangla-Chakma</th>
                      <th className="border-b border-white/10 px-3 py-2.5">Romanized</th>
                    </tr>
                  </thead>
                  <tbody>
                    {dsRows.map((row, idx) => (
                      <tr key={idx} className="border-b border-white/5 hover:bg-white/[0.03]">
                        <td className="px-3 py-2.5 text-[#ececec]">{row.en}</td>
                        <td className="font-bangla px-3 py-2.5 text-[#ececec]">{row.bn}</td>
                        <td className="font-chakma px-3 py-2.5 text-[#ececec]">{row.ccp}</td>
                        <td className="font-bangla px-3 py-2.5 text-[#ececec]">{row.ccp_bn}</td>
                        <td className="px-3 py-2.5 text-[#9b9b9b]">{row.ccp_roman}</td>
                      </tr>
                    ))}
                    {!dsLoading && dsRows.length === 0 && (
                      <tr>
                        <td colSpan={5} className="px-3 py-6 text-center text-[#9b9b9b]">
                          No matching rows found.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          {activeTool === 'settings' && (
            <section id="panel-settings" className="flex flex-col gap-4">
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div>
                  <label htmlFor="modeSelect" className="mb-1.5 block text-xs font-medium text-[#9b9b9b]">
                    Engine
                  </label>
                  <select
                    id="modeSelect"
                    value={settings.mode}
                    onChange={(e) => onUpdateSettings({ mode: e.target.value })}
                    className="w-full rounded-lg border border-white/10 bg-[#212121] px-3 py-2 text-sm text-[#ececec] outline-none focus:border-white/30"
                  >
                    <option value="ollama">Local Ollama (chakma-ai)</option>
                    <option value="openai">Cloud API (OpenAI-compatible)</option>
                  </select>
                </div>

                <div>
                  <label htmlFor="scriptSelect" className="mb-1.5 block text-xs font-medium text-[#9b9b9b]">
                    Reply script
                  </label>
                  <select
                    id="scriptSelect"
                    value={settings.output_script}
                    onChange={(e) => onUpdateSettings({ output_script: e.target.value })}
                    className="w-full rounded-lg border border-white/10 bg-[#212121] px-3 py-2 text-sm text-[#ececec] outline-none focus:border-white/30"
                  >
                    <option value="auto">Auto / Natural Chakma</option>
                    <option value="chakma">Original Chakma</option>
                    <option value="bangla">Bangla script</option>
                    <option value="roman">Romanized</option>
                  </select>
                </div>
              </div>

              {settings.mode === 'ollama' ? (
                <div className="flex flex-col gap-3 rounded-xl border border-white/10 bg-[#212121] p-4">
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                    <div>
                      <label htmlFor="ollamaUrl" className="mb-1.5 block text-xs font-medium text-[#9b9b9b]">
                        Ollama URL
                      </label>
                      <input
                        id="ollamaUrl"
                        value={settings.ollama_url}
                        onChange={(e) => onUpdateSettings({ ollama_url: e.target.value })}
                        className="w-full rounded-lg border border-white/10 bg-[#171717] px-3 py-2 text-sm text-[#ececec] outline-none focus:border-white/30"
                      />
                    </div>
                    <div>
                      <label htmlFor="ollamaModel" className="mb-1.5 block text-xs font-medium text-[#9b9b9b]">
                        Ollama Model
                      </label>
                      <input
                        id="ollamaModel"
                        value={settings.ollama_model}
                        onChange={(e) => onUpdateSettings({ ollama_model: e.target.value })}
                        className="w-full rounded-lg border border-white/10 bg-[#171717] px-3 py-2 text-sm text-[#ececec] outline-none focus:border-white/30"
                      />
                    </div>
                  </div>

                  <div className="flex items-center justify-between gap-3 pt-1">
                    <div
                      className={`flex-1 rounded-lg border px-3 py-2 text-xs ${
                        ollamaStatus.state === 'ready'
                          ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-200'
                          : ollamaStatus.state === 'warn'
                          ? 'border-amber-500/30 bg-amber-500/10 text-amber-200'
                          : 'border-white/10 bg-[#171717] text-[#9b9b9b]'
                      }`}
                    >
                      {ollamaStatus.text}
                    </div>
                    <button
                      type="button"
                      onClick={() => checkOllamaStatus(settings.ollama_url)}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 bg-[#171717] px-3 py-2 text-xs font-medium text-[#ececec] hover:bg-[#2a2a2a] transition-colors"
                    >
                      <RefreshCw className="h-3.5 w-3.5" />
                      <span>Check</span>
                    </button>
                  </div>
                </div>
              ) : (
                <div className="flex flex-col gap-3 rounded-xl border border-white/10 bg-[#212121] p-4">
                  <div>
                    <label htmlFor="apiBase" className="mb-1.5 block text-xs font-medium text-[#9b9b9b]">
                      API Base URL
                    </label>
                    <input
                      id="apiBase"
                      value={settings.api_base}
                      onChange={(e) => onUpdateSettings({ api_base: e.target.value })}
                      placeholder="https://api.groq.com/openai/v1"
                      className="w-full rounded-lg border border-white/10 bg-[#171717] px-3 py-2 text-sm text-[#ececec] outline-none focus:border-white/30"
                    />
                  </div>
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                    <div>
                      <label htmlFor="apiKey" className="mb-1.5 block text-xs font-medium text-[#9b9b9b]">
                        API Key
                      </label>
                      <input
                        id="apiKey"
                        type="password"
                        value={settings.api_key}
                        onChange={(e) => onUpdateSettings({ api_key: e.target.value })}
                        placeholder="Paste API key"
                        className="w-full rounded-lg border border-white/10 bg-[#171717] px-3 py-2 text-sm text-[#ececec] outline-none focus:border-white/30"
                      />
                    </div>
                    <div>
                      <label htmlFor="apiModel" className="mb-1.5 block text-xs font-medium text-[#9b9b9b]">
                        Model
                      </label>
                      <input
                        id="apiModel"
                        value={settings.api_model}
                        onChange={(e) => onUpdateSettings({ api_model: e.target.value })}
                        placeholder="llama-3.3-70b-versatile"
                        className="w-full rounded-lg border border-white/10 bg-[#171717] px-3 py-2 text-sm text-[#ececec] outline-none focus:border-white/30"
                      />
                    </div>
                  </div>
                </div>
              )}
            </section>
          )}
        </div>
      </div>
    </div>
  );
}
