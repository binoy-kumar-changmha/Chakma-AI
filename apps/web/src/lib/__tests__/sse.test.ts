import { describe, expect, it } from "vitest";
import { parseSSE } from "@/lib/sse";

function streamFromChunks(chunks: string[]): ReadableStream<Uint8Array> {
  const encoder = new TextEncoder();
  return new ReadableStream({
    start(controller) {
      for (const chunk of chunks) {
        controller.enqueue(encoder.encode(chunk));
      }
      controller.close();
    },
  });
}

describe("parseSSE", () => {
  it("parses split chunks across event boundaries", async () => {
    const stream = streamFromChunks([
      'event: meta\ndata: {"provider":"ol',
      'lama"}\n\nevent: del',
      'ta\ndata: {"text":"𑄟𑄪"}\n\nevent: done\ndata: {"text":"𑄟𑄪","latency_ms":12}\n\n',
    ]);

    const events = [];
    for await (const ev of parseSSE(stream)) {
      events.push(ev);
    }

    expect(events).toEqual([
      { event: "meta", data: '{"provider":"ollama"}' },
      { event: "delta", data: '{"text":"𑄟𑄪"}' },
      { event: "done", data: '{"text":"𑄟𑄪","latency_ms":12}' },
    ]);
  });

  it("normalizes CRLF and skips comment lines", async () => {
    const stream = streamFromChunks([
      ": keepalive\r\nevent: delta\r\ndata: {\"text\":\"hi\"}\r\n\r\n",
    ]);

    const events = [];
    for await (const ev of parseSSE(stream)) {
      events.push(ev);
    }

    expect(events).toEqual([{ event: "delta", data: '{"text":"hi"}' }]);
  });

  it("flushes trailing event without final double newline", async () => {
    const stream = streamFromChunks(['event: error\ndata: {"message":"boom"}']);

    const events = [];
    for await (const ev of parseSSE(stream)) {
      events.push(ev);
    }

    expect(events).toEqual([{ event: "error", data: '{"message":"boom"}' }]);
  });
});
