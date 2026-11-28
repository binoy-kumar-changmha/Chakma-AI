export type ProviderName = "ollama" | "gguf" | "openai";
export type OutputScript = "auto" | "chakma" | "bangla" | "roman";

export interface DatasetRow {
  split?: string;
  en: string;
  bn: string;
  ccp: string;
  ccp_bn: string;
  ccp_roman: string;
  score?: number;
}

export interface MessageMeta {
  provider: string;
  model: string;
  detected_script?: string;
  latency_ms?: number;
  references: DatasetRow[];
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  status: "streaming" | "done" | "error" | "stopped";
  error?: string;
  meta?: MessageMeta;
}

export interface Conversation {
  id: string;
  title: string;
  createdAt: number;
  updatedAt: number;
  messages: ChatMessage[];
}

export interface AppConfig {
  default_provider: ProviderName;
  providers: ProviderName[];
  output_scripts: OutputScript[];
  ollama: {
    running: boolean;
    models: string[];
    has_chakma_model: boolean;
  };
}

export interface TransliterateResult {
  detected_script: string;
  chakma: string;
  bangla: string;
  roman: string;
}

export interface StatsResult {
  corpus_rows: number;
  custom_feedback: number;
  train_samples: number;
}
