"use client";

const STARTER_PROMPTS = [
  "Jujju! Kene asos?",
  "Hello, how are you?",
  "Do you like flower?",
  "𑄟𑄪𑄃𑄨 𑄈𑄪𑄎𑄨।",
];

export function EmptyState({
  onSelectPrompt,
}: {
  onSelectPrompt: (prompt: string) => void;
}) {
  return (
    <div className="flex flex-1 flex-col items-center justify-center gap-4 px-4 pb-6 text-center">
      <div className="inline-flex h-11 w-11 items-center justify-center rounded-2xl bg-primary/15 text-xl text-primary border border-primary/25 font-chakma">
        𑄌
      </div>
      <h1 className="text-3xl font-semibold tracking-tight text-foreground">
        Chakma AI
      </h1>
      <p className="max-w-md text-sm text-muted-foreground">
        Chat naturally in Chakma Unicode, Bangla script, Romanized Chakma, or English.
      </p>
      <div className="mt-2 flex flex-wrap justify-center gap-2">
        {STARTER_PROMPTS.map((prompt) => (
          <button
            key={prompt}
            type="button"
            onClick={() => onSelectPrompt(prompt)}
            className="rounded-full border border-white/10 bg-card px-4 py-2 text-sm text-foreground hover:bg-accent transition-colors"
          >
            {prompt}
          </button>
        ))}
      </div>
    </div>
  );
}
