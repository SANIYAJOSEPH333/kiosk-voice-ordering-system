// Unified High-Precision Voice Activity Detection, Audio Capture & STT Pipeline
import { speechSynthesizer } from "./speechSynthesis";

export type SpeechLanguage = "ml-IN" | "en-IN";
type AudioBlobCallback = (blob: Blob) => void;
type SpeechCallback = (transcript: string, isFinal: boolean) => void;
type StatusCallback = (isListening: boolean) => void;
type ErrorCallback = (error: string) => void;
type VolumeCallback = (volume: number, peak: number, isSpeech: boolean, vadState: string) => void;

export interface AudioInputDeviceInfo {
  deviceId: string;
  label: string;
  groupId: string;
}

interface IWindowWithSpeech extends Window {
  SpeechRecognition?: any;
  webkitSpeechRecognition?: any;
  AudioContext?: any;
  webkitAudioContext?: any;
  _masterAudioEngine?: any;
  _masterScriptProcessor?: any;
  _masterSourceNode?: any;
}

export type VADState = "SILENCE" | "BACKGROUND_NOISE" | "SPEECH_DETECTED" | "SILENCE_DETECTED";

// Global Shared AudioContext Singleton
let sharedAudioContext: AudioContext | null = null;

export function getSharedAudioContext(): AudioContext | null {
  if (typeof window === "undefined") return null;
  const win = window as unknown as IWindowWithSpeech;
  const AudioCtx = win.AudioContext || win.webkitAudioContext;
  if (!AudioCtx) return null;

  if (!sharedAudioContext || sharedAudioContext.state === "closed") {
    try {
      sharedAudioContext = new AudioCtx();
    } catch (e) {
      console.warn("[AUDIO] Failed to create AudioContext:", e);
    }
  }

  if (sharedAudioContext && sharedAudioContext.state === "suspended") {
    sharedAudioContext.resume().catch(() => {});
  }

  return sharedAudioContext;
}

export async function resumeGlobalAudioContext(): Promise<void> {
  const ctx = getSharedAudioContext();
  if (ctx && ctx.state === "suspended") {
    try {
      await ctx.resume();
      console.log(`[AUDIO] Shared AudioContext resumed (state: ${ctx.state})`);
    } catch (e) {
      console.warn("[AUDIO] Could not resume AudioContext:", e);
    }
  }
}

// Ensure audio context resumes on any user click / touch gesture
if (typeof window !== "undefined") {
  const resumeOnInteraction = () => {
    resumeGlobalAudioContext();
  };
  window.addEventListener("click", resumeOnInteraction, { passive: true });
  window.addEventListener("touchstart", resumeOnInteraction, { passive: true });
  window.addEventListener("keydown", resumeOnInteraction, { passive: true });
}

/**
 * Encodes Float32Array audio samples into standard 16-bit Mono PCM WAV (RIFF header)
 */
export function encodeWAV(samples: Float32Array, sampleRate: number): Blob {
  const numChannels = 1;
  const bytesPerSample = 2; // 16-bit PCM
  const blockAlign = numChannels * bytesPerSample;
  const byteRate = sampleRate * blockAlign;
  const dataSize = samples.length * bytesPerSample;
  const buffer = new ArrayBuffer(44 + dataSize);
  const view = new DataView(buffer);

  // RIFF identifier 'RIFF'
  view.setUint8(0, 0x52);
  view.setUint8(1, 0x49);
  view.setUint8(2, 0x46);
  view.setUint8(3, 0x46);
  view.setUint32(4, 36 + dataSize, true);

  // RIFF type 'WAVE'
  view.setUint8(8, 0x57);
  view.setUint8(9, 0x41);
  view.setUint8(10, 0x56);
  view.setUint8(11, 0x45);

  // format chunk identifier 'fmt '
  view.setUint8(12, 0x66);
  view.setUint8(13, 0x6d);
  view.setUint8(14, 0x74);
  view.setUint8(15, 0x20);
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true); // PCM format
  view.setUint16(22, numChannels, true);
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, byteRate, true);
  view.setUint16(32, blockAlign, true);
  view.setUint16(34, 16, true); // 16-bit

  // data chunk identifier 'data'
  view.setUint8(36, 0x64);
  view.setUint8(37, 0x61);
  view.setUint8(38, 0x74);
  view.setUint8(39, 0x61);
  view.setUint32(40, dataSize, true);

  // Remove DC offset & calculate max peak
  let mean = 0;
  for (let i = 0; i < samples.length; i++) {
    mean += samples[i];
  }
  mean = samples.length > 0 ? mean / samples.length : 0;

  let maxAmp = 0;
  for (let i = 0; i < samples.length; i++) {
    const val = Math.abs(samples[i] - mean);
    if (val > maxAmp) maxAmp = val;
  }

  // Clean natural normalization: gentle boost for quiet speech, never blow up silence
  const gain = maxAmp >= 0.05 && maxAmp < 0.50 ? Math.min(2.5, 0.80 / maxAmp) : 1.0;

  let offset = 44;
  for (let i = 0; i < samples.length; i++, offset += 2) {
    const s = Math.max(-1, Math.min(1, (samples[i] - mean) * gain));
    view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  }

  return new Blob([view], { type: "audio/wav" });
}

/**
 * Resample Float32 audio from input sample rate to target sample rate (16kHz)
 */
export function resampleTo16k(samples: Float32Array, inputSampleRate: number): Float32Array {
  if (inputSampleRate === 16000) return samples;
  const ratio = inputSampleRate / 16000;
  const newLength = Math.round(samples.length / ratio);
  const result = new Float32Array(newLength);
  for (let i = 0; i < newLength; i++) {
    const srcIdx = i * ratio;
    const low = Math.floor(srcIdx);
    const high = Math.min(samples.length - 1, low + 1);
    const frac = srcIdx - low;
    result[i] = samples[low] * (1 - frac) + samples[high] * frac;
  }
  return result;
}

/**
 * Master Unified Audio Engine Singleton
 * Manages the single MediaStream, single AudioSource, Analyser, ScriptProcessor, MediaRecorder, and VAD Pipeline.
 */
class MasterKioskAudioEngine {
  private audioStream: MediaStream | null = null;
  private sourceNode: MediaStreamAudioSourceNode | null = null;
  private highpassFilter: BiquadFilterNode | null = null;
  private preampGainNode: GainNode | null = null;
  private analyser: AnalyserNode | null = null;
  private scriptProcessor: ScriptProcessorNode | null = null;
  private keepAliveGainNode: GainNode | null = null;
  private mediaRecorder: MediaRecorder | null = null;
  private mediaRecorderChunks: Blob[] = [];
  private animFrameId: number | null = null;

  private selectedDeviceId: string = "";
  private availableDevices: AudioInputDeviceInfo[] = [];
  private permissionStatus: "GRANTED" | "DENIED" | "PROMPT" | "UNKNOWN" = "UNKNOWN";
  private acquiringPromise: Promise<MediaStream | null> | null = null;
  private settingUpPipelinePromise: Promise<MediaStream | null> | null = null;

  // Real-time signal metrics
  private currentVolume: number = 0;
  private peakVolume: number = 0;
  private currentVADState: VADState = "SILENCE";
  private isMutedForTTS: boolean = false;
  private lastSpeechTimestamp: number = 0;
  private volumeCallbacks: Set<VolumeCallback> = new Set();

  // Recording State & Buffering
  private isRecording: boolean = false;
  private isFixedDuration: boolean = false;
  private speechDetectedDuringTurn: boolean = false;
  private pcmChunks: Float32Array[] = [];
  private totalSampleCount: number = 0;
  private chunkCount: number = 0;
  private lastBlobSize: number = 0;
  private maxPeakRecorded: number = 0;
  private sumRmsRecorded: number = 0;
  private rmsReadingCount: number = 0;
  private lastDebugLogTime: number = 0;

  private onAudioCallback: AudioBlobCallback | null = null;
  private onStatusCallback: StatusCallback | null = null;
  private onErrorCallback: ErrorCallback | null = null;
  private silenceTimer: any = null;
  private maxTurnTimer: any = null;
  private fallbackTurnTimer: any = null;

  // Calibrated thresholds for speech detection & rapid silence turn finalization
  private readonly SPEECH_ENERGY_THRESHOLD = 8;  // 8% normalized RMS
  private readonly SPEECH_PEAK_THRESHOLD = 8;    // 8% normalized Peak
  private readonly SILENCE_ENERGY_THRESHOLD = 2; // 2% normalized RMS
  private readonly SILENCE_HOLD_MS = 550;        // 550ms natural speech pause hold

  constructor() {
    if (typeof window !== "undefined") {
      const win = window as unknown as IWindowWithSpeech;
      win._masterAudioEngine = this;
      const savedId = localStorage.getItem("kiosk_preferred_mic_id");
      if (savedId) {
        this.selectedDeviceId = savedId;
      }
    }
  }

  public async enumerateInputDevices(): Promise<AudioInputDeviceInfo[]> {
    if (typeof navigator === "undefined" || !navigator.mediaDevices || !navigator.mediaDevices.enumerateDevices) {
      return [];
    }
    try {
      const devices = await navigator.mediaDevices.enumerateDevices();
      const audioInputs = devices
        .filter(d => d.kind === "audioinput")
        .map((d, index) => ({
          deviceId: d.deviceId,
          label: d.label || `Microphone ${index + 1} (${d.deviceId.slice(0, 5)}...)`,
          groupId: d.groupId,
        }));

      this.availableDevices = audioInputs;
      audioInputs.forEach(d => {
        console.log(`[MIC DEVICE] deviceId: "${d.deviceId}", label: "${d.label}"`);
      });

      // Check if selectedDeviceId is valid
      if (this.selectedDeviceId && !audioInputs.some(d => d.deviceId === this.selectedDeviceId)) {
        console.log(`[MIC] Saved device "${this.selectedDeviceId}" not found, resetting to default`);
        this.selectedDeviceId = "";
        if (typeof window !== "undefined") {
          localStorage.removeItem("kiosk_preferred_mic_id");
        }
      }

      return audioInputs;
    } catch (e) {
      console.warn("[MIC] Could not enumerate devices:", e);
      return [];
    }
  }

  public getAvailableDevices(): AudioInputDeviceInfo[] {
    return this.availableDevices;
  }

  public getSelectedDeviceId(): string {
    return this.selectedDeviceId;
  }

  public async setSelectedDeviceId(deviceId: string): Promise<MediaStream | null> {
    console.log(`[MIC] Selecting device: "${deviceId}"`);
    this.selectedDeviceId = deviceId;
    if (typeof window !== "undefined") {
      if (deviceId) {
        localStorage.setItem("kiosk_preferred_mic_id", deviceId);
      } else {
        localStorage.removeItem("kiosk_preferred_mic_id");
      }
    }
    this.teardownPipeline();
    return this.setupPipeline();
  }

  public teardownPipeline(): void {
    if (this.animFrameId) {
      cancelAnimationFrame(this.animFrameId);
      this.animFrameId = null;
    }
    if (this.silenceTimer) {
      clearTimeout(this.silenceTimer);
      this.silenceTimer = null;
    }
    if (this.maxTurnTimer) {
      clearTimeout(this.maxTurnTimer);
      this.maxTurnTimer = null;
    }
    if (this.fallbackTurnTimer) {
      clearTimeout(this.fallbackTurnTimer);
      this.fallbackTurnTimer = null;
    }
    if (this.mediaRecorder && this.mediaRecorder.state !== "inactive") {
      try {
        this.mediaRecorder.stop();
      } catch (e) {}
      this.mediaRecorder = null;
    }
    if (this.sourceNode) {
      try { this.sourceNode.disconnect(); } catch (e) {}
      this.sourceNode = null;
    }
    if (this.highpassFilter) {
      try { this.highpassFilter.disconnect(); } catch (e) {}
      this.highpassFilter = null;
    }
    if (this.preampGainNode) {
      try { this.preampGainNode.disconnect(); } catch (e) {}
      this.preampGainNode = null;
    }
    if (this.scriptProcessor) {
      try { this.scriptProcessor.disconnect(); } catch (e) {}
      this.scriptProcessor = null;
    }
    if (this.analyser) {
      try { this.analyser.disconnect(); } catch (e) {}
      this.analyser = null;
    }
    if (this.keepAliveGainNode) {
      try { this.keepAliveGainNode.disconnect(); } catch (e) {}
      this.keepAliveGainNode = null;
    }
    if (this.audioStream) {
      this.audioStream.getTracks().forEach(t => t.stop());
      this.audioStream = null;
    }
    this.currentVolume = 0;
    this.peakVolume = 0;
    this.currentVADState = "SILENCE";
  }

  public async acquireMicrophone(): Promise<MediaStream | null> {
    if (typeof navigator === "undefined" || !navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      console.error("[MIC] navigator.mediaDevices.getUserMedia is not available");
      this.permissionStatus = "DENIED";
      return null;
    }

    // 1. Return active live stream if already available
    if (this.audioStream && this.audioStream.active) {
      const activeTracks = this.audioStream.getAudioTracks().filter(t => t.readyState === "live");
      if (activeTracks.length > 0) {
        console.log(`[MIC DEBUG] active stream exists (id=${this.audioStream.id}, active tracks count=${activeTracks.length})`);
        this.permissionStatus = "GRANTED";
        return this.audioStream;
      }
    }

    // Clean up any dead/inactive stream tracks before new acquisition
    if (this.audioStream) {
      try {
        this.audioStream.getTracks().forEach(t => {
          try { t.stop(); } catch (e) {}
        });
      } catch (e) {}
      this.audioStream = null;
    }

    // 2. Prevent concurrent / overlapping getUserMedia calls
    if (this.acquiringPromise) {
      console.log("[MIC DEBUG] microphone acquisition already in progress, returning existing promise");
      return this.acquiringPromise;
    }

    this.acquiringPromise = (async () => {
      try {
        let audioConstraints: boolean | MediaTrackConstraints = true;
        if (this.selectedDeviceId && this.selectedDeviceId !== "default") {
          audioConstraints = {
            deviceId: { ideal: this.selectedDeviceId },
            echoCancellation: true,
          };
        } else {
          audioConstraints = {
            echoCancellation: true,
          };
        }

        try {
          console.log("[MIC DEBUG] getUserMedia START with constraints:", audioConstraints);
          const stream = await navigator.mediaDevices.getUserMedia({
            audio: audioConstraints,
            video: false,
          });

          this.permissionStatus = "GRANTED";
          this.audioStream = stream;
          console.log(`[MIC DEBUG] getUserMedia SUCCESS: stream id=${stream.id}, active=${stream.active}`);

          const tracks = stream.getAudioTracks();
          if (tracks.length > 0) {
            console.log(`[MIC] Live track: "${tracks[0].label || 'Default'}" (enabled: ${tracks[0].enabled}, readyState: ${tracks[0].readyState})`);
          }

          this.enumerateInputDevices().catch(() => {});
          return stream;
        } catch (err: any) {
          console.warn(`[MIC DEBUG] getUserMedia FAILED: ${err.name} - ${err.message}, attempting standard audio fallback`);
          if (this.selectedDeviceId) {
            this.selectedDeviceId = "";
            if (typeof window !== "undefined") {
              localStorage.removeItem("kiosk_preferred_mic_id");
            }
          }
          // Brief pause to allow OS audio service to release any exclusive capture device handle
          await new Promise(resolve => setTimeout(resolve, 100));

          try {
            console.log("[MIC DEBUG] getUserMedia fallback START with audio: true");
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            this.permissionStatus = "GRANTED";
            this.audioStream = stream;
            console.log(`[MIC DEBUG] getUserMedia fallback SUCCESS: stream id=${stream.id}`);
            this.enumerateInputDevices().catch(() => {});
            return stream;
          } catch (fallbackErr: any) {
            this.permissionStatus = "DENIED";
            console.error(`[MIC DEBUG] getUserMedia fallback FAILED: ${fallbackErr.name} - ${fallbackErr.message}`);
            return null;
          }
        }
      } finally {
        this.acquiringPromise = null;
      }
    })();

    return this.acquiringPromise;
  }

  public async setupPipeline(): Promise<MediaStream | null> {
    if (this.sourceNode && this.scriptProcessor && this.analyser && this.audioStream && this.audioStream.active) {
      const activeTracks = this.audioStream.getAudioTracks().filter(t => t.readyState === "live");
      if (activeTracks.length > 0) {
        return this.audioStream;
      }
    }

    if (this.settingUpPipelinePromise) {
      return this.settingUpPipelinePromise;
    }

    this.settingUpPipelinePromise = (async () => {
      let stream: MediaStream | null = null;
      try {
        stream = await this.acquireMicrophone();
        if (!stream) return null;

        const ctx = getSharedAudioContext();
        if (!ctx) return stream;

        if (ctx.state === "suspended") {
          try {
            await ctx.resume();
          } catch (e) {}
        }

        // Reuse existing healthy graph if already configured for this stream
        if (this.sourceNode && this.scriptProcessor && this.analyser && this.audioStream === stream) {
          return stream;
        }

        // Clean up previous nodes if replacing stream
        if (this.sourceNode) {
          try { this.sourceNode.disconnect(); } catch (e) {}
          this.sourceNode = null;
        }
        if (this.highpassFilter) {
          try { this.highpassFilter.disconnect(); } catch (e) {}
          this.highpassFilter = null;
        }
        if (this.preampGainNode) {
          try { this.preampGainNode.disconnect(); } catch (e) {}
          this.preampGainNode = null;
        }
        if (this.scriptProcessor) {
          try { this.scriptProcessor.disconnect(); } catch (e) {}
          this.scriptProcessor = null;
        }
        if (this.analyser) {
          try { this.analyser.disconnect(); } catch (e) {}
          this.analyser = null;
        }
        if (this.keepAliveGainNode) {
          try { this.keepAliveGainNode.disconnect(); } catch (e) {}
          this.keepAliveGainNode = null;
        }

        // 1. Master microphone source
        const source = ctx.createMediaStreamSource(stream);
        this.sourceNode = source;

      // 2. Highpass Filter (70Hz) to cut sub-bass room rumble & desk vibrations
      const highpass = ctx.createBiquadFilter();
      highpass.type = "highpass";
      highpass.frequency.value = 70;
      highpass.Q.value = 0.7;
      this.highpassFilter = highpass;

      // 3. Hardware Pre-Amplifier (boost soft speech cleanly by 1.2x without clipping or AEC suppression)
      const preampGain = ctx.createGain();
      preampGain.gain.value = 1.2;
      this.preampGainNode = preampGain;

      // 4. AnalyserNode for VAD and live visualizers
      const analyser = ctx.createAnalyser();
      analyser.fftSize = 512;
      analyser.smoothingTimeConstant = 0.15;
      this.analyser = analyser;

      // 5. ScriptProcessorNode (buffer 2048 samples)
      const processor = ctx.createScriptProcessor(2048, 1, 1);
      this.scriptProcessor = processor;

      // 6. Zero-gain keepalive node
      const keepAliveGain = ctx.createGain();
      keepAliveGain.gain.value = 0.00001;
      this.keepAliveGainNode = keepAliveGain;

      // Connect: source -> highpass -> preampGain -> analyser & preampGain -> processor -> keepAliveGain -> destination
      source.connect(highpass);
      highpass.connect(preampGain);
      preampGain.connect(analyser);
      preampGain.connect(processor);
      processor.connect(keepAliveGain);
      keepAliveGain.connect(ctx.destination);

      // Root strongly on window to prevent V8 GC of onaudioprocess
      if (typeof window !== "undefined") {
        const win = window as unknown as IWindowWithSpeech;
        win._masterSourceNode = source;
        win._masterScriptProcessor = processor;
      }

      // Audio Hardware Stream State
      const track = stream.getAudioTracks()[0];
      console.log(
        `[MIC REGRESSION DEBUG]\n` +
        `track.label=${track ? track.label : "none"}\n` +
        `track.enabled=${track ? track.enabled : false}\n` +
        `track.readyState=${track ? track.readyState : "none"}\n` +
        `stream.active=${stream.active}\n` +
        `audioContext.state=${ctx.state}\n` +
        `sampleRate=${ctx.sampleRate}`
      );

      // Audio Processing Loop for live PCM sample accumulation
      processor.onaudioprocess = (e: AudioProcessingEvent) => {
        const inputData = e.inputBuffer.getChannelData(0);

        // Copy chunk
        const chunk = new Float32Array(inputData.length);
        chunk.set(inputData);

        // Calculate RMS and Peak
        let sumSq = 0;
        let peak = 0;
        for (let i = 0; i < inputData.length; i++) {
          const val = inputData[i];
          sumSq += val * val;
          const abs = Math.abs(val);
          if (abs > peak) peak = abs;
        }
        const rms = Math.sqrt(sumSq / inputData.length);

        if (this.isRecording && !this.isMutedForTTS && !speechSynthesizer.isSpeaking()) {
          if (peak > this.maxPeakRecorded) this.maxPeakRecorded = peak;
          this.sumRmsRecorded += rms;
          this.rmsReadingCount += 1;

          // Clear speech onset detection (peak > 5% or rms > 1.2%)
          const isSpeechChunk = peak > 0.05 || rms > 0.012;

          if (isSpeechChunk) {
            this.lastSpeechTimestamp = Date.now();
            if (!this.speechDetectedDuringTurn) {
              this.speechDetectedDuringTurn = true;
              console.log(`[RECORDER] Speech onset detected! (peak=${(peak * 100).toFixed(1)}%, rms=${(rms * 100).toFixed(2)}%)`);

              if (!this.isFixedDuration && !this.maxTurnTimer) {
                this.maxTurnTimer = setTimeout(() => {
                  if (this.isRecording && this.speechDetectedDuringTurn) {
                    console.log("[RECORDER] Max speech utterance limit reached (4.0s). Finalizing turn.");
                    this.stopRecording(false);
                  }
                }, 4000);
              }
            }

            if (this.silenceTimer) {
              clearTimeout(this.silenceTimer);
              this.silenceTimer = null;
            }
          }

          // Accumulate audio chunks
          if (this.speechDetectedDuringTurn) {
            // Once speech is active, accumulate chunks up to 150 (~7.0 seconds)
            if (this.pcmChunks.length < 150) {
              this.pcmChunks.push(chunk);
              this.totalSampleCount += chunk.length;
            }
          } else {
            // Before speech onset, maintain 12-chunk rolling pre-roll (~550ms) so starting consonants are preserved
            this.pcmChunks.push(chunk);
            if (this.pcmChunks.length > 12) {
              this.pcmChunks.shift();
            }
          }

          this.chunkCount += 1;
        }
      };

        this.startVADLoop();
        console.log(`[AUDIO] Master Kiosk Audio Pipeline active (AudioContext: ${ctx.state}, sampleRate: ${ctx.sampleRate})`);
        return stream;
      } catch (err: any) {
        console.warn("[AUDIO] Pipeline setup notice:", err.message);
        return stream;
      } finally {
        this.settingUpPipelinePromise = null;
      }
    })();

    return this.settingUpPipelinePromise;
  }

  private startVADLoop(): void {
    if (this.animFrameId) return;

    const bufferLength = this.analyser?.frequencyBinCount || 256;
    const timeData = new Uint8Array(bufferLength);
    const freqData = new Uint8Array(bufferLength);

    const checkVAD = () => {
      if (!this.analyser) {
        this.animFrameId = requestAnimationFrame(checkVAD);
        return;
      }

      this.analyser.getByteTimeDomainData(timeData);
      this.analyser.getByteFrequencyData(freqData);

      let sumSq = 0;
      let peak = 0;
      for (let i = 0; i < bufferLength; i++) {
        const v = (timeData[i] - 128) / 128;
        sumSq += v * v;
        const absVal = Math.abs(v);
        if (absVal > peak) peak = absVal;
      }

      const rms = Math.sqrt(sumSq / bufferLength);
      const normalizedVolume = Math.min(100, Math.round(rms * 500));
      const normalizedPeak = Math.min(100, Math.round(peak * 100));

      this.currentVolume = normalizedVolume;
      this.peakVolume = normalizedPeak;

      const isTTSActive = this.isMutedForTTS || (typeof speechSynthesizer !== "undefined" && speechSynthesizer.isSpeaking());

      if (isTTSActive) {
        this.currentVADState = "SILENCE";
        this.volumeCallbacks.forEach(cb => cb(0, 0, false, "SILENCE"));
        this.animFrameId = requestAnimationFrame(checkVAD);
        return;
      }

      const now = Date.now();
      let state: VADState = "SILENCE";
      let isSpeech = false;

      if (normalizedVolume >= this.SPEECH_ENERGY_THRESHOLD || normalizedPeak >= this.SPEECH_PEAK_THRESHOLD) {
        state = "SPEECH_DETECTED";
        isSpeech = true;
        this.lastSpeechTimestamp = now;
        if (!this.speechDetectedDuringTurn && this.isRecording) {
          this.speechDetectedDuringTurn = true;
          console.log(`[VAD] Speech onset detected! (RMS=${normalizedVolume}%, Peak=${normalizedPeak}%)`);

          if (!this.isFixedDuration && !this.maxTurnTimer) {
            this.maxTurnTimer = setTimeout(() => {
              if (this.isRecording && this.speechDetectedDuringTurn) {
                console.log("[RECORDER] Max speech utterance limit reached (4.0s). Finalizing turn.");
                this.stopRecording(false);
              }
            }, 4000);
          }
        }
        if (this.silenceTimer) {
          clearTimeout(this.silenceTimer);
          this.silenceTimer = null;
        }
      } else if (now - this.lastSpeechTimestamp < this.SILENCE_HOLD_MS && this.speechDetectedDuringTurn) {
        state = "SPEECH_DETECTED";
        isSpeech = true;
      } else if (normalizedVolume >= this.SILENCE_ENERGY_THRESHOLD || normalizedPeak >= 3) {
        state = "BACKGROUND_NOISE";
        isSpeech = false;
      } else {
        state = "SILENCE";
        isSpeech = false;
      }

      // Auto-finalize recording on natural silence AFTER speech occurred (ONLY for conversational turns)
      if (
        this.isRecording &&
        !this.isFixedDuration &&
        this.speechDetectedDuringTurn &&
        now - this.lastSpeechTimestamp >= this.SILENCE_HOLD_MS &&
        !this.silenceTimer
      ) {
        this.silenceTimer = setTimeout(() => {
          if (this.isRecording && !this.isFixedDuration && this.speechDetectedDuringTurn) {
            console.log("[RECORDER] Natural pause after speech detected. Finalizing turn.");
            this.stopRecording(false);
          }
        }, 50);
      }

      // Throttled Runtime Signal Log every ~500ms while recording
      if (this.isRecording && (now - this.lastDebugLogTime >= 500)) {
        this.lastDebugLogTime = now;
        console.log(
          `[MIC SIGNAL DEBUG] RMS16=${Math.round(rms * 32767)} Peak16=${Math.round(peak * 32767)} ` +
          `vol=${normalizedVolume}% peak=${normalizedPeak}% state=${state} speechDetected=${this.speechDetectedDuringTurn}`
        );
      }

      this.currentVADState = state;
      this.volumeCallbacks.forEach(cb => cb(normalizedVolume, normalizedPeak, isSpeech, state));
      this.animFrameId = requestAnimationFrame(checkVAD);
    };

    this.animFrameId = requestAnimationFrame(checkVAD);
  }

  public async startRecording(
    onAudioRecorded: AudioBlobCallback,
    onStatus?: StatusCallback,
    onError?: ErrorCallback,
    isFixedDuration: boolean = false
  ): Promise<void> {
    if (this.isRecording) {
      console.log("[RECORDER] startRecording called while already recording. Updating callbacks.");
      this.onAudioCallback = onAudioRecorded;
      if (onStatus) this.onStatusCallback = onStatus;
      if (onError) this.onErrorCallback = onError;
      return;
    }

    this.onAudioCallback = onAudioRecorded;
    this.onStatusCallback = onStatus || null;
    this.onErrorCallback = onError || null;
    this.isFixedDuration = isFixedDuration;
    this.pcmChunks = [];
    this.mediaRecorderChunks = [];
    this.totalSampleCount = 0;
    this.chunkCount = 0;
    this.speechDetectedDuringTurn = false;
    this.lastSpeechTimestamp = 0;
    this.maxPeakRecorded = 0;
    this.sumRmsRecorded = 0;
    this.rmsReadingCount = 0;
    this.lastDebugLogTime = 0;

    if (this.silenceTimer) {
      clearTimeout(this.silenceTimer);
      this.silenceTimer = null;
    }
    if (this.maxTurnTimer) {
      clearTimeout(this.maxTurnTimer);
      this.maxTurnTimer = null;
    }
    if (this.fallbackTurnTimer) {
      clearTimeout(this.fallbackTurnTimer);
      this.fallbackTurnTimer = null;
    }

    try {
      if (!this.sourceNode || !this.audioStream || !this.audioStream.active) {
        await this.setupPipeline();
      }

      // Clean up previous MediaRecorder instance if any
      if (this.mediaRecorder && this.mediaRecorder.state !== "inactive") {
        try {
          this.mediaRecorder.stop();
        } catch (e) {}
        this.mediaRecorder = null;
      }

      // Simultaneously initialize native MediaRecorder if available for dual-fail-safe capture
      if (this.audioStream && typeof MediaRecorder !== "undefined") {
        try {
          const mimeType = MediaRecorder.isTypeSupported("audio/webm;codecs=opus")
            ? "audio/webm;codecs=opus"
            : MediaRecorder.isTypeSupported("audio/webm")
            ? "audio/webm"
            : "";
          const mr = mimeType ? new MediaRecorder(this.audioStream, { mimeType }) : new MediaRecorder(this.audioStream);
          this.mediaRecorder = mr;
          mr.ondataavailable = (e) => {
            if (e.data && e.data.size > 0) {
              this.mediaRecorderChunks.push(e.data);
            }
          };
          mr.start(250);
        } catch (mrErr) {
          console.warn("[RECORDER] MediaRecorder fallback notice:", mrErr);
        }
      }

      this.isRecording = true;
      this.speechDetectedDuringTurn = false;
      console.log(`[RECORDER] Continuous listening active (fixedDuration: ${isFixedDuration})`);
      if (this.onStatusCallback) this.onStatusCallback(true);

      // Seamless continuous listening safety monitor: only finalize turn if speech was detected and paused
      if (!isFixedDuration) {
        const scheduleContinuousCheck = () => {
          if (!this.isRecording || this.isFixedDuration) return;
          this.fallbackTurnTimer = setTimeout(() => {
            if (!this.isRecording || this.isFixedDuration) return;
            if (this.speechDetectedDuringTurn && Date.now() - this.lastSpeechTimestamp >= 700) {
              console.log("[RECORDER] Conversational turn completed with detected speech. Finalizing.");
              this.stopRecording(false);
            } else {
              scheduleContinuousCheck();
            }
          }, 1500);
        };
        scheduleContinuousCheck();
      }
    } catch (err: any) {
      console.error(`[RECORDER] Start error: ${err.message}`);
      if (this.onErrorCallback) this.onErrorCallback(err.message);
    }
  }

  public async stopRecording(discard: boolean = false): Promise<void> {
    if (this.silenceTimer) {
      clearTimeout(this.silenceTimer);
      this.silenceTimer = null;
    }
    if (this.maxTurnTimer) {
      clearTimeout(this.maxTurnTimer);
      this.maxTurnTimer = null;
    }
    if (this.fallbackTurnTimer) {
      clearTimeout(this.fallbackTurnTimer);
      this.fallbackTurnTimer = null;
    }

    if (!this.isRecording) return;
    this.isRecording = false;

    if (this.onStatusCallback) this.onStatusCallback(false);

    // Stop MediaRecorder if running
    if (this.mediaRecorder && this.mediaRecorder.state !== "inactive") {
      try {
        this.mediaRecorder.stop();
      } catch (e) {}
    }

    if (discard || (!this.speechDetectedDuringTurn && !this.isFixedDuration)) {
      if (discard) {
        console.log("[RECORDER] Recording discarded.");
      } else {
        console.log("[RECORDER] No speech detected during conversational turn. Discarding silent buffer.");
      }
      this.pcmChunks = [];
      this.mediaRecorderChunks = [];
      this.totalSampleCount = 0;
      this.chunkCount = 0;
      this.speechDetectedDuringTurn = false;
      return;
    }

    const ctx = getSharedAudioContext();
    const sampleRate = ctx?.sampleRate || 44100;

    // Primary path: High-precision Float32 PCM encoded to 16kHz WAV
    if (this.pcmChunks.length > 0) {
      const totalLen = this.pcmChunks.reduce((acc, chunk) => acc + chunk.length, 0);
      const mergedSamples = new Float32Array(totalLen);
      let offset = 0;
      for (const chunk of this.pcmChunks) {
        mergedSamples.set(chunk, offset);
        offset += chunk.length;
      }
      this.pcmChunks = [];

      // Calculate peak & rms on the recorded samples
      let peak = 0;
      let sumSq = 0;
      for (let i = 0; i < mergedSamples.length; i++) {
        const absVal = Math.abs(mergedSamples[i]);
        if (absVal > peak) peak = absVal;
        sumSq += absVal * absVal;
      }
      this.maxPeakRecorded = peak;
      this.sumRmsRecorded = Math.sqrt(sumSq / mergedSamples.length);
      this.rmsReadingCount = 1;

      // Resample to 16,000 Hz for optimal STT accuracy
      const resampled = resampleTo16k(mergedSamples, sampleRate);
      const wavBlob = encodeWAV(resampled, 16000);
      this.lastBlobSize = wavBlob.size;

      const durationSec = (resampled.length / 16000).toFixed(2);
      console.log(`[RECORDER] Generated PCM WAV blob: ${wavBlob.size} bytes (${durationSec}s, peak: ${(this.maxPeakRecorded * 100).toFixed(1)}%, rms: ${(this.sumRmsRecorded * 100).toFixed(2)}%)`);

      if (this.onAudioCallback) {
        this.onAudioCallback(wavBlob);
      }
      this.speechDetectedDuringTurn = false;
    } else if (this.mediaRecorderChunks.length > 0) {
      // Secondary fail-safe: MediaRecorder chunks
      const combinedBlob = new Blob(this.mediaRecorderChunks, { type: this.mediaRecorder?.mimeType || "audio/webm" });
      this.mediaRecorderChunks = [];
      this.lastBlobSize = combinedBlob.size;
      console.log(`[RECORDER] Generated MediaRecorder blob: ${combinedBlob.size} bytes`);
      if (this.onAudioCallback) {
        this.onAudioCallback(combinedBlob);
      }
      this.speechDetectedDuringTurn = false;
    }
  }

  public setMutedForTTS(muted: boolean): void {
    this.isMutedForTTS = muted;
    if (muted) {
      this.lastSpeechTimestamp = 0;
    }
  }

  public isMuted(): boolean {
    return this.isMutedForTTS;
  }

  public isListeningNow(): boolean {
    return this.isRecording;
  }

  public hasReceivedAudioChunks(): boolean {
    return this.chunkCount > 0;
  }

  public getLastBlobSize(): number {
    return this.lastBlobSize;
  }

  public getChunkCount(): number {
    return this.chunkCount;
  }

  public getMaxPeakRecorded(): number {
    return Math.round(this.maxPeakRecorded * 100);
  }

  public getAvgVolumeRecorded(): number {
    if (this.rmsReadingCount === 0) return 0;
    return Math.min(100, Math.round((this.sumRmsRecorded / this.rmsReadingCount) * 500));
  }

  public isSpeechActive(): boolean {
    return this.currentVADState === "SPEECH_DETECTED";
  }

  public getCurrentVolume(): number {
    return this.currentVolume;
  }

  public getPeakVolume(): number {
    return this.peakVolume;
  }

  public isSignalDetected(): boolean {
    return this.currentVolume >= this.SILENCE_ENERGY_THRESHOLD || this.peakVolume >= 3;
  }

  public getVADState(): VADState {
    return this.currentVADState;
  }

  public subscribeVAD(cb: VolumeCallback): () => void {
    this.volumeCallbacks.add(cb);
    return () => {
      this.volumeCallbacks.delete(cb);
    };
  }

  public subscribeVolume(cb: (volume: number, peak: number) => void): () => void {
    const wrappedCb: VolumeCallback = (volume, peak) => cb(volume, peak);
    this.volumeCallbacks.add(wrappedCb);
    return () => {
      this.volumeCallbacks.delete(wrappedCb);
    };
  }

  public getStream(): MediaStream | null {
    return this.audioStream;
  }

  public getAudioTrack(): MediaStreamTrack | null {
    if (!this.audioStream) return null;
    const tracks = this.audioStream.getAudioTracks();
    return tracks.length > 0 ? tracks[0] : null;
  }

  public getPermissionStatus(): "GRANTED" | "DENIED" | "PROMPT" | "UNKNOWN" {
    return this.permissionStatus;
  }
}

// Master Engine Singleton
const masterEngine = new MasterKioskAudioEngine();

export class VoiceActivityDetector {
  public enumerateInputDevices(): Promise<AudioInputDeviceInfo[]> {
    return masterEngine.enumerateInputDevices();
  }
  public getAvailableDevices(): AudioInputDeviceInfo[] {
    return masterEngine.getAvailableDevices();
  }
  public getSelectedDeviceId(): string {
    return masterEngine.getSelectedDeviceId();
  }
  public setSelectedDeviceId(deviceId: string): Promise<MediaStream | null> {
    return masterEngine.setSelectedDeviceId(deviceId);
  }
  public acquireMicrophone(): Promise<MediaStream | null> {
    return masterEngine.acquireMicrophone();
  }
  public startVAD(): Promise<MediaStream | null> {
    return masterEngine.setupPipeline();
  }
  public setMutedForTTS(muted: boolean): void {
    masterEngine.setMutedForTTS(muted);
  }
  public isMuted(): boolean {
    return masterEngine.isMuted();
  }
  public isSpeechActive(): boolean {
    return masterEngine.isSpeechActive();
  }
  public getCurrentVolume(): number {
    return masterEngine.getCurrentVolume();
  }
  public getPeakVolume(): number {
    return masterEngine.getPeakVolume();
  }
  public isSignalDetected(): boolean {
    return masterEngine.isSignalDetected();
  }
  public getVADState(): VADState {
    return masterEngine.getVADState();
  }
  public subscribeVAD(cb: VolumeCallback): () => void {
    return masterEngine.subscribeVAD(cb);
  }
  public subscribeVolume(cb: (volume: number, peak: number) => void): () => void {
    return masterEngine.subscribeVolume(cb);
  }
  public getStream(): MediaStream | null {
    return masterEngine.getStream();
  }
  public getAudioTrack(): MediaStreamTrack | null {
    return masterEngine.getAudioTrack();
  }
  public getPermissionStatus(): "GRANTED" | "DENIED" | "PROMPT" | "UNKNOWN" {
    return masterEngine.getPermissionStatus();
  }
  public stop(): void {
    masterEngine.teardownPipeline();
  }
}

export class AudioRecorderManager {
  public initSession(_stream?: MediaStream): Promise<void> {
    return masterEngine.setupPipeline().then(() => {});
  }
  public startRecording(
    onAudioRecorded: AudioBlobCallback,
    onStatus?: StatusCallback,
    onError?: ErrorCallback,
    _maxDurationMs: number = 7500,
    isFixedDuration: boolean = false
  ): Promise<void> {
    return masterEngine.startRecording(onAudioRecorded, onStatus, onError, isFixedDuration);
  }
  public stopRecording(discard: boolean = false): void {
    masterEngine.stopRecording(discard);
  }
  public isListeningNow(): boolean {
    return masterEngine.isListeningNow();
  }
  public hasReceivedAudioChunks(): boolean {
    return masterEngine.hasReceivedAudioChunks();
  }
  public getLastBlobSize(): number {
    return masterEngine.getLastBlobSize();
  }
  public getChunkCount(): number {
    return masterEngine.getChunkCount();
  }
  public getMaxPeakRecorded(): number {
    return masterEngine.getMaxPeakRecorded();
  }
  public getAvgVolumeRecorded(): number {
    return masterEngine.getAvgVolumeRecorded();
  }
  public cleanup(): void {
    masterEngine.teardownPipeline();
  }
}

export const vadMonitor = new VoiceActivityDetector();
export const proximityMonitor = vadMonitor;
export const audioRecorder = new AudioRecorderManager();

/**
 * Web Speech API Speech Recognition Manager
 * Provides live streaming text preview and interim debouncing
 */
export class SpeechRecognitionManager {
  private recognition: any = null;
  private isListening: boolean = false;
  private shouldKeepListening: boolean = false;
  private isMutedForTTS: boolean = false;
  private language: SpeechLanguage = "ml-IN";
  private onTranscriptCallback: SpeechCallback | null = null;
  private onStatusCallback: StatusCallback | null = null;
  private onErrorCallback: ErrorCallback | null = null;
  private interimDebounceTimer: any = null;
  private lastInterimText: string = "";

  public setLanguage(lang: SpeechLanguage): void {
    this.language = lang;
    if (this.recognition) {
      try {
        this.recognition.lang = lang;
      } catch (e) {}
    }
  }

  public getLanguage(): SpeechLanguage {
    return this.language;
  }

  private createRecognition(): any {
    const win = window as unknown as IWindowWithSpeech;
    const SpeechRec = win.SpeechRecognition || win.webkitSpeechRecognition;
    if (!SpeechRec) return null;

    try {
      const rec = new SpeechRec();
      rec.continuous = true;
      rec.interimResults = true;
      rec.maxAlternatives = 1;
      rec.lang = this.language;

      rec.onstart = () => {
        this.isListening = true;
        console.log("[VOICE] state changed: LISTENING (Web Speech Active)");
        if (this.onStatusCallback) this.onStatusCallback(true);
      };

      rec.onresult = (event: any) => {
        if (this.isMutedForTTS) return;

        let interimTranscript = "";
        let finalTranscript = "";

        for (let i = event.resultIndex; i < event.results.length; ++i) {
          const item = event.results[i];
          const transcript = item[0]?.transcript || "";
          if (item.isFinal) {
            finalTranscript += transcript;
          } else {
            interimTranscript += transcript;
          }
        }

        const currentText = (finalTranscript || interimTranscript).trim();
        if (currentText) {
          this.lastInterimText = currentText;
          const isFinal = Boolean(finalTranscript.trim());
          console.log(`[STT] live transcript: "${currentText}" (isFinal: ${isFinal})`);

          if (this.onTranscriptCallback) {
            this.onTranscriptCallback(currentText, isFinal);
          }

          if (isFinal) {
            if (this.interimDebounceTimer) {
              clearTimeout(this.interimDebounceTimer);
              this.interimDebounceTimer = null;
            }
          } else {
            if (this.interimDebounceTimer) clearTimeout(this.interimDebounceTimer);
            // 350ms responsive pause before auto-finalizing interim phrase
            this.interimDebounceTimer = setTimeout(() => {
              if (this.isListening && !this.isMutedForTTS && this.lastInterimText.trim()) {
                console.log(`[STT] auto-finalizing interim text: "${this.lastInterimText}"`);
                if (this.onTranscriptCallback) {
                  this.onTranscriptCallback(this.lastInterimText, true);
                }
              }
            }, 350);
          }
        }
      };

      rec.onerror = (event: any) => {
        if (event.error === "no-speech" || event.error === "aborted") return;
        console.warn("[SpeechRecognition] notice:", event.error);
        if (event.error === "not-allowed") {
          this.shouldKeepListening = false;
        } else if (event.error === "network") {
          console.warn("[SpeechRecognition] transient network error, will auto-retry");
        }
      };

      rec.onend = () => {
        this.isListening = false;
        if (this.onStatusCallback) this.onStatusCallback(false);

        if (this.lastInterimText.trim() && !this.isMutedForTTS) {
          const textToFinalize = this.lastInterimText.trim();
          this.lastInterimText = "";
          if (this.onTranscriptCallback) {
            this.onTranscriptCallback(textToFinalize, true);
          }
        }

        if (this.shouldKeepListening) {
          setTimeout(() => {
            if (this.shouldKeepListening && !this.isListening) {
              try {
                this.start(this.onTranscriptCallback!, this.onStatusCallback || undefined, this.onErrorCallback || undefined);
              } catch (e) {}
            }
          }, 300);
        }
      };

      return rec;
    } catch (e) {
      console.warn("[SpeechRecognition] Init notice:", e);
      return null;
    }
  }

  public setMutedForTTS(muted: boolean): void {
    this.isMutedForTTS = muted;
    masterEngine.setMutedForTTS(muted);
    if (this.interimDebounceTimer) {
      clearTimeout(this.interimDebounceTimer);
      this.interimDebounceTimer = null;
    }
    this.lastInterimText = "";
  }

  public isMuted(): boolean {
    return this.isMutedForTTS;
  }

  public resetTurn(): void {
    if (this.interimDebounceTimer) {
      clearTimeout(this.interimDebounceTimer);
      this.interimDebounceTimer = null;
    }
    this.lastInterimText = "";
  }

  public isSupported(): boolean {
    const win = window as unknown as IWindowWithSpeech;
    return Boolean(win.SpeechRecognition || win.webkitSpeechRecognition);
  }

  public start(
    onTranscript: SpeechCallback,
    onStatus?: StatusCallback,
    onError?: ErrorCallback
  ): void {
    this.onTranscriptCallback = onTranscript;
    this.onStatusCallback = onStatus || null;
    this.onErrorCallback = onError || null;
    this.shouldKeepListening = true;
    this.isMutedForTTS = false;
    this.lastInterimText = "";

    if (this.recognition) {
      try {
        this.recognition.abort();
      } catch (e) {}
      this.recognition = null;
    }

    const rec = this.createRecognition();
    this.recognition = rec;
    if (rec) {
      try {
        rec.start();
      } catch (e) {
        console.warn("[SpeechRecognition] start error:", e);
      }
    }
  }

  public stop(): void {
    this.shouldKeepListening = false;
    if (this.interimDebounceTimer) {
      clearTimeout(this.interimDebounceTimer);
      this.interimDebounceTimer = null;
    }
    this.lastInterimText = "";
    if (this.recognition) {
      try {
        this.recognition.abort();
      } catch (e) {}
      this.recognition = null;
    }
    this.isListening = false;
  }
}

export const speechRecognizer = new SpeechRecognitionManager();
