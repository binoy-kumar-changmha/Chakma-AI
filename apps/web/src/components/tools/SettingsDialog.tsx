"use client";

import { useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { getStats } from "@/lib/api";
import type { AppConfig, OutputScript, ProviderName, StatsResult } from "@/lib/types";
import { useSettingsStore } from "@/stores/settings-store";

const SCRIPT_LABELS: Record<OutputScript, string> = {
  auto: "Auto / Natural Chakma",
  chakma: "Original Chakma",
  bangla: "Bangla script",
  roman: "Romanized",
};

const PROVIDER_LABELS: Record<ProviderName, string> = {
  ollama: "Local Ollama",
  gguf: "Built-in GGUF",
  openai: "Cloud API (OpenAI-compatible)",
};

export function SettingsDialog({
  open,
  onOpenChange,
  config,
  onRefreshConfig,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  config: AppConfig | null;
  onRefreshConfig: () => Promise<void>;
}) {
  const provider = useSettingsStore((s) => s.provider);
  const outputScript = useSettingsStore((s) => s.outputScript);
  const setProvider = useSettingsStore((s) => s.setProvider);
  const setOutputScript = useSettingsStore((s) => s.setOutputScript);

  const [refreshing, setRefreshing] = useState(false);
  const [stats, setStats] = useState<StatsResult | null>(null);

  useEffect(() => {
    if (!open) return;
    void onRefreshConfig();
    getStats()
      .then(setStats)
      .catch(() => {});
  }, [open, onRefreshConfig]);

  const providers: ProviderName[] = config?.providers?.length
    ? config.providers
    : ["ollama"];
  const activeProvider: ProviderName =
    provider && providers.includes(provider)
      ? provider
      : config?.default_provider && providers.includes(config.default_provider)
      ? config.default_provider
      : providers[0];

  const ollama = config?.ollama;

  async function handleRefresh() {
    setRefreshing(true);
    try {
      await onRefreshConfig();
    } finally {
      setRefreshing(false);
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-xl border-white/15 bg-[#1f1e1d] text-foreground">
        <DialogHeader>
          <DialogTitle>Settings</DialogTitle>
          <DialogDescription>
            Choose your active model provider and preferred Chakma output script.
          </DialogDescription>
        </DialogHeader>

        <div className="flex flex-col gap-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1.5 block text-xs font-medium text-muted-foreground">
                Provider
              </label>
              <Select
                value={activeProvider}
                onValueChange={(val) => {
                  if (val) setProvider(val as ProviderName);
                }}
              >
                <SelectTrigger className="w-full border-white/10 bg-[#262624]">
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
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-medium text-muted-foreground">
                Reply script
              </label>
              <Select
                value={outputScript}
                onValueChange={(val) => {
                  if (val) setOutputScript(val as OutputScript);
                }}
              >
                <SelectTrigger className="w-full border-white/10 bg-[#262624]">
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
          </div>

          <div className="flex items-center justify-between gap-3 rounded-xl border border-white/10 bg-[#262624] p-3">
            <div
              className={`flex-1 rounded-lg border px-3 py-2 text-xs ${
                ollama?.running && ollama.has_chakma_model
                  ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-200"
                  : "border-amber-500/30 bg-amber-500/10 text-amber-200"
              }`}
            >
              {ollama?.running && ollama.has_chakma_model
                ? "Connected: Local Ollama is running with chakma-ai ready."
                : ollama?.running
                ? `Ollama is running, but chakma-ai was not found (${ollama.models.join(", ") || "none"}).`
                : "Local Ollama is not reachable."}
            </div>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => void handleRefresh()}
              disabled={refreshing}
            >
              <RefreshCw className={`h-3.5 w-3.5 ${refreshing ? "animate-spin" : ""}`} />
              <span>Refresh</span>
            </Button>
          </div>

          {stats && (
            <div className="grid grid-cols-3 gap-2 text-center">
              <div className="rounded-lg border border-white/10 bg-[#262624] p-2.5">
                <div className="text-base font-semibold text-foreground">
                  {stats.corpus_rows.toLocaleString()}
                </div>
                <div className="text-[11px] text-muted-foreground">RAG corpus rows</div>
              </div>
              <div className="rounded-lg border border-white/10 bg-[#262624] p-2.5">
                <div className="text-base font-semibold text-foreground">
                  {stats.train_samples.toLocaleString()}
                </div>
                <div className="text-[11px] text-muted-foreground">Train samples</div>
              </div>
              <div className="rounded-lg border border-white/10 bg-[#262624] p-2.5">
                <div className="text-base font-semibold text-foreground">
                  {stats.custom_feedback.toLocaleString()}
                </div>
                <div className="text-[11px] text-muted-foreground">Feedback entries</div>
              </div>
            </div>
          )}

          <p className="rounded-lg border border-white/10 bg-[#262624] px-3 py-2 text-xs text-muted-foreground">
            Server configuration note: Ollama URL, OpenAI-compatible API keys, and GGUF paths are
            configured server-side in <code className="text-foreground">apps/api/.env</code>.
          </p>
        </div>
      </DialogContent>
    </Dialog>
  );
}
