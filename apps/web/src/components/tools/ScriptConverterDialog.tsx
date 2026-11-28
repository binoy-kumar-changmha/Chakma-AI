"use client";

import { useState } from "react";
import { Check, Copy } from "lucide-react";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/textarea";
import { transliterate } from "@/lib/api";
import type { TransliterateResult } from "@/lib/types";

const EMPTY_RESULT: TransliterateResult = {
  detected_script: "—",
  chakma: "—",
  bangla: "—",
  roman: "—",
};

export function ScriptConverterDialog({
  open,
  onOpenChange,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const [input, setInput] = useState("");
  const [result, setResult] = useState<TransliterateResult>(EMPTY_RESULT);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);

  async function handleChange(value: string) {
    setInput(value);
    if (!value.trim()) {
      setResult(EMPTY_RESULT);
      return;
    }
    try {
      const data = await transliterate(value);
      setResult({
        detected_script: data.detected_script || "—",
        chakma: data.chakma || "—",
        bangla: data.bangla || "—",
        roman: data.roman || "—",
      });
    } catch {
      // ignore transient errors while typing
    }
  }

  async function copyValue(key: string, text: string) {
    if (!text || text === "—") return;
    try {
      await navigator.clipboard.writeText(text);
      setCopiedKey(key);
      setTimeout(() => setCopiedKey(null), 1500);
    } catch {
      // ignore clipboard errors
    }
  }

  const cards = [
    { key: "chakma", label: "Chakma Unicode", value: result.chakma, className: "font-chakma text-base" },
    { key: "bangla", label: "Bangla script", value: result.bangla, className: "font-bangla text-sm" },
    { key: "roman", label: "Romanized", value: result.roman, className: "text-sm" },
  ];

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-3xl border-white/15 bg-[#1f1e1d] text-foreground">
        <DialogHeader>
          <DialogTitle>Script converter</DialogTitle>
          <DialogDescription>
            Convert between Chakma Unicode, Bangla-script Chakma, and Romanized Chakma.
          </DialogDescription>
        </DialogHeader>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div className="rounded-xl border border-white/10 bg-[#262624] p-4">
            <label
              htmlFor="convInput"
              className="mb-2 block text-xs font-medium text-muted-foreground"
            >
              Input (any script)
            </label>
            <Textarea
              id="convInput"
              rows={6}
              value={input}
              onChange={(e) => handleChange(e.target.value)}
              placeholder="Paste Chakma Unicode, Bangla-script Chakma, or Romanized..."
              className="min-h-36 resize-none border-white/10 bg-[#1a1918] text-sm"
            />
            <div className="mt-2 text-xs text-muted-foreground">
              Detected: <span className="text-foreground">{result.detected_script}</span>
            </div>
          </div>

          <div className="flex flex-col gap-3 rounded-xl border border-white/10 bg-[#262624] p-4">
            {cards.map((card) => (
              <div
                key={card.key}
                className="rounded-lg border border-white/10 bg-[#1a1918] p-3"
              >
                <div className="mb-1 flex items-center justify-between">
                  <span className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">
                    {card.label}
                  </span>
                  {card.value !== "—" && (
                    <button
                      type="button"
                      onClick={() => copyValue(card.key, card.value)}
                      className="inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[11px] text-muted-foreground hover:bg-white/10 hover:text-foreground"
                    >
                      {copiedKey === card.key ? (
                        <Check className="h-3 w-3 text-emerald-400" />
                      ) : (
                        <Copy className="h-3 w-3" />
                      )}
                    </button>
                  )}
                </div>
                <div className={`leading-relaxed text-foreground ${card.className}`}>
                  {card.value}
                </div>
              </div>
            ))}
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}
