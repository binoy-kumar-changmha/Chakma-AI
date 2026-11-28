"use client";

import { useRef, useState } from "react";
import { ArrowUp, Square } from "lucide-react";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import type { AppConfig, OutputScript, ProviderName } from "@/lib/types";
import { useSettingsStore } from "@/stores/settings-store";

interface ComposerProps {
  config: AppConfig | null;
  isStreaming: boolean;
  onSend: (text: string) => void;
  onStop: () => void;
}

const SCRIPT_LABELS: Record<OutputScript, string> = {
  auto: "Auto / Natural",
  chakma: "Chakma Unicode",
  bangla: "Bangla script",
  roman: "Romanized",
};

const PROVIDER_LABELS: Record<ProviderName, string> = {
  ollama: "Ollama",
  gguf: "GGUF",
  openai: "Cloud API",
};

export function Composer({
  config,
  isStreaming,
  onSend,
  onStop,
}: ComposerProps) {
  const [value, setValue] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const provider = useSettingsStore((s) => s.provider);
  const outputScript = useSettingsStore((s) => s.outputScript);
  const setProvider = useSettingsStore((s) => s.setProvider);
  const setOutputScript = useSettingsStore((s) => s.setOutputScript);

  const providers: ProviderName[] = config?.providers?.length
    ? config.providers
    : ["ollama"];
  const activeProvider: ProviderName =
    provider && providers.includes(provider)
      ? provider
      : config?.default_provider && providers.includes(config.default_provider)
      ? config.default_provider
      : providers[0];

  function resize(el: HTMLTextAreaElement | null) {
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 200)}px`;
  }

  function submit() {
    const trimmed = value.trim();
    if (!trimmed || isStreaming) return;
    setValue("");
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
    }
    onSend(trimmed);
  }

  return (
    <div className="shrink-0 px-4 pb-5 pt-2">
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-2 rounded-3xl border border-white/10 bg-card px-4 pb-2.5 pt-3 shadow-sm focus-within:border-white/25">
        <textarea
          ref={textareaRef}
          id="chatInput"
          rows={1}
          value={value}
          onChange={(e) => {
            setValue(e.target.value);
            resize(e.target);
          }}
          onKeyDown={(e) => {
            if (
              e.key === "Enter" &&
              !e.shiftKey &&
              !e.nativeEvent.isComposing
            ) {
              e.preventDefault();
              submit();
            }
          }}
          placeholder="Message Chakma AI..."
          className="max-h-[200px] w-full resize-none bg-transparent text-[15px] leading-6 text-foreground placeholder:text-muted-foreground outline-none"
        />

        <div className="flex items-center justify-between gap-2 pt-1">
          <div className="flex flex-wrap items-center gap-1.5">
            <Select
              value={activeProvider}
              onValueChange={(val) => {
                if (val) setProvider(val as ProviderName);
              }}
            >
              <SelectTrigger
                size="sm"
                aria-label="Provider"
                className="h-7 border-white/10 bg-[#262624] text-xs text-muted-foreground hover:text-foreground"
              >
                <SelectValue>
                  {PROVIDER_LABELS[activeProvider] ?? activeProvider}
                </SelectValue>
              </SelectTrigger>
              <SelectContent>
                {providers.map((p) => (
                  <SelectItem key={p} value={p}>
                    {PROVIDER_LABELS[p] ?? p}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>

            <Select
              value={outputScript}
              onValueChange={(val) => {
                if (val) setOutputScript(val as OutputScript);
              }}
            >
              <SelectTrigger
                size="sm"
                aria-label="Output script"
                className="h-7 border-white/10 bg-[#262624] text-xs text-muted-foreground hover:text-foreground"
              >
                <SelectValue>
                  {SCRIPT_LABELS[outputScript] ?? outputScript}
                </SelectValue>
              </SelectTrigger>
              <SelectContent>
                {(Object.keys(SCRIPT_LABELS) as OutputScript[]).map((sc) => (
                  <SelectItem key={sc} value={sc}>
                    {SCRIPT_LABELS[sc]}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          {isStreaming ? (
            <button
              type="button"
              id="stopBtn"
              onClick={onStop}
              aria-label="Stop generating"
              title="Stop generating"
              className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground transition-opacity hover:opacity-90"
            >
              <Square className="h-3.5 w-3.5 fill-current" />
            </button>
          ) : (
            <button
              type="button"
              id="sendBtn"
              disabled={!value.trim()}
              onClick={submit}
              aria-label="Send message"
              title="Send message"
              className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-30"
            >
              <ArrowUp className="h-4 w-4 stroke-[2.5]" />
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
