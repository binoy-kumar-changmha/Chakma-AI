"use client";

import { useRouter } from "next/navigation";
import { parseSSE } from "@/lib/sse";
import type { ChatMessage, MessageMeta } from "@/lib/types";
import { useChatStore } from "@/stores/chat-store";
import { useSettingsStore } from "@/stores/settings-store";

const activeControllers = new Map<string, AbortController>();

export function useChatStream(conversationId: string | null) {
  const router = useRouter();
  const conversations = useChatStore((s) => s.conversations);
  const createConversation = useChatStore((s) => s.createConversation);
  const appendMessage = useChatStore((s) => s.appendMessage);
  const updateMessage = useChatStore((s) => s.updateMessage);
  const truncateFromMessage = useChatStore((s) => s.truncateFromMessage);

  const provider = useSettingsStore((s) => s.provider);
  const outputScript = useSettingsStore((s) => s.outputScript);

  const currentConv = conversationId ? conversations[conversationId] : undefined;
  const isStreaming = Boolean(
    currentConv?.messages.some((m) => m.status === "streaming")
  );

  async function runStream(
    convId: string,
    userText: string,
    historyMessages: ChatMessage[]
  ) {
    const existingController = activeControllers.get(convId);
    if (existingController) existingController.abort();

    const controller = new AbortController();
    activeControllers.set(convId, controller);

    const assistantId = `a-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
    appendMessage(convId, {
      id: assistantId,
      role: "assistant",
      content: "",
      status: "streaming",
    });

    const historySlice = historyMessages
      .filter((m) => m.status === "done" && m.content.trim().length > 0)
      .slice(-6)
      .map((m) => ({ role: m.role, content: m.content }));

    try {
      const res = await fetch("/api/chat/stream", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        signal: controller.signal,
        body: JSON.stringify({
          message: userText,
          history: historySlice,
          provider,
          output_script: outputScript,
        }),
      });

      if (!res.ok || !res.body) {
        throw new Error(`Server returned HTTP ${res.status}`);
      }

      let meta: MessageMeta | undefined;

      for await (const ev of parseSSE(res.body)) {
        if (controller.signal.aborted) break;

        if (ev.event === "meta") {
          const parsed = JSON.parse(ev.data) as MessageMeta;
          meta = parsed;
          updateMessage(convId, assistantId, { meta: parsed });
        } else if (ev.event === "delta") {
          const parsed = JSON.parse(ev.data) as { text: string };
          updateMessage(convId, assistantId, (prev) => ({
            ...prev,
            content: prev.content + (parsed.text || ""),
          }));
        } else if (ev.event === "done") {
          const parsed = JSON.parse(ev.data) as {
            text: string;
            latency_ms?: number;
          };
          updateMessage(convId, assistantId, (prev) => ({
            ...prev,
            content: parsed.text || prev.content,
            status: "done",
            meta: prev.meta
              ? { ...prev.meta, latency_ms: parsed.latency_ms }
              : meta
              ? { ...meta, latency_ms: parsed.latency_ms }
              : undefined,
          }));
        } else if (ev.event === "error") {
          const parsed = JSON.parse(ev.data) as { message?: string };
          updateMessage(convId, assistantId, {
            status: "error",
            error: parsed.message || "Streaming error.",
          });
        }
      }

      // Ensure message does not stay stuck in streaming if stream ended quietly
      updateMessage(convId, assistantId, (prev) =>
        prev.status === "streaming" ? { ...prev, status: "done" } : prev
      );
    } catch (err) {
      if ((err as Error)?.name === "AbortError") {
        updateMessage(convId, assistantId, (prev) => ({
          ...prev,
          status: prev.content.trim() ? "stopped" : "stopped",
        }));
        return;
      }
      updateMessage(convId, assistantId, {
        status: "error",
        error:
          (err as Error)?.message || "Request failed. Please try again.",
      });
    } finally {
      if (activeControllers.get(convId) === controller) {
        activeControllers.delete(convId);
      }
    }
  }

  async function send(rawText: string) {
    const text = rawText.trim();
    if (!text || isStreaming) return;

    let convId = conversationId;
    const isNew = !convId || !conversations[convId];
    if (isNew) {
      convId = createConversation(text);
    }

    const priorMessages =
      useChatStore.getState().conversations[convId!]?.messages ?? [];

    const userMsg: ChatMessage = {
      id: `u-${Date.now()}`,
      role: "user",
      content: text,
      status: "done",
    };
    appendMessage(convId!, userMsg);

    if (isNew) {
      router.replace(`/chat/${convId}`);
    }

    await runStream(convId!, text, priorMessages);
  }

  function stop() {
    if (!conversationId) return;
    const controller = activeControllers.get(conversationId);
    if (controller) {
      controller.abort();
    }
  }

  async function regenerate() {
    if (!conversationId || isStreaming) return;
    const conv = useChatStore.getState().conversations[conversationId];
    if (!conv || conv.messages.length === 0) return;

    // Find the last user message
    let lastUserIdx = -1;
    for (let i = conv.messages.length - 1; i >= 0; i--) {
      if (conv.messages[i].role === "user") {
        lastUserIdx = i;
        break;
      }
    }
    if (lastUserIdx === -1) return;

    const lastUser = conv.messages[lastUserIdx];
    const nextMsgAfterUser = conv.messages[lastUserIdx + 1];
    if (nextMsgAfterUser) {
      truncateFromMessage(conversationId, nextMsgAfterUser.id);
    }
    const historyBeforeUser = conv.messages.slice(0, lastUserIdx);
    await runStream(conversationId, lastUser.content, historyBeforeUser);
  }

  return {
    isStreaming,
    send,
    stop,
    regenerate,
  };
}
