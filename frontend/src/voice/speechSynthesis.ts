// Google Cloud Text-to-Speech & Web Speech API Synthesis Manager
import { fetchGoogleTTSAudio } from "../services/api";
import { getSharedAudioContext } from "./speechRecognition";

export const DEFAULT_TTS_LANGUAGE = "ml-IN";
export const DEFAULT_TTS_VOICE = "ml-IN-Standard-A";

export class SpeechSynthesisManager {
  private synth: SpeechSynthesis | null = null;
  private selectedVoice: SpeechSynthesisVoice | null = null;
  private isCurrentlyActive: boolean = false;
  private currentAudioElement: HTMLAudioElement | null = null;
  private currentSourceNode: AudioBufferSourceNode | null = null;
  private currentUtteranceId: number = 0;

  constructor() {
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      this.synth = window.speechSynthesis;
      this.loadVoices();
      if (this.synth.onvoiceschanged !== undefined) {
        this.synth.onvoiceschanged = () => this.loadVoices();
      }
    }
  }

  private loadVoices() {
    if (!this.synth) return;
    const voices = this.synth.getVoices();
    if (voices.length > 0) {
      this.selectedVoice =
        voices.find(v => v.lang.toLowerCase().includes("ml") || v.name.toLowerCase().includes("malayalam")) ||
        voices.find(v => v.lang.includes("en-IN") && (v.name.includes("Google") || v.name.includes("Natural") || v.name.includes("Neerja") || v.name.includes("Prabhat"))) ||
        voices.find(v => v.lang.startsWith("en") && (v.name.includes("Google") || v.name.includes("Natural") || v.name.includes("Samantha") || v.name.includes("Jenny") || v.name.includes("Daniel"))) ||
        voices.find(v => v.lang.startsWith("en")) ||
        voices[0];
    }
  }

  public isSupported(): boolean {
    return true;
  }

  /**
   * Speaks text using Google Cloud TTS Neural audio stream with fallback to Web Speech API.
   */
  public async speak(
    text: string,
    onStart?: () => void,
    onEnd?: () => void,
    rate: number = 1.05
  ): Promise<void> {
    if (!text || !text.trim()) {
      this.isCurrentlyActive = false;
      if (onStart) onStart();
      if (onEnd) setTimeout(onEnd, 50);
      return;
    }

    const cleanText = text.trim();
    const utteranceId = ++this.currentUtteranceId;

    console.log(`[TTS DEBUG] speak() called (id=${utteranceId}): "${cleanText}"`);

    // Clean up any existing playback before starting new utterance
    this.cancelInternal();
    this.isCurrentlyActive = true;

    // Detect language code (default to ml-IN for Malayalam kiosk)
    const isMalayalam = /[\u0D00-\u0D7F]/.test(cleanText) || !/[a-zA-Z]/.test(cleanText);
    const langCode = isMalayalam ? "ml-IN" : "en-IN";

    // 1. Primary Engine: Google Cloud TTS Stream via Backend -> Native HTML5 Audio
    try {
      console.log(`[TTS DEBUG] Requesting Google TTS audio (id=${utteranceId}): "${cleanText}" (${langCode})`);
      const audioBlob = await fetchGoogleTTSAudio(cleanText, langCode);

      if (this.currentUtteranceId !== utteranceId) {
        console.log(`[TTS DEBUG] Utterance ${utteranceId} superseded during fetch, ignoring`);
        return;
      }

      if (audioBlob && audioBlob.size > 500) {
        console.log(`[TTS DEBUG] Google TTS audio received (id=${utteranceId}): ${audioBlob.size} bytes`);
        const audioUrl = URL.createObjectURL(audioBlob);
        const audio = new Audio(audioUrl);
        this.currentAudioElement = audio;
        audio.preload = "auto";
        audio.playbackRate = isMalayalam ? 1.05 : rate;

        let hasEnded = false;
        const safeEnd = () => {
          if (!hasEnded && this.currentUtteranceId === utteranceId) {
            hasEnded = true;
            this.currentAudioElement = null;
            URL.revokeObjectURL(audioUrl);
            setTimeout(() => {
              if (this.currentUtteranceId === utteranceId) {
                this.isCurrentlyActive = false;
                console.log(`[TTS DEBUG] Google TTS playback completed (id=${utteranceId}) -> unlocking mic`);
                if (onEnd) onEnd();
              }
            }, 120);
          }
        };

        audio.onplay = () => {
          if (this.currentUtteranceId === utteranceId) {
            this.isCurrentlyActive = true;
            console.log(`[TTS DEBUG] Google TTS onplay fired (id=${utteranceId}): "${cleanText}"`);
            if (onStart) onStart();
          }
        };

        audio.onended = () => {
          console.log(`[TTS DEBUG] Google TTS onended fired (id=${utteranceId})`);
          safeEnd();
        };

        audio.onerror = (e) => {
          console.warn(`[TTS DEBUG] Google audio onerror (id=${utteranceId}):`, e);
          safeEnd();
        };

        // Safety timeout in case browser event drops
        const timeoutMs = Math.max(4000, cleanText.length * 120 + 2000);
        setTimeout(() => {
          if (!hasEnded && this.currentUtteranceId === utteranceId && this.currentAudioElement === audio) {
            console.log(`[TTS DEBUG] Safety timeout fired (id=${utteranceId}) -> finalizing speech`);
            safeEnd();
          }
        }, timeoutMs);

        console.log(`[TTS DEBUG] Calling audio.play() (id=${utteranceId})`);
        try {
          await audio.play();
          console.log(`[TTS DEBUG] audio.play() succeeded (id=${utteranceId})`);
          return;
        } catch (playErr: any) {
          console.warn(`[TTS DEBUG] audio.play() rejected (id=${utteranceId}):`, playErr);
          // Fallback to WebAudio decoding
          try {
            await this.playViaWebAudio(audioBlob, cleanText, isMalayalam, rate, utteranceId, onStart, safeEnd);
            return;
          } catch (webAudioErr) {
            console.warn(`[TTS DEBUG] WebAudio fallback failed (id=${utteranceId}):`, webAudioErr);
          }
        }
      }
    } catch (googleErr) {
      console.warn(`[TTS DEBUG] Google TTS service unavailable (id=${utteranceId}), falling back to Web Speech API:`, googleErr);
    }

    if (this.currentUtteranceId !== utteranceId) return;

    // 2. Secondary Fallback: Browser Web Speech API
    this.playViaWebSpeech(cleanText, langCode, rate, utteranceId, onStart, onEnd);
  }

  private async playViaWebAudio(
    audioBlob: Blob,
    _text: string,
    isMalayalam: boolean,
    rate: number,
    utteranceId: number,
    onStart?: () => void,
    onEnd?: () => void
  ): Promise<void> {
    const ctx = getSharedAudioContext();
    if (!ctx || ctx.state === "closed") throw new Error("AudioContext not available");

    if (ctx.state === "suspended") {
      await ctx.resume().catch(() => {});
    }

    const arrayBuffer = await audioBlob.arrayBuffer();
    let audioBuffer: AudioBuffer;
    try {
      audioBuffer = await ctx.decodeAudioData(arrayBuffer.slice(0));
    } catch {
      audioBuffer = await new Promise<AudioBuffer>((resolve, reject) => {
        ctx.decodeAudioData(arrayBuffer.slice(0), resolve, reject);
      });
    }

    if (this.currentUtteranceId !== utteranceId) return;

    const source = ctx.createBufferSource();
    source.buffer = audioBuffer;
    if (rate && rate !== 1.0) {
      source.playbackRate.value = isMalayalam ? 1.05 : rate;
    }
    source.connect(ctx.destination);
    this.currentSourceNode = source;

    let hasEnded = false;
    const safeEnd = () => {
      if (!hasEnded && this.currentUtteranceId === utteranceId) {
        hasEnded = true;
        this.currentSourceNode = null;
        setTimeout(() => {
          if (this.currentUtteranceId === utteranceId) {
            this.isCurrentlyActive = false;
            console.log(`[TTS DEBUG] WebAudio playback completed (id=${utteranceId})`);
            if (onEnd) onEnd();
          }
        }, 120);
      }
    };

    source.onended = () => safeEnd();

    this.isCurrentlyActive = true;
    console.log(`[TTS DEBUG] WebAudio source.start(0) (id=${utteranceId})`);
    if (onStart) onStart();
    source.start(0);

    setTimeout(() => {
      if (!hasEnded && this.currentUtteranceId === utteranceId && this.currentSourceNode === source) {
        safeEnd();
      }
    }, Math.max(3000, audioBuffer.duration * 1000 + 1500));
  }

  private playViaWebSpeech(
    text: string,
    langCode: string,
    rate: number,
    utteranceId: number,
    onStart?: () => void,
    onEnd?: () => void
  ): void {
    if (!this.synth) {
      this.isCurrentlyActive = false;
      if (onStart) onStart();
      if (onEnd) onEnd();
      return;
    }

    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = langCode;
    if (!this.selectedVoice) {
      this.loadVoices();
    }
    if (this.selectedVoice) {
      utterance.voice = this.selectedVoice;
    }

    utterance.rate = rate;
    utterance.pitch = 1.0;
    utterance.volume = 1.0;

    let hasEnded = false;
    const safeEnd = () => {
      if (!hasEnded && this.currentUtteranceId === utteranceId) {
        hasEnded = true;
        setTimeout(() => {
          if (this.currentUtteranceId === utteranceId) {
            this.isCurrentlyActive = false;
            console.log(`[TTS DEBUG] Web Speech finished (id=${utteranceId})`);
            if (onEnd) onEnd();
          }
        }, 120);
      }
    };

    utterance.onstart = () => {
      if (this.currentUtteranceId === utteranceId) {
        this.isCurrentlyActive = true;
        console.log(`[TTS DEBUG] Web Speech onstart fired (id=${utteranceId}): "${text}"`);
        if (onStart) onStart();
      }
    };

    utterance.onend = () => safeEnd();
    utterance.onerror = () => safeEnd();

    setTimeout(() => {
      if (!hasEnded && this.currentUtteranceId === utteranceId) {
        safeEnd();
      }
    }, Math.max(2500, text.length * 90 + 1000));

    try {
      this.synth.speak(utterance);
    } catch (err) {
      console.warn(`[TTS DEBUG] Web Speech speak error (id=${utteranceId}):`, err);
      safeEnd();
    }
  }

  private cancelInternal(): void {
    if (this.currentSourceNode) {
      try {
        this.currentSourceNode.stop();
        this.currentSourceNode.disconnect();
      } catch (e) {}
      this.currentSourceNode = null;
    }
    if (this.currentAudioElement) {
      try {
        this.currentAudioElement.pause();
        this.currentAudioElement.currentTime = 0;
      } catch (e) {}
      this.currentAudioElement = null;
    }
    if (this.synth) {
      try {
        this.synth.cancel();
      } catch (e) {}
    }
  }

  public cancel(): void {
    console.log("[TTS DEBUG] TTS cancel() called");
    this.currentUtteranceId++;
    this.cancelInternal();
    this.isCurrentlyActive = false;
  }

  public isSpeaking(): boolean {
    return this.isCurrentlyActive;
  }
}

export const speechSynthesizer = new SpeechSynthesisManager();
