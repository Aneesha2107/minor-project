import "@testing-library/jest-dom";
import { TextDecoder, TextEncoder } from "node:util";

// React 19 requires this flag for `act` to work outside of React's own tests.
(globalThis as unknown as { IS_REACT_ACT_ENVIRONMENT: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

// jsdom does not provide TextEncoder/TextDecoder, which React's server build uses.
if (typeof (globalThis as { TextEncoder?: unknown }).TextEncoder === "undefined") {
  (globalThis as unknown as { TextEncoder: unknown }).TextEncoder = TextEncoder;
}
if (typeof (globalThis as { TextDecoder?: unknown }).TextDecoder === "undefined") {
  (globalThis as unknown as { TextDecoder: unknown }).TextDecoder = TextDecoder;
}

// jsdom does not provide MessageChannel, which React's server build uses to
// schedule work. A minimal connected pair is enough for renderToString.
class MessagePortPolyfill {
  onmessage: ((event: MessageEvent) => void) | null = null;
  private peer: MessagePortPolyfill | null = null;
  private listeners: Array<(event: MessageEvent) => void> = [];

  postMessage(data: unknown) {
    const peer = this.peer;
    if (!peer) return;
    const event = { data } as MessageEvent;
    queueMicrotask(() => {
      peer.onmessage?.(event);
      for (const listener of peer.listeners) listener(event);
    });
  }

  addEventListener(type: string, listener: (event: MessageEvent) => void) {
    if (type === "message") this.listeners.push(listener);
  }

  removeEventListener(type: string, listener: (event: MessageEvent) => void) {
    if (type === "message") this.listeners = this.listeners.filter((l) => l !== listener);
  }

  start() {}
  close() {
    this.peer = null;
  }
}

class MessageChannelPolyfill {
  port1 = new MessagePortPolyfill();
  port2 = new MessagePortPolyfill();

  constructor() {
    (this.port1 as unknown as { peer: MessagePortPolyfill }).peer = this.port2;
    (this.port2 as unknown as { peer: MessagePortPolyfill }).peer = this.port1;
  }
}

if (typeof (globalThis as { MessageChannel?: unknown }).MessageChannel === "undefined") {
  (globalThis as unknown as { MessageChannel: unknown }).MessageChannel = MessageChannelPolyfill;
}
