import { isProtectedElement } from "./security";

export interface CapturedAssistantMessage {
  adapterId: string;
  sourceId: string;
  messageId: string;
  text: string;
}

export interface SiteAdapter {
  readonly id: string;
  readonly sourceId: string;
  readonly hostnames: readonly string[];
  /** Returns completed assistant responses only (skips streaming/in-progress turns & user turns). */
  extractCompletedResponses(root: ParentNode): CapturedAssistantMessage[];
}

function safeText(el: Element): string {
  if (isProtectedElement(el)) return "";
  // Exclude hidden reasoning / thinking blocks if annotated by site UI
  const clone = el.cloneNode(true) as Element;
  clone
    .querySelectorAll("input, textarea, [type='password'], [data-reasoning='true'], details.reasoning")
    .forEach((node) => node.remove());
  return (clone.textContent ?? "").replace(/\s+/g, " ").trim();
}

/** Isolated ChatGPT Web adapter (chatgpt.com / chat.openai.com). */
export const ChatGptWebAdapter: SiteAdapter = {
  id: "chatgpt-web",
  sourceId: "chatgpt-web",
  hostnames: ["chatgpt.com", "chat.openai.com"],
  extractCompletedResponses(root: ParentNode): CapturedAssistantMessage[] {
    const results: CapturedAssistantMessage[] = [];
    const nodes = root.querySelectorAll("[data-message-author-role='assistant']");
    nodes.forEach((node, idx) => {
      // Skip streaming messages still generating tokens
      if (
        node.getAttribute("data-streaming") === "true" ||
        node.querySelector(".result-streaming, [data-testid='stop-button']")
      ) {
        return;
      }
      const text = safeText(node);
      if (!text) return;
      const msgId = node.getAttribute("data-message-id") ?? `chatgpt_${idx}_${text.length}`;
      results.push({ adapterId: this.id, sourceId: this.sourceId, messageId: msgId, text });
    });
    return results;
  },
};

/** Isolated Claude Web adapter (claude.ai). */
export const ClaudeWebAdapter: SiteAdapter = {
  id: "claude-web",
  sourceId: "claude-web",
  hostnames: ["claude.ai"],
  extractCompletedResponses(root: ParentNode): CapturedAssistantMessage[] {
    const results: CapturedAssistantMessage[] = [];
    const nodes = root.querySelectorAll("[data-testid='assistant-message'], .font-claude-message");
    nodes.forEach((node, idx) => {
      if (node.getAttribute("data-is-streaming") === "true") return;
      const text = safeText(node);
      if (!text) return;
      const msgId = node.getAttribute("data-message-id") ?? `claude_${idx}_${text.length}`;
      results.push({ adapterId: this.id, sourceId: this.sourceId, messageId: msgId, text });
    });
    return results;
  },
};

/** Isolated Gemini Web adapter (gemini.google.com). */
export const GeminiWebAdapter: SiteAdapter = {
  id: "gemini-web",
  sourceId: "gemini-web",
  hostnames: ["gemini.google.com"],
  extractCompletedResponses(root: ParentNode): CapturedAssistantMessage[] {
    const results: CapturedAssistantMessage[] = [];
    const nodes = root.querySelectorAll("model-response, [data-response-author='model']");
    nodes.forEach((node, idx) => {
      if (node.getAttribute("data-streaming") === "true") return;
      const text = safeText(node);
      if (!text) return;
      const msgId = node.getAttribute("data-response-id") ?? `gemini_${idx}_${text.length}`;
      results.push({ adapterId: this.id, sourceId: this.sourceId, messageId: msgId, text });
    });
    return results;
  },
};

export const SITE_ADAPTERS: readonly SiteAdapter[] = [
  ChatGptWebAdapter,
  ClaudeWebAdapter,
  GeminiWebAdapter,
];

export function resolveAdapterForHost(hostname: string): SiteAdapter | null {
  const clean = hostname.trim().toLowerCase();
  return SITE_ADAPTERS.find((a) => a.hostnames.includes(clean)) ?? null;
}

/**
 * Isolated per-tab response deduplicator ensuring a completed AI response is spoken
 * exactly once even when MutationObserver fires repeatedly.
 */
export class ResponseDeduplicator {
  private seen = new Set<string>();

  constructor(private readonly maxEntries = 200) {}

  filterNew(messages: readonly CapturedAssistantMessage[]): CapturedAssistantMessage[] {
    const fresh: CapturedAssistantMessage[] = [];
    for (const msg of messages) {
      const key = `${msg.adapterId}:${msg.messageId}:${msg.text.slice(0, 64)}`;
      if (this.seen.has(key)) continue;
      this.seen.add(key);
      if (this.seen.size > this.maxEntries) {
        const first = this.seen.values().next().value;
        if (first) this.seen.delete(first);
      }
      fresh.push(msg);
    }
    return fresh;
  }
}
