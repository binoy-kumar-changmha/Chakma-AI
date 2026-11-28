"use client";

import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { ChatMessage, Conversation } from "@/lib/types";

interface ChatStoreState {
  conversations: Record<string, Conversation>;
  hasHydrated: boolean;
  setHasHydrated: (val: boolean) => void;
  createConversation: (firstMessage: string, id?: string) => string;
  appendMessage: (convId: string, msg: ChatMessage) => void;
  updateMessage: (
    convId: string,
    msgId: string,
    updater: Partial<ChatMessage> | ((prev: ChatMessage) => ChatMessage)
  ) => void;
  truncateFromMessage: (convId: string, msgId: string) => void;
  renameConversation: (convId: string, title: string) => void;
  deleteConversation: (convId: string) => void;
}

function makeTitle(text: string): string {
  const clean = text.trim().replace(/\s+/g, " ");
  if (!clean) return "New chat";
  return clean.length > 40 ? `${clean.slice(0, 40)}…` : clean;
}

export const useChatStore = create<ChatStoreState>()(
  persist(
    (set) => ({
      conversations: {},
      hasHydrated: false,
      setHasHydrated: (val) => set({ hasHydrated: val }),

      createConversation: (firstMessage, providedId) => {
        const id =
          providedId ||
          (typeof crypto !== "undefined" && crypto.randomUUID
            ? crypto.randomUUID()
            : `chat-${Date.now()}`);
        const now = Date.now();
        const conv: Conversation = {
          id,
          title: makeTitle(firstMessage),
          createdAt: now,
          updatedAt: now,
          messages: [],
        };
        set((state) => ({
          conversations: { ...state.conversations, [id]: conv },
        }));
        return id;
      },

      appendMessage: (convId, msg) =>
        set((state) => {
          const conv = state.conversations[convId];
          if (!conv) return state;
          return {
            conversations: {
              ...state.conversations,
              [convId]: {
                ...conv,
                updatedAt: Date.now(),
                messages: [...conv.messages, msg],
              },
            },
          };
        }),

      updateMessage: (convId, msgId, updater) =>
        set((state) => {
          const conv = state.conversations[convId];
          if (!conv) return state;
          return {
            conversations: {
              ...state.conversations,
              [convId]: {
                ...conv,
                updatedAt: Date.now(),
                messages: conv.messages.map((m) =>
                  m.id === msgId
                    ? typeof updater === "function"
                      ? updater(m)
                      : { ...m, ...updater }
                    : m
                ),
              },
            },
          };
        }),

      truncateFromMessage: (convId, msgId) =>
        set((state) => {
          const conv = state.conversations[convId];
          if (!conv) return state;
          const idx = conv.messages.findIndex((m) => m.id === msgId);
          if (idx === -1) return state;
          return {
            conversations: {
              ...state.conversations,
              [convId]: {
                ...conv,
                updatedAt: Date.now(),
                messages: conv.messages.slice(0, idx),
              },
            },
          };
        }),

      renameConversation: (convId, title) =>
        set((state) => {
          const conv = state.conversations[convId];
          if (!conv) return state;
          const trimmed = title.trim();
          if (!trimmed) return state;
          return {
            conversations: {
              ...state.conversations,
              [convId]: { ...conv, title: trimmed, updatedAt: Date.now() },
            },
          };
        }),

      deleteConversation: (convId) =>
        set((state) => {
          if (!state.conversations[convId]) return state;
          const next = { ...state.conversations };
          delete next[convId];
          return { conversations: next };
        }),
    }),
    {
      name: "chakma-ai-chats-v1",
      partialize: (state) => ({ conversations: state.conversations }),
      onRehydrateStorage: () => (state) => {
        state?.setHasHydrated(true);
      },
    }
  )
);
