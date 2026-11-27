import { useEffect, useRef, useState } from 'react';
import { ArrowUp, Check, Copy, PanelLeft, SquarePen } from 'lucide-react';
import Sidebar from './components/Sidebar';
import ToolsModal from './components/ToolsModal';
import { API_BASE, cleanReplyText, splitFormattedSegments } from './lib/format';

const SETTINGS_KEY = 'chakma_ai_settings_v1';

const DEFAULT_SETTINGS = {
  mode: 'ollama',
  output_script: 'auto',
  ollama_url: 'http://localhost:11434',
  ollama_model: 'chakma-ai',
  api_base: 'https://api.groq.com/openai/v1',
  api_key: '',
  api_model: 'llama-3.3-70b-versatile',
};

const STARTER_PROMPTS = [
  'Jujju! Kene asos?',
  'Hello, how are you?',
  'Do you like flower?',
  '𑄟𑄪𑄃𑄨 𑄈𑄪𑄎𑄨।',
];

function loadInitialSettings() {
  try {
    const raw = localStorage.getItem(SETTINGS_KEY);
    if (!raw) return DEFAULT_SETTINGS;
    const parsed = { ...DEFAULT_SETTINGS, ...JSON.parse(raw) };
    if (parsed.mode === 'openai' && !(parsed.api_key || '').trim()) {
      parsed.mode = 'ollama';
      localStorage.setItem(SETTINGS_KEY, JSON.stringify(parsed));
    }
    return parsed;
  } catch (_) {
    return DEFAULT_SETTINGS;
  }
}

function FormattedText({ text }) {
  const segments = splitFormattedSegments(text);
  return (
    <div className="whitespace-pre-wrap break-words text-[15px] leading-7 text-[#ececec]">
      {segments.map((seg, i) => {
        if (seg.type === 'code') {
          return (
            <code
              key={i}
              className="rounded-md border border-white/10 bg-[#2a2a2a] px-1.5 py-0.5 font-mono text-[13px]"
            >
              {seg.value}
            </code>
          );
        }
        if (seg.type === 'bold') {
          return (
            <strong key={i} className="font-semibold text-white">
              {seg.value}
            </strong>
          );
        }
        if (seg.type === 'chakma') {
          return (
            <span key={i} className="font-chakma text-[1.06em]">
              {seg.value}
            </span>
          );
        }
        return <span key={i}>{seg.value}</span>;
      })}
    </div>
  );
}

export default function App() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [activeTool, setActiveTool] = useState(null);
  const [settings, setSettings] = useState(loadInitialSettings);

  const [messages, setMessages] = useState([]);
  const [inputValue, setInputValue] = useState('');
  const [isSending, setIsSending] = useState(false);
  const [copiedId, setCopiedId] = useState(null);

  const chatSessionRef = useRef(0);
  const abortControllerRef = useRef(null);
  const scrollRef = useRef(null);
  const textareaRef = useRef(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, isSending]);

  function updateSettings(patch) {
    setSettings((prev) => {
      const next = { ...prev, ...patch };
      try {
        localStorage.setItem(SETTINGS_KEY, JSON.stringify(next));
      } catch (_) {}
      return next;
    });
  }

  function resizeTextarea(el) {
    if (!el) return;
    el.style.height = 'auto';
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`;
  }

  function handleNewChat() {
    chatSessionRef.current += 1;
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
    setIsSending(false);
    setMessages([]);
    setInputValue('');
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.focus();
    }
  }

  async function handleCopy(id, text) {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      setTimeout(() => setCopiedId((cur) => (cur === id ? null : cur)), 1500);
    } catch (_) {}
  }

  async function sendMessage(overrideText) {
    const text = (typeof overrideText === 'string' ? overrideText : inputValue).trim();
    if (!text || isSending) return;

    const sessionId = chatSessionRef.current;
    const controller = new AbortController();
    abortControllerRef.current = controller;

    const userMsg = { id: `u-${Date.now()}`, role: 'user', content: text };
    const assistantId = `a-${Date.now()}`;
    const historySlice = messages
      .filter((m) => !m.error && !m.pending)
      .slice(-6)
      .map((m) => ({ role: m.role, content: m.content }));

    setMessages((prev) => [
      ...prev,
      userMsg,
      { id: assistantId, role: 'assistant', content: '', pending: true },
    ]);
    setInputValue('');
    if (textareaRef.current) textareaRef.current.style.height = 'auto';
    setIsSending(true);

    try {
      const res = await fetch(`${API_BASE}/api/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        signal: controller.signal,
        body: JSON.stringify({
          message: text,
          mode: settings.mode,
          output_script: settings.output_script,
          history: historySlice,
          ollama_url: settings.ollama_url,
          ollama_model: settings.ollama_model,
          api_base: settings.api_base,
          api_key: settings.api_key,
          api_model: settings.api_model,
        }),
      });
      if (!res.ok) throw new Error(`Server returned HTTP ${res.status}`);
      const data = await res.json();
      if (chatSessionRef.current !== sessionId) return;

      if (data.error) {
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantId ? { ...m, pending: false, error: data.error } : m
          )
        );
        return;
      }

      const cleaned = cleanReplyText(data.reply?.primary || '');
      setMessages((prev) =>
        prev.map((m) =>
          m.id === assistantId ? { ...m, pending: false, content: cleaned } : m
        )
      );
    } catch (err) {
      if (err?.name === 'AbortError' || chatSessionRef.current !== sessionId) return;
      setMessages((prev) =>
        prev.map((m) =>
          m.id === assistantId
            ? {
                ...m,
                pending: false,
                error: err?.message || 'Request failed. Please try again.',
              }
            : m
        )
      );
    } finally {
      if (chatSessionRef.current === sessionId) {
        abortControllerRef.current = null;
        setIsSending(false);
        textareaRef.current?.focus();
      }
    }
  }

  return (
    <div className="flex h-dvh w-full overflow-hidden bg-[#212121] text-[#ececec]">
      <Sidebar
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        onNewChat={handleNewChat}
        onOpenTool={(tool) => setActiveTool(tool)}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        {/* Minimal ChatGPT / Gemini Top Header */}
        <header className="flex h-13 shrink-0 items-center justify-between px-4">
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setSidebarOpen((v) => !v)}
              aria-label="Toggle menu"
              className="inline-flex h-9 w-9 items-center justify-center rounded-lg text-[#9b9b9b] hover:bg-[#2f2f2f] hover:text-[#ececec] transition-colors"
            >
              <PanelLeft className="h-5 w-5" />
            </button>
            <span className="text-[15px] font-semibold tracking-tight text-[#ececec]">
              Chakma AI
            </span>
          </div>

          <button
            type="button"
            onClick={handleNewChat}
            aria-label="New chat"
            title="New chat"
            className="inline-flex h-9 w-9 items-center justify-center rounded-lg text-[#9b9b9b] hover:bg-[#2f2f2f] hover:text-[#ececec] transition-colors"
          >
            <SquarePen className="h-5 w-5" />
          </button>
        </header>

        {/* Main Chat Area */}
        <div ref={scrollRef} className="flex-1 overflow-y-auto px-4 py-6">
          <div className="mx-auto flex min-h-full w-full max-w-3xl flex-col">
            {messages.length === 0 ? (
              <div className="flex flex-1 flex-col items-center justify-center gap-4 pb-10 text-center">
                <h1 className="text-3xl font-semibold tracking-tight text-[#ececec]">
                  Chakma AI
                </h1>
                <p className="max-w-md text-sm text-[#9b9b9b]">
                  Chat naturally in Chakma, Bangla, Romanized, or English.
                </p>
                <div className="mt-2 flex flex-wrap justify-center gap-2">
                  {STARTER_PROMPTS.map((prompt) => (
                    <button
                      key={prompt}
                      type="button"
                      onClick={() => sendMessage(prompt)}
                      className="rounded-full border border-white/10 bg-[#2a2a2a] px-4 py-2 text-sm text-[#ececec] hover:bg-[#343434] transition-colors"
                    >
                      {prompt}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <div className="flex flex-col gap-6 pb-4">
                {messages.map((msg) =>
                  msg.role === 'user' ? (
                    <div key={msg.id} className="flex justify-end">
                      <div className="max-w-[78%] rounded-3xl bg-[#2f2f2f] px-4 py-2.5 text-[15px] leading-relaxed text-[#ececec] whitespace-pre-wrap break-words">
                        {msg.content}
                      </div>
                    </div>
                  ) : (
                    <div key={msg.id} className="group flex flex-col items-start gap-1.5">
                      {msg.pending ? (
                        <div className="flex items-center gap-1.5 py-2 text-sm text-[#9b9b9b]">
                          <span className="inline-block h-2 w-2 animate-pulse rounded-full bg-[#9b9b9b]" />
                          <span>Thinking...</span>
                        </div>
                      ) : msg.error ? (
                        <div className="rounded-xl border border-red-500/30 bg-red-500/10 px-4 py-2.5 text-sm text-red-300">
                          {msg.error}
                        </div>
                      ) : (
                        <>
                          <FormattedText text={msg.content} />
                          <button
                            type="button"
                            onClick={() => handleCopy(msg.id, msg.content)}
                            aria-label="Copy reply"
                            title="Copy"
                            className="inline-flex items-center gap-1 rounded-md px-1.5 py-1 text-xs text-[#9b9b9b] opacity-0 group-hover:opacity-100 hover:bg-[#2f2f2f] hover:text-[#ececec] transition-all"
                          >
                            {copiedId === msg.id ? (
                              <Check className="h-3.5 w-3.5 text-emerald-400" />
                            ) : (
                              <Copy className="h-3.5 w-3.5" />
                            )}
                          </button>
                        </>
                      )}
                    </div>
                  )
                )}
              </div>
            )}
          </div>
        </div>

        {/* Bottom Pill Composer */}
        <div className="shrink-0 px-4 pb-5 pt-2">
          <div className="mx-auto flex w-full max-w-3xl items-end gap-2 rounded-3xl border border-white/10 bg-[#2f2f2f] px-4 py-2.5 shadow-sm focus-within:border-white/25">
            <textarea
              ref={textareaRef}
              id="chatInput"
              rows={1}
              value={inputValue}
              onChange={(e) => {
                setInputValue(e.target.value);
                resizeTextarea(e.target);
              }}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
                  e.preventDefault();
                  sendMessage();
                }
              }}
              placeholder="Message Chakma AI"
              className="max-h-40 flex-1 resize-none bg-transparent py-1 text-[15px] leading-6 text-[#ececec] placeholder-[#9b9b9b] outline-none"
            />
            <button
              type="button"
              id="sendBtn"
              disabled={isSending || !inputValue.trim()}
              onClick={() => sendMessage()}
              aria-label="Send message"
              className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#ececec] text-[#171717] transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-30"
            >
              <ArrowUp className="h-4 w-4 stroke-[2.5]" />
            </button>
          </div>
        </div>
      </div>

      <ToolsModal
        activeTool={activeTool}
        onClose={() => setActiveTool(null)}
        settings={settings}
        onUpdateSettings={updateSettings}
      />
    </div>
  );
}
