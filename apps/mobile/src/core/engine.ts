export type MobileEngineBackend = "sherpa-onnx-kokoro" | "native-os-tts";

export interface MobileSpeechRequest {
  requestId: string;
  text: string;
  voice: string;
  language: string;
  speed: number;
  volume: number;
}

export interface MobileSynthesisDriver {
  readonly backend: MobileEngineBackend;
  isReady(): Promise<boolean>;
  speak(request: MobileSpeechRequest): Promise<void>;
  pause(): Promise<void>;
  resume(): Promise<void>;
  stop(): Promise<void>;
}

/**
 * Coordinates local mobile TTS with automatic fallback:
 * prefers on-device Kokoro-82M via sherpa-onnx (Apache-2.0) when model weights
 * are provisioned, and seamlessly falls back to Android TextToSpeech / iOS AVSpeechSynthesizer.
 */
export class MobileSpeechEngine {
  private activeDriver: MobileSynthesisDriver | null = null;

  constructor(
    private readonly primaryKokoro: MobileSynthesisDriver,
    private readonly fallbackOsTts: MobileSynthesisDriver,
  ) {}

  async selectDriver(): Promise<MobileSynthesisDriver> {
    if (await this.primaryKokoro.isReady()) {
      return this.primaryKokoro;
    }
    return this.fallbackOsTts;
  }

  async speak(request: MobileSpeechRequest): Promise<MobileEngineBackend> {
    const driver = await this.selectDriver();
    this.activeDriver = driver;
    await driver.speak({
      ...request,
      speed: Math.max(0.5, Math.min(2.0, request.speed)),
      volume: Math.max(0.0, Math.min(1.0, request.volume)),
    });
    return driver.backend;
  }

  async pause(): Promise<void> {
    await this.activeDriver?.pause();
  }

  async resume(): Promise<void> {
    await this.activeDriver?.resume();
  }

  async stop(): Promise<void> {
    await this.activeDriver?.stop();
    this.activeDriver = null;
  }
}
