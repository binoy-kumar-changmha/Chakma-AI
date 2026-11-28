"use client";

import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { OutputScript, ProviderName } from "@/lib/types";

interface SettingsState {
  provider: ProviderName | null;
  outputScript: OutputScript;
  setProvider: (provider: ProviderName | null) => void;
  setOutputScript: (script: OutputScript) => void;
}

export const useSettingsStore = create<SettingsState>()(
  persist(
    (set) => ({
      provider: null,
      outputScript: "auto",
      setProvider: (provider) => set({ provider }),
      setOutputScript: (outputScript) => set({ outputScript }),
    }),
    {
      name: "chakma-ai-settings-v1",
    }
  )
);
