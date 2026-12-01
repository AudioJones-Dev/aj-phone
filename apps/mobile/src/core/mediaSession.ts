export type RemoteMediaCommand = "play" | "pause" | "stop" | "skip";

export interface NowPlayingMetadata {
  title: string;
  artist: string; // Agent or source label (never confidential body text)
  isApproval: boolean;
}

/**
 * Abstraction over Android Media3 (MediaSessionService) and
 * iOS AVFoundation (MPNowPlayingInfoCenter + MPRemoteCommandCenter).
 */
export interface PlatformMediaSession {
  updateNowPlaying(meta: NowPlayingMetadata): void;
  setPlaybackState(state: "idle" | "speaking" | "paused" | "muted"): void;
  onRemoteCommand(handler: (command: RemoteMediaCommand) => void): () => void;
}

export class InMemoryMediaSession implements PlatformMediaSession {
  public lastNowPlaying: NowPlayingMetadata | null = null;
  public lastState: "idle" | "speaking" | "paused" | "muted" = "idle";
  private listeners = new Set<(command: RemoteMediaCommand) => void>();

  updateNowPlaying(meta: NowPlayingMetadata): void {
    this.lastNowPlaying = meta;
  }

  setPlaybackState(state: "idle" | "speaking" | "paused" | "muted"): void {
    this.lastState = state;
  }

  onRemoteCommand(handler: (command: RemoteMediaCommand) => void): () => void {
    this.listeners.add(handler);
    return () => this.listeners.delete(handler);
  }

  emitRemoteCommand(command: RemoteMediaCommand): void {
    for (const listener of this.listeners) {
      listener(command);
    }
  }
}
