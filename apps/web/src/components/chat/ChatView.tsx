"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { PanelLeft, SquarePen } from "lucide-react";
import { Composer } from "@/components/chat/Composer";
import { EmptyState } from "@/components/chat/EmptyState";
import { MessageList } from "@/components/chat/MessageList";
import { Sidebar } from "@/components/sidebar/Sidebar";
import { DatasetExplorerDialog } from "@/components/tools/DatasetExplorerDialog";
import { ScriptConverterDialog } from "@/components/tools/ScriptConverterDialog";
import { SettingsDialog } from "@/components/tools/SettingsDialog";
import { useChatStream } from "@/hooks/use-chat-stream";
import { getConfig, getConversation } from "@/lib/api";
import type { AppConfig } from "@/lib/types";

type ToolKind = "convert" | "dataset" | "settings" | null;

export function ChatView({
  conversationId,
}: {
  conversationId: string | null;
}) {
  const router = useRouter();
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [activeTool, setActiveTool] = useState<ToolKind>(null);
  const [config, setConfig] = useState<AppConfig | null>(null);

  const conversationQuery = useQuery({
    queryKey: ["conversation", conversationId],
    queryFn: () => getConversation(conversationId!),
    enabled: Boolean(conversationId),
    retry: false,
  });

  const conversation = conversationQuery.data;
  const messages = conversation?.messages ?? [];

  const { isStreaming, send, stop, regenerate } = useChatStream(conversationId);

  const refreshConfig = useCallback(async () => {
    try {
      const data = await getConfig();
      setConfig(data);
    } catch {
      // ignore if backend is still starting
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    getConfig()
      .then((d) => {
        if (!cancelled) setConfig(d);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, []);

  const handleNewChat = useCallback(() => {
    router.push("/");
  }, [router]);

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (
        (e.metaKey || e.ctrlKey) &&
        e.shiftKey &&
        e.key.toLowerCase() === "o"
      ) {
        e.preventDefault();
        handleNewChat();
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [handleNewChat]);

  const notFound = Boolean(conversationId && conversationQuery.isError);
  const isLoadingConv = Boolean(
    conversationId && conversationQuery.isLoading && !conversation
  );

  return (
    <div className="flex h-dvh w-full overflow-hidden bg-background text-foreground">
      <Sidebar
        isOpen={sidebarOpen}
        activeConversationId={conversationId}
        onClose={() => setSidebarOpen(false)}
        onNewChat={handleNewChat}
        onOpenTool={(tool) => setActiveTool(tool)}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-13 shrink-0 items-center justify-between border-b border-white/5 px-4">
          <div className="flex min-w-0 items-center gap-2">
            <button
              type="button"
              onClick={() => setSidebarOpen((v) => !v)}
              aria-label="Toggle menu"
              className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-lg text-muted-foreground hover:bg-card hover:text-foreground transition-colors"
            >
              <PanelLeft className="h-5 w-5" />
            </button>
            <span className="truncate text-[15px] font-semibold tracking-tight text-foreground">
              {conversation?.title || "Chakma AI"}
            </span>
          </div>

          <button
            type="button"
            onClick={handleNewChat}
            aria-label="New chat"
            title="New chat (⌘⇧O)"
            className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-lg text-muted-foreground hover:bg-card hover:text-foreground transition-colors"
          >
            <SquarePen className="h-5 w-5" />
          </button>
        </header>

        {notFound ? (
          <div className="flex flex-1 flex-col items-center justify-center gap-3 px-4 text-center">
            <p className="text-sm text-muted-foreground">
              Conversation not found.
            </p>
            <button
              type="button"
              onClick={handleNewChat}
              className="rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:opacity-90"
            >
              Start a new chat
            </button>
          </div>
        ) : isLoadingConv ? (
          <div className="flex flex-1 items-center justify-center text-sm text-muted-foreground">
            Loading conversation...
          </div>
        ) : messages.length === 0 ? (
          <EmptyState onSelectPrompt={(prompt) => void send(prompt)} />
        ) : (
          <MessageList
            messages={messages}
            isStreaming={isStreaming}
            onRegenerate={() => void regenerate()}
          />
        )}

        <Composer
          config={config}
          isStreaming={isStreaming}
          onSend={(text) => void send(text)}
          onStop={stop}
        />
      </div>

      <ScriptConverterDialog
        open={activeTool === "convert"}
        onOpenChange={(open) => setActiveTool(open ? "convert" : null)}
      />
      <DatasetExplorerDialog
        open={activeTool === "dataset"}
        onOpenChange={(open) => setActiveTool(open ? "dataset" : null)}
      />
      <SettingsDialog
        open={activeTool === "settings"}
        onOpenChange={(open) => setActiveTool(open ? "settings" : null)}
        config={config}
        onRefreshConfig={refreshConfig}
      />
    </div>
  );
}
