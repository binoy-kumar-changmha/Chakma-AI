"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Check,
  Database,
  Languages,
  MoreHorizontal,
  Pencil,
  Settings,
  SquarePen,
  Trash2,
  X,
} from "lucide-react";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Input } from "@/components/ui/input";
import {
  deleteConversation,
  listConversations,
  renameConversation,
} from "@/lib/api";
import type { ConversationSummary } from "@/lib/types";

interface SidebarProps {
  isOpen: boolean;
  activeConversationId: string | null;
  onClose: () => void;
  onNewChat: () => void;
  onOpenTool: (tool: "convert" | "dataset" | "settings") => void;
}

function groupConversations(
  items: ConversationSummary[],
  startOfToday: number | null
) {
  if (startOfToday === null || items.length === 0) return [];
  const sevenDaysAgo = startOfToday - 7 * 24 * 60 * 60 * 1000;

  const today: ConversationSummary[] = [];
  const week: ConversationSummary[] = [];
  const older: ConversationSummary[] = [];

  for (const conv of items) {
    const updatedMs = Date.parse(conv.updated_at);
    if (updatedMs >= startOfToday) {
      today.push(conv);
    } else if (updatedMs >= sevenDaysAgo) {
      week.push(conv);
    } else {
      older.push(conv);
    }
  }

  return [
    { label: "Today", items: today },
    { label: "Previous 7 days", items: week },
    { label: "Older", items: older },
  ].filter((g) => g.items.length > 0);
}

export function Sidebar({
  isOpen,
  activeConversationId,
  onClose,
  onNewChat,
  onOpenTool,
}: SidebarProps) {
  const router = useRouter();
  const queryClient = useQueryClient();

  const { data: conversations = [] } = useQuery({
    queryKey: ["conversations"],
    queryFn: listConversations,
  });

  const [editingId, setEditingId] = useState<string | null>(null);
  const [editingTitle, setEditingTitle] = useState("");
  const [startOfToday, setStartOfToday] = useState<number | null>(null);

  useEffect(() => {
    const now = new Date();
    const boundary = new Date(
      now.getFullYear(),
      now.getMonth(),
      now.getDate()
    ).getTime();
    queueMicrotask(() => setStartOfToday(boundary));
  }, []);

  const groups = groupConversations(conversations, startOfToday);

  function closeOnMobile() {
    if (typeof window !== "undefined" && window.innerWidth < 768) {
      onClose();
    }
  }

  function startRename(conv: ConversationSummary) {
    setEditingId(conv.id);
    setEditingTitle(conv.title);
  }

  async function commitRename(id: string) {
    const trimmed = editingTitle.trim();
    setEditingId(null);
    if (!trimmed) return;
    try {
      await renameConversation(id, trimmed);
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["conversations"] }),
        queryClient.invalidateQueries({ queryKey: ["conversation", id] }),
      ]);
    } catch {
      // ignore rename errors
    }
  }

  async function handleDelete(id: string) {
    try {
      await deleteConversation(id);
      queryClient.removeQueries({ queryKey: ["conversation", id] });
      await queryClient.invalidateQueries({ queryKey: ["conversations"] });
      if (activeConversationId === id) {
        router.replace("/");
      }
    } catch {
      // ignore delete errors
    }
  }

  return (
    <>
      {isOpen && (
        <div
          className="fixed inset-0 z-20 bg-black/50 md:hidden"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      <aside
        aria-label="Sidebar"
        className={`fixed inset-y-0 left-0 z-30 flex flex-col border-r border-white/10 bg-sidebar transition-all duration-200 md:static ${
          isOpen
            ? "w-64 translate-x-0 px-3 py-3 opacity-100"
            : "w-64 -translate-x-full px-3 py-3 md:pointer-events-none md:w-0 md:translate-x-0 md:overflow-hidden md:border-r-0 md:px-0 md:opacity-0"
        }`}
      >
        <div className="flex items-center justify-between px-2 pb-3">
          <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
            Chakma AI
          </span>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close sidebar"
            className="inline-flex h-8 w-8 items-center justify-center rounded-lg text-muted-foreground hover:bg-sidebar-accent hover:text-foreground transition-colors"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <button
          type="button"
          onClick={() => {
            onNewChat();
            closeOnMobile();
          }}
          className="mb-3 flex items-center justify-between rounded-lg border border-white/10 bg-[#262624] px-3 py-2 text-left text-sm font-medium text-foreground hover:bg-sidebar-accent transition-colors"
        >
          <span className="flex items-center gap-2.5 truncate">
            <SquarePen className="h-4 w-4 shrink-0 text-primary" />
            <span>New chat</span>
          </span>
          <kbd className="hidden text-[10px] text-muted-foreground sm:inline">
            ⇧⌘O
          </kbd>
        </button>

        <div className="flex-1 overflow-y-auto pr-0.5">
          {groups.length === 0 ? (
            <p className="px-2 py-4 text-xs text-muted-foreground">
              Your conversations appear here.
            </p>
          ) : (
            <div className="flex flex-col gap-4">
              {groups.map((group) => (
                <div key={group.label}>
                  <div className="mb-1 px-2 text-[11px] font-medium text-muted-foreground">
                    {group.label}
                  </div>
                  <div className="flex flex-col gap-0.5">
                    {group.items.map((conv) => {
                      const isActive = conv.id === activeConversationId;
                      if (editingId === conv.id) {
                        return (
                          <div
                            key={conv.id}
                            className="flex items-center gap-1 rounded-lg bg-sidebar-accent px-2 py-1"
                          >
                            <Input
                              value={editingTitle}
                              autoFocus
                              onChange={(e) => setEditingTitle(e.target.value)}
                              onKeyDown={(e) => {
                                if (e.key === "Enter")
                                  void commitRename(conv.id);
                                if (e.key === "Escape") setEditingId(null);
                              }}
                              className="h-7 border-white/15 bg-[#1f1e1d] px-2 text-xs"
                            />
                            <button
                              type="button"
                              onClick={() => void commitRename(conv.id)}
                              aria-label="Save title"
                              className="rounded p-1 text-emerald-400 hover:bg-white/10"
                            >
                              <Check className="h-3.5 w-3.5" />
                            </button>
                          </div>
                        );
                      }

                      return (
                        <div
                          key={conv.id}
                          className={`group flex items-center gap-1 rounded-lg px-2 py-1.5 text-sm transition-colors ${
                            isActive
                              ? "bg-sidebar-accent text-foreground"
                              : "text-muted-foreground hover:bg-sidebar-accent/60 hover:text-foreground"
                          }`}
                        >
                          <Link
                            href={`/chat/${conv.id}`}
                            onClick={closeOnMobile}
                            className="flex-1 truncate"
                          >
                            {conv.title}
                          </Link>

                          <DropdownMenu>
                            <DropdownMenuTrigger
                              aria-label="Conversation options"
                              className="inline-flex h-6 w-6 shrink-0 items-center justify-center rounded opacity-0 group-hover:opacity-100 data-popup-open:opacity-100 hover:bg-white/10"
                            >
                              <MoreHorizontal className="h-3.5 w-3.5" />
                            </DropdownMenuTrigger>
                            <DropdownMenuContent align="end">
                              <DropdownMenuItem
                                onClick={() => startRename(conv)}
                              >
                                <Pencil className="h-3.5 w-3.5" />
                                <span>Rename</span>
                              </DropdownMenuItem>
                              <DropdownMenuItem
                                variant="destructive"
                                onClick={() => void handleDelete(conv.id)}
                              >
                                <Trash2 className="h-3.5 w-3.5" />
                                <span>Delete</span>
                              </DropdownMenuItem>
                            </DropdownMenuContent>
                          </DropdownMenu>
                        </div>
                      );
                    })}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <nav className="mt-3 flex flex-col gap-1 border-t border-white/10 pt-3">
          <button
            type="button"
            onClick={() => {
              onOpenTool("convert");
              closeOnMobile();
            }}
            className="flex items-center gap-3 rounded-lg px-3 py-2 text-left text-sm font-medium text-foreground hover:bg-sidebar-accent transition-colors"
          >
            <Languages className="h-4 w-4 shrink-0 text-muted-foreground" />
            <span className="truncate">Script converter</span>
          </button>

          <button
            type="button"
            onClick={() => {
              onOpenTool("dataset");
              closeOnMobile();
            }}
            className="flex items-center gap-3 rounded-lg px-3 py-2 text-left text-sm font-medium text-foreground hover:bg-sidebar-accent transition-colors"
          >
            <Database className="h-4 w-4 shrink-0 text-muted-foreground" />
            <span className="truncate">Dataset explorer</span>
          </button>

          <button
            type="button"
            onClick={() => {
              onOpenTool("settings");
              closeOnMobile();
            }}
            className="flex items-center gap-3 rounded-lg px-3 py-2 text-left text-sm font-medium text-foreground hover:bg-sidebar-accent transition-colors"
          >
            <Settings className="h-4 w-4 shrink-0 text-muted-foreground" />
            <span className="truncate">Settings</span>
          </button>
        </nav>
      </aside>
    </>
  );
}
