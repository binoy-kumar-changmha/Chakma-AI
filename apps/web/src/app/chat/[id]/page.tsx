import { Suspense } from "react";
import { ChatView } from "@/components/chat/ChatView";

async function ChatPageInner({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  return <ChatView conversationId={id} />;
}

export default function ChatPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  return (
    <Suspense fallback={<div className="h-dvh w-full bg-background" />}>
      <ChatPageInner params={params} />
    </Suspense>
  );
}
