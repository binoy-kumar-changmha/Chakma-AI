"use client";

import { useRouter } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  createConversation,
  getConversation,
  truncateConversation,
} from "@/lib/api";
import { parseSSE } from "@/lib/sse";
import type {
  ChatMessage,
  Conversation,
  ConversationSummary,
  MessageMeta,
} from "@/lib/types";
import { useSettingsStore } from "@/stores/settings-store";

const activeControllers = new Map<string, AbortController>();

function makeTitle(text: string): string {
  const clean = text.trim().replace(/\s+/g, " ");
  if (!clean) return "New chat";
  return clean.length > 40 ? `${clean.slice(0, 40)}…` : clean;
}

export function useChatStream(conversationId: string | null) {
  const router = useRouter();
  const queryClient = useQueryClient();

  const provider = useSettingsStore((s) => s.provider);
  const outputScript = useSettingsStore((s) => s.outputScript);

  const { data: conversation } = useQuery({
    queryKey: ["conversation", conversationId],
    queryFn: () => getConversation(conversationId!),
    enabled: Boolean(conversationId),
    retry: false,
  });

  const isStreaming = Boolean(
    conversation?.messages.some((m) => m.status === "streaming")
  );

  function updateConversationCache(
    convId: string,
    updater: (prev: Conversation) => Conversation
  ) {
    queryClient.setQueryData<Conversation>(["conversation", convId], (prev) => {
      if (!prev) return prev;
      return updater(prev);
    });
  }

  function updateMessageInCache(
    convId: string,
    msgId: string,
    updater: Partial<ChatMessage> | ((prev: ChatMessage) => ChatMessage)
  ) {
    updateConversationCache(convId, (prev) => ({
      ...prev,
      updated_at: new Date().toISOString(),
      messages: prev.messages.map((m) =>
        m.id === msgId
          ? typeof updater === "function"
            ? updater(m)
            : { ...m, ...updater }
          : m
      ),
    }));
  }

  async function runStream(
    convId: string,
    userText: string,
    historyMessages: ChatMessage[],
    options?: { skipSaveUser?: boolean }
  ) {
    const existingController = activeControllers.get(convId);
    if (existingController) existingController.abort();

    const controller = new AbortController();
    activeControllers.set(convId, controller);

    const assistantId = `a-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
    updateConversationCache(convId, (prev) => ({
      ...prev,
      updated_at: new Date().toISOString(),
      messages: [
        ...prev.messages,
        {
          id: assistantId,
          role: "assistant",
          content: "",
          status: "streaming",
        },
      ],
    }));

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
          conversation_id: convId,
          skip_save_user: Boolean(options?.skipSaveUser),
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
          updateMessageInCache(convId, assistantId, { meta: parsed });
        } else if (ev.event === "delta") {
          const parsed = JSON.parse(ev.data) as { text: string };
          updateMessageInCache(convId, assistantId, (prev) => ({
            ...prev,
            content: prev.content + (parsed.text || ""),
          }));
        } else if (ev.event === "done") {
          const parsed = JSON.parse(ev.data) as {
            text: string;
            latency_ms?: number;
            message_id?: string;
          };
          updateMessageInCache(convId, assistantId, (prev) => ({
            ...prev,
            id: parsed.message_id || prev.id,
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
          updateMessageInCache(convId, assistantId, {
            status: "error",
            error: parsed.message || "Streaming error.",
          });
        }
      }

      updateMessageInCache(convId, assistantId, (prev) =>
        prev.status === "streaming" ? { ...prev, status: "done" } : prev
      );
    } catch (err) {
      if ((err as Error)?.name === "AbortError") {
        updateMessageInCache(convId, assistantId, (prev) => ({
          ...prev,
          status: "stopped",
        }));
        return;
      }
      updateMessageInCache(convId, assistantId, {
        status: "error",
        error:
          (err as Error)?.message || "Request failed. Please try again.",
      });
    } finally {
      if (activeControllers.get(convId) === controller) {
        activeControllers.delete(convId);
      }
      void queryClient.invalidateQueries({ queryKey: ["conversations"] });
      void queryClient.invalidateQueries({ queryKey: ["conversation", convId] });
    }
  }

  async function send(rawText: string) {
    const text = rawText.trim();
    if (!text || isStreaming) return;

    let convId = conversationId;
    let isNew = false;

    if (!convId) {
      isNew = true;
      const created = await createConversation(makeTitle(text));
      convId = created.id;
      queryClient.setQueryData<Conversation>(
        ["conversation", convId],
        created
      );
      queryClient.setQueryData<ConversationSummary[]>(
        ["conversations"],
        (prev) => {
          const summary: ConversationSummary = {
            id: created.id,
            title: created.title,
            created_at: created.created_at,
            updated_at: created.updated_at,
            message_count: 0,
          };
          return prev ? [summary, ...prev] : [summary];
        }
      );
    }

    const priorMessages =
      queryClient.getQueryData<Conversation>(["conversation", convId])
        ?.messages ?? [];

    const userMsg: ChatMessage = {
      id: `u-${Date.now()}`,
      role: "user",
      content: text,
      status: "done",
    };

    updateConversationCache(convId, (prev) => ({
      ...prev,
      updated_at: new Date().toISOString(),
      messages: [...prev.messages, userMsg],
    }));

    if (isNew) {
      router.replace(`/chat/${convId}`);
    }

    await runStream(convId, text, priorMessages);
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
    const conv = queryClient.getQueryData<Conversation>([
      "conversation",
      conversationId,
    ]);
    if (!conv || conv.messages.length === 0) return;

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
      await truncateConversation(conversationId, nextMsgAfterUser.id).catch(
        () => {}
      );
      updateConversationCache(conversationId, (prev) => ({
        ...prev,
        messages: prev.messages.slice(0, lastUserIdx + 1),
      }));
    }

    const historyBeforeUser = conv.messages.slice(0, lastUserIdx);
    await runStream(conversationId, lastUser.content, historyBeforeUser, {
      skipSaveUser: true,
    });
  }

  return {
    isStreaming,
    send,
    stop,
    regenerate,
  };
}
