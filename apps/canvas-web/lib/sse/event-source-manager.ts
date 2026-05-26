/**
 * SSE EventSource manager — single connection per session.
 * Handles auto-reconnect with exponential backoff.
 */

type SSEEventHandler = (event: MessageEvent) => void;

interface SSEManagerOptions {
  url: string;
  onMessage: SSEEventHandler;
  onError?: (event: Event) => void;
  maxRetries?: number;
}

export class EventSourceManager {
  private eventSource: EventSource | null = null;
  private retryCount = 0;
  private maxRetries: number;
  private url: string;
  private onMessage: SSEEventHandler;
  private onError?: (event: Event) => void;

  constructor(options: SSEManagerOptions) {
    this.url = options.url;
    this.onMessage = options.onMessage;
    this.onError = options.onError;
    this.maxRetries = options.maxRetries ?? 5;
  }

  connect(): void {
    this.eventSource = new EventSource(this.url);

    this.eventSource.onmessage = (event) => {
      this.retryCount = 0;
      this.onMessage(event);
    };

    this.eventSource.onerror = (event) => {
      this.onError?.(event);
      this.eventSource?.close();

      if (this.retryCount < this.maxRetries) {
        const delay = Math.min(1000 * 2 ** this.retryCount, 30_000);
        this.retryCount++;
        setTimeout(() => this.connect(), delay);
      }
    };
  }

  disconnect(): void {
    this.eventSource?.close();
    this.eventSource = null;
    this.retryCount = 0;
  }
}
