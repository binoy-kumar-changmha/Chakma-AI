"use client";

import { useState } from "react";
import { Check, ChevronDown, ChevronRight, Copy, RotateCcw } from "lucide-react";
import type { ChatMessage } from "@/lib/types";
import { Markdown } from "./Markdown";

interface AssistantMessageProps {
  message: ChatMessage;
  isLast: boolean;
  isStreaming: boolean;
  onRegenerate: () => void;
}

export function AssistantMessage({
  message,
  isLast,
  isStreaming,
  onRegenerate,
}: AssistantMessageProps) {
  const [copied, setCopied] = useState(false);
  const [detailsOpen, setDetailsOpen] = useState(false);

  async function handleCopy() {
    if (!message.content) return;
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      // ignore clipboard errors
    }
  }

  const isCurrentlyStreaming = message.status === "streaming";

  return (
    <div className="group flex flex-col items-start gap-1.5">
      {isCurrentlyStreaming && !message.content ? (
        <div className="flex items-center gap-2 py-2 text-sm text-muted-foreground">
          <span className="inline-block h-2 w-2 animate-pulse rounded-full bg-primary" />
          <span>Thinking...</span>
        </div>
      ) : message.status === "error" ? (
        <div className="rounded-xl border border-red-500/30 bg-red-500/10 px-4 py-2.5 text-sm text-red-300">
          {message.error || "Request failed."}
        </div>
      ) : (
        <div className="w-full min-w-0">
          {message.content ? (
            <div className="relative">
              <Markdown content={message.content} />
              {isCurrentlyStreaming && (
                <span
                  aria-hidden="true"
                  className="ml-1 inline-block h-4 w-1.5 animate-pulse rounded-xs bg-primary align-middle"
                />
              )}
            </div>
          ) : (
            <p className="text-sm italic text-muted-foreground">Generation stopped.</p>
          )}
        </div>
      )}

      {!isCurrentlyStreaming && message.status !== "error" && (
        <div className="flex flex-wrap items-center gap-1 pt-0.5 text-xs text-muted-foreground">
          {message.content && (
            <button
              type="button"
              onClick={handleCopy}
              aria-label="Copy reply"
              title="Copy"
              className="inline-flex items-center gap-1 rounded-md px-2 py-1 hover:bg-card hover:text-foreground transition-colors"
            >
              {copied ? (
                <Check className="h-3.5 w-3.5 text-emerald-400" />
              ) : (
                <Copy className="h-3.5 w-3.5" />
              )}
              <span>{copied ? "Copied" : "Copy"}</span>
            </button>
          )}

          {isLast && !isStreaming && (
            <button
              type="button"
              onClick={onRegenerate}
              aria-label="Regenerate reply"
              title="Regenerate"
              className="inline-flex items-center gap-1 rounded-md px-2 py-1 hover:bg-card hover:text-foreground transition-colors"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              <span>Regenerate</span>
            </button>
          )}

          {message.meta && (
            <button
              type="button"
              onClick={() => setDetailsOpen((v) => !v)}
              aria-expanded={detailsOpen}
              className="inline-flex items-center gap-1 rounded-md px-2 py-1 hover:bg-card hover:text-foreground transition-colors"
            >
              {detailsOpen ? (
                <ChevronDown className="h-3.5 w-3.5" />
              ) : (
                <ChevronRight className="h-3.5 w-3.5" />
              )}
              <span>Details</span>
            </button>
          )}

          {message.status === "stopped" && (
            <span className="px-1.5 text-[11px] text-muted-foreground/80">
              Stopped
            </span>
          )}
        </div>
      )}

      {detailsOpen && message.meta && (
        <div className="mt-1 w-full rounded-xl border border-white/10 bg-[#1f1e1d] p-3 text-xs text-muted-foreground">
          <div className="flex flex-wrap gap-x-4 gap-y-1 pb-2 text-[12px]">
            <span>
              Provider:{" "}
              <strong className="font-medium text-foreground">
                {message.meta.provider}
              </strong>
            </span>
            <span>
              Model:{" "}
              <strong className="font-medium text-foreground">
                {message.meta.model}
              </strong>
            </span>
            {message.meta.latency_ms !== undefined && (
              <span>
                Latency:{" "}
                <strong className="font-medium text-foreground">
                  {message.meta.latency_ms} ms
                </strong>
              </span>
            )}
            {message.meta.detected_script && (
              <span>
                Input script:{" "}
                <strong className="font-medium text-foreground">
                  {message.meta.detected_script}
                </strong>
              </span>
            )}
          </div>

          {message.meta.references && message.meta.references.length > 0 && (
            <div className="mt-1 overflow-x-auto rounded-lg border border-white/10 bg-[#262624]">
              <table className="w-full border-collapse text-left text-xs">
                <thead className="bg-[#1b1a19] text-[11px] uppercase text-muted-foreground">
                  <tr>
                    <th className="border-b border-white/10 px-2.5 py-1.5">English</th>
                    <th className="border-b border-white/10 px-2.5 py-1.5">Chakma</th>
                    <th className="border-b border-white/10 px-2.5 py-1.5">Bangla-script</th>
                    <th className="border-b border-white/10 px-2.5 py-1.5">Romanized</th>
                  </tr>
                </thead>
                <tbody>
                  {message.meta.references.map((ref, idx) => (
                    <tr key={idx} className="border-b border-white/5 last:border-b-0">
                      <td className="px-2.5 py-1.5 text-foreground">{ref.en || "—"}</td>
                      <td className="font-chakma px-2.5 py-1.5 text-foreground">
                        {ref.ccp || "—"}
                      </td>
                      <td className="font-bangla px-2.5 py-1.5 text-foreground">
                        {ref.ccp_bn || "—"}
                      </td>
                      <td className="px-2.5 py-1.5 text-muted-foreground">
                        {ref.ccp_roman || "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
