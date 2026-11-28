"use client";

import type { ChatMessage } from "@/lib/types";

export function UserMessage({ message }: { message: ChatMessage }) {
  return (
    <div className="flex justify-end">
      <div className="max-w-[78%] rounded-3xl bg-card px-4 py-2.5 text-[15px] leading-relaxed text-foreground whitespace-pre-wrap break-words border border-white/5">
        {message.content}
      </div>
    </div>
  );
}
