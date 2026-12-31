import io
import wave
import array
import httpx
import logging
import re
from typing import Optional, Dict, Any
from pydantic import BaseModel
from backend.config import settings

logger = logging.getLogger("voice_pipeline")

# Lazy-loaded singleton for high-accuracy local Whisper STT
_whisper_model = None

def get_whisper_model():
    global _whisper_model
    if _whisper_model is None:
        try:
            from faster_whisper import WhisperModel
            print("[STT] Loading Faster-Whisper model (base.en) for instant offline transcription...")
            try:
                _whisper_model = WhisperModel("base.en", device="cpu", compute_type="int8")
            except Exception:
                _whisper_model = WhisperModel("tiny.en", device="cpu", compute_type="int8")
            print("[STT] Faster-Whisper model loaded and ready!")
        except Exception as e:
            logger.warning(f"Could not load local faster-whisper model: {e}")
            _whisper_model = False
    return _whisper_model if _whisper_model is not False else None

class STTResult(BaseModel):
    transcript: str
    language_code: str = "en-IN"
    success: bool = True
    error: Optional[str] = None
    engine: str = "local_whisper"

def clean_whisper_transcript(text: str) -> str:
    """
    Cleans up Whisper output:
    - Filters out classic subtitle/silence hallucinations
    - Collapses repeating word loops (e.g. 'No, no, no...' -> 'No', 'Tea, tea...' -> 'Tea')
    """
    if not text or not text.strip():
        return ""

    t_lower = text.lower().strip()

    # Common subtitle & silence hallucination phrases
    hallucination_phrases = [
        "thank you for watching",
        "thanks for watching",
        "thank you very much for watching",
        "subtitles by",
        "please subscribe",
        "subscribe to my channel",
        "see you next time",
        "copyright",
        "all rights reserved",
        "amara.org",
        "beadaholique",
        "visit our website",
        "our website",
        "purchase beading supplies",
        "design ideas",
        "warm-up foodie",
        "warm up foodie",
        ".com",
        "www.",
        "http",
    ]
    for hp in hallucination_phrases:
        if hp in t_lower:
            return ""

    # Filter out number list hallucinations (e.g. "one, two, three, four, five...")
    if re.search(r'\b(one|two|three|four|five|six|seven|eight|nine|ten)(?:,\s*|\s+)(one|two|three|four|five|six|seven|eight|nine|ten)(?:,\s*|\s+)(one|two|three|four|five|six|seven|eight|nine|ten)', t_lower):
        return ""

    # Filter out multi-item concatenation hallucinations (e.g. "pazham pori ulli vada medhu vada...")
    menu_words = ["pazham pori", "ulli vada", "parippu vada", "medhu vada", "mulaku bajji", "egg bajji", "chicken cutlet", "kerala tea", "filter coffee", "paal kappa"]
    match_count = sum(1 for mw in menu_words if mw in t_lower)
    if match_count >= 3 and not any(verb in t_lower for verb in ["and", "with", "want", "give", "need", "two", "three", "four", "please"]):
        return ""

    # Collapse repeating phrases/words (e.g. "No, no, no..." -> "No")
    cleaned = text.strip()
    cleaned = re.sub(r'(\b[\w\s]+\b)(?:,\s*\1)+', r'\1', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'\b(\w+)(?:,\s*\1\b)+', r'\1', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'\b(\w+)(?:\s+\1\b)+', r'\1', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'[.,;!]+$', '', cleaned).strip()

    return cleaned


def is_whisper_hallucination(text: str) -> bool:
    cleaned = clean_whisper_transcript(text)
    return len(cleaned) == 0

class DeepgramSTTService:
    """
    Speech-to-Text client for Deepgram Nova-2 API with Sarvam Saaras v4, Local Faster-Whisper & Google Speech Fallbacks.
    Provides high-accuracy transcription and fast processing for conversational voice ordering.
    """
    def __init__(
        self,
        deepgram_api_key: Optional[str] = None,
        deepgram_model: Optional[str] = None,
        deepgram_api_url: Optional[str] = None,
        sarvam_api_key: Optional[str] = None,
        sarvam_model: Optional[str] = None,
        sarvam_api_url: Optional[str] = None
    ):
        self.deepgram_api_key = deepgram_api_key if deepgram_api_key is not None else settings.DEEPGRAM_API_KEY
        self.deepgram_model = deepgram_model or settings.DEEPGRAM_MODEL
        self.deepgram_api_url = deepgram_api_url or settings.DEEPGRAM_API_URL
        
        self.sarvam_api_key = sarvam_api_key if sarvam_api_key is not None else settings.SARVAM_API_KEY
        self.sarvam_model = sarvam_model or settings.SARVAM_MODEL
        self.sarvam_api_url = sarvam_api_url or settings.SARVAM_API_URL

    def _normalize_wav_bytes(self, audio_bytes: bytes) -> bytes:
        """
        Normalizes PCM WAV audio: removes DC offset and balances volume cleanly without amplifying noise floor.
        """
        try:
            with wave.open(io.BytesIO(audio_bytes), "rb") as wav_in:
                nchannels = wav_in.getnchannels()
                sampwidth = wav_in.getsampwidth()
                framerate = wav_in.getframerate()
                nframes = wav_in.getnframes()
                raw_frames = wav_in.readframes(nframes)

                if sampwidth == 2 and len(raw_frames) > 0:
                    samples = array.array("h", raw_frames)
                    
                    if nchannels > 1:
                        mono_samples = array.array("h")
                        for i in range(0, len(samples), nchannels):
                            mono_samples.append(samples[i])
                        samples = mono_samples
                        nchannels = 1

                    # Remove DC offset
                    mean_val = sum(samples) // len(samples) if samples else 0
                    if mean_val != 0:
                        for i in range(len(samples)):
                            samples[i] = max(-32768, min(32767, samples[i] - mean_val))

                    # Calculate max peak
                    max_val = max(abs(s) for s in samples) if samples else 0

                    # Dynamic scaling: boost soft voice cleanly to standard speech levels
                    if max_val > 5 and max_val < 22000:
                        multiplier = min(15.0, 22000.0 / max_val)
                        for i in range(len(samples)):
                            samples[i] = int(max(-32768, min(32767, samples[i] * multiplier)))

                    out_buf = io.BytesIO()
                    with wave.open(out_buf, "wb") as wav_out:
                        wav_out.setnchannels(1)
                        wav_out.setsampwidth(2)
                        wav_out.setframerate(framerate)
                        wav_out.writeframes(samples.tobytes())
                    return out_buf.getvalue()
        except Exception as e:
            logger.debug(f"Normalization note: {e}")
        return audio_bytes

    async def _transcribe_deepgram(
        self,
        audio_bytes: bytes,
        content_type: str = "audio/wav",
        language_code: Optional[str] = "en-IN"
    ) -> Optional[STTResult]:
        """
        Transcribes audio directly via Deepgram Nova-2 REST API.
        """
        if not self.deepgram_api_key or not self.deepgram_api_key.strip():
            return None

        print(f"[STT] Engine: Deepgram Nova ({self.deepgram_model})")
        headers = {
            "Authorization": f"Token {self.deepgram_api_key.strip()}",
            "Content-Type": content_type or "audio/wav"
        }
        params = {
            "model": self.deepgram_model,
            "smart_format": "true",
            "punctuate": "true",
            "language": language_code if language_code and language_code != "unknown" else "en-IN",
        }

        try:
            norm_bytes = self._normalize_wav_bytes(audio_bytes)
            async with httpx.AsyncClient(timeout=25.0) as client:
                response = await client.post(
                    self.deepgram_api_url,
                    headers=headers,
                    params=params,
                    content=norm_bytes
                )

                if response.status_code == 200:
                    res_json = response.json()
                    channels = res_json.get("results", {}).get("channels", [])
                    if channels and channels[0].get("alternatives"):
                        alt = channels[0]["alternatives"][0]
                        transcript = alt.get("transcript", "").strip()
                        confidence = alt.get("confidence", 1.0)
                        if transcript:
                            print(f"[STT] Deepgram recognized: \"{transcript}\" (confidence: {confidence:.2f})")
                            return STTResult(
                                transcript=transcript,
                                language_code=language_code or "en-IN",
                                success=True,
                                engine="deepgram"
                            )
                        else:
                            print("[STT] Deepgram returned empty transcript.")
                else:
                    print(f"[STT] Deepgram API returned status {response.status_code}: {response.text}")
        except Exception as e:
            logger.warning(f"Deepgram connection error, attempting fallback: {e}")

        return None

    def _transcribe_deepgram_sync(
        self,
        audio_bytes: bytes,
        content_type: str = "audio/wav",
        language_code: Optional[str] = "en-IN"
    ) -> Optional[STTResult]:
        """
        Synchronous Deepgram transcription.
        """
        if not self.deepgram_api_key or not self.deepgram_api_key.strip():
            return None

        headers = {
            "Authorization": f"Token {self.deepgram_api_key.strip()}",
            "Content-Type": content_type or "audio/wav"
        }
        params = {
            "model": self.deepgram_model,
            "smart_format": "true",
            "punctuate": "true",
            "language": language_code if language_code and language_code != "unknown" else "en-IN",
        }
        try:
            norm_bytes = self._normalize_wav_bytes(audio_bytes)
            with httpx.Client(timeout=25.0) as client:
                response = client.post(
                    self.deepgram_api_url,
                    headers=headers,
                    params=params,
                    content=norm_bytes
                )
                if response.status_code == 200:
                    res_json = response.json()
                    channels = res_json.get("results", {}).get("channels", [])
                    if channels and channels[0].get("alternatives"):
                        transcript = channels[0]["alternatives"][0].get("transcript", "").strip()
                        if transcript:
                            return STTResult(
                                transcript=transcript,
                                language_code=language_code or "en-IN",
                                success=True,
                                engine="deepgram"
                            )
        except Exception as e:
            logger.warning(f"Deepgram sync error: {e}")
        return None

    def _transcribe_whisper(self, audio_bytes: bytes, language_code: str = "en-IN") -> Optional[str]:
        """
        Fast, offline transcription using faster-whisper with Silero VAD filtering.
        """
        model = get_whisper_model()
        if not model:
            return None
        try:
            norm_bytes = self._normalize_wav_bytes(audio_bytes)
            audio_stream = io.BytesIO(norm_bytes)
            segments, info = model.transcribe(
                audio_stream,
                beam_size=5,
                best_of=5,
                temperature=0.0,
                language="en",
                condition_on_previous_text=False,
                repetition_penalty=1.2,
                no_speech_threshold=0.35,
                vad_filter=True,
                vad_parameters=dict(min_silence_duration_ms=400),
                initial_prompt="A customer ordering food items at a restaurant counter."
            )
            text = " ".join(s.text for s in segments).strip()
            
            if text:
                cleaned_text = clean_whisper_transcript(text)
                if not cleaned_text:
                    print(f"[STT] Filtered out Whisper hallucination: \"{text}\"")
                    return ""
                print(f"[STT] Local Whisper recognized: \"{cleaned_text}\"")
                return cleaned_text
            else:
                print("[STT] Local Whisper detected no speech in audio segment.")
            return ""
        except Exception as e:
            print(f"[STT] Local Whisper transcription error: {e}")
        return None

    def _fallback_transcribe_wav(self, audio_bytes: bytes, language_code: str = "ml-IN") -> STTResult:
        """
        Fallback STT using Google Speech Recognition API via speech_recognition library.
        """
        try:
            import speech_recognition as sr

            processed_bytes = self._normalize_wav_bytes(audio_bytes)
            target_lang = language_code if language_code and language_code != "unknown" else "ml-IN"

            recognizer = sr.Recognizer()
            recognizer.energy_threshold = 40
            recognizer.dynamic_energy_threshold = True

            audio_file = io.BytesIO(processed_bytes)
            with sr.AudioFile(audio_file) as source:
                audio_data = recognizer.record(source)

            transcript = ""

            # Attempt 1: Target language (ml-IN / Malayalam)
            try:
                transcript = recognizer.recognize_google(audio_data, language=target_lang).strip()
            except sr.UnknownValueError:
                pass
            except Exception as e:
                logger.debug(f"Google speech primary ({target_lang}) note: {e}")

            # Attempt 2: If primary yielded nothing and wasn't en-IN, try en-IN (Manglish)
            if not transcript and target_lang != "en-IN":
                try:
                    transcript = recognizer.recognize_google(audio_data, language="en-IN").strip()
                    if transcript:
                        target_lang = "en-IN"
                except Exception:
                    pass

            if transcript:
                print(f"[STT] Google Speech recognized: \"{transcript}\" (lang: {target_lang})")
                return STTResult(
                    transcript=transcript,
                    language_code=target_lang,
                    success=True,
                    engine="google_speech_recognition"
                )
            else:
                return STTResult(
                    transcript="",
                    language_code=target_lang,
                    success=True,
                    error="No speech recognized in audio segment",
                    engine="google_speech_recognition"
                )
        except Exception as e:
            err_msg = f"Google STT error: {str(e)}"
            return STTResult(
                transcript="",
                language_code=language_code or "ml-IN",
                success=False,
                error=err_msg,
                engine="fallback_error"
            )

    async def transcribe_audio(
        self,
        audio_bytes: bytes,
        filename: str = "audio.wav",
        content_type: str = "audio/wav",
        language_code: Optional[str] = None
    ) -> STTResult:
        """
        Transcribes audio bytes using Sarvam Saaras v4 (Primary Malayalam), Deepgram Nova-2, Google Speech Engine, or Local Faster-Whisper.
        """
        effective_lang = language_code if language_code and language_code != "unknown" else "ml-IN"
        print(f"\n[STT] Processing audio turn: {len(audio_bytes)} bytes (lang: {effective_lang})")

        # 1. Primary Engine: Sarvam Saaras v4 API
        if self.sarvam_api_key and self.sarvam_api_key.strip():
            print(f"[STT] Engine: Sarvam Saaras v4 API ({self.sarvam_model})")
            headers = {
                "api-subscription-key": self.sarvam_api_key.strip()
            }
            data: Dict[str, Any] = {
                "model": self.sarvam_model,
                "language_code": effective_lang
            }

            files = {
                "file": (filename, audio_bytes, content_type)
            }

            try:
                async with httpx.AsyncClient(timeout=25.0) as client:
                    response = await client.post(
                        self.sarvam_api_url,
                        headers=headers,
                        data=data,
                        files=files
                    )

                    if response.status_code == 200:
                        res_json = response.json()
                        transcript = res_json.get("transcript", "").strip()
                        detected_lang = res_json.get("language_code", language_code or "en-IN")
                        if transcript and not is_whisper_hallucination(transcript):
                            print(f"[STT] Sarvam transcript: \"{transcript}\"")
                            return STTResult(
                                transcript=transcript,
                                language_code=detected_lang,
                                success=True,
                                engine="sarvam_saaras_v4"
                            )
            except Exception as e:
                logger.warning(f"Sarvam STT connection error, attempting fallback STT: {e}")

        # 2. Secondary Engine: Deepgram Nova-2 API
        if self.deepgram_api_key and self.deepgram_api_key.strip():
            deepgram_res = await self._transcribe_deepgram(audio_bytes, content_type, language_code)
            if deepgram_res and deepgram_res.success and deepgram_res.transcript:
                return deepgram_res

        # 3. High-Accuracy Fallback: Google Speech Recognition engine
        print("[STT] Engine: Google Speech Recognition")
        google_res = self._fallback_transcribe_wav(audio_bytes, language_code or "en-IN")
        if google_res.success and google_res.transcript and not is_whisper_hallucination(google_res.transcript):
            return google_res

        # 4. Local Faster-Whisper Offline Speech Recognition Engine
        print("[STT] Engine: Local Faster-Whisper (Offline)")
        whisper_text = self._transcribe_whisper(audio_bytes, language_code or "en-IN")
        if whisper_text and not is_whisper_hallucination(whisper_text):
            return STTResult(
                transcript=whisper_text,
                language_code=language_code or "en-IN",
                success=True,
                engine="local_whisper"
            )

        return STTResult(
            transcript="",
            language_code=language_code or "en-IN",
            success=True,
            engine="local_whisper"
        )


    def _transcribe_sarvam_sync(
        self,
        audio_bytes: bytes,
        filename: str = "audio.wav",
        content_type: str = "audio/wav",
        language_code: Optional[str] = "en-IN"
    ) -> Optional[STTResult]:
        """
        Synchronous Sarvam Saaras v4 transcription.
        """
        if not self.sarvam_api_key or not self.sarvam_api_key.strip():
            return None

        headers = {
            "api-subscription-key": self.sarvam_api_key.strip()
        }
        data: Dict[str, Any] = {
            "model": self.sarvam_model,
            "language_code": language_code if language_code and language_code != "unknown" else "en-IN"
        }
        files = {
            "file": (filename, audio_bytes, content_type)
        }
        try:
            with httpx.Client(timeout=25.0) as client:
                response = client.post(
                    self.sarvam_api_url,
                    headers=headers,
                    data=data,
                    files=files
                )
                if response.status_code == 200:
                    res_json = response.json()
                    transcript = res_json.get("transcript", "").strip()
                    detected_lang = res_json.get("language_code", language_code or "en-IN")
                    if transcript and not is_whisper_hallucination(transcript):
                        return STTResult(
                            transcript=transcript,
                            language_code=detected_lang,
                            success=True,
                            engine="sarvam_saaras_v4"
                        )
        except Exception as e:
            logger.warning(f"Sarvam sync error: {e}")
        return None

    def transcribe_audio_sync(
        self,
        audio_bytes: bytes,
        filename: str = "audio.wav",
        content_type: str = "audio/wav",
        language_code: Optional[str] = None
    ) -> STTResult:
        """
        Synchronous wrapper for transcribe_audio.
        """
        if self.sarvam_api_key and self.sarvam_api_key.strip():
            sarvam_res = self._transcribe_sarvam_sync(audio_bytes, filename, content_type, language_code)
            if sarvam_res and sarvam_res.success and sarvam_res.transcript:
                return sarvam_res

        if self.deepgram_api_key and self.deepgram_api_key.strip():
            dg_res = self._transcribe_deepgram_sync(audio_bytes, content_type, language_code)
            if dg_res and dg_res.success and dg_res.transcript:
                return dg_res

        whisper_text = self._transcribe_whisper(audio_bytes, language_code or "en-IN")
        if whisper_text and not is_whisper_hallucination(whisper_text):
            return STTResult(
                transcript=whisper_text,
                language_code=language_code or "en-IN",
                success=True,
                engine="local_whisper"
            )

        google_res = self._fallback_transcribe_wav(audio_bytes, language_code or "en-IN")
        if google_res.success and google_res.transcript:
            return google_res

        return STTResult(
            transcript=whisper_text or "",
            language_code=language_code or "en-IN",
            success=True,
            engine="local_whisper"
        )

# Unified singleton instance
stt_service = DeepgramSTTService()
SarvamSTTService = DeepgramSTTService  # Backwards compatibility alias
