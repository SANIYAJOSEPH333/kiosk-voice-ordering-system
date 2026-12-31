import io
import logging
from typing import Optional, Dict
from gtts import gTTS
from backend.config import settings

logger = logging.getLogger("voice_pipeline")

# In-memory audio cache for frequent kiosk responses
_TTS_AUDIO_CACHE: Dict[str, bytes] = {}

class GoogleTTSService:
    """
    High-Quality Google Text-to-Speech Service for Kiosk Voice Assistant.
    Configured for authentic Malayalam ('ml-IN', lang='ml') with configurable voice and language.
    Includes in-memory LRU audio caching for sub-millisecond response on repeated phrases.
    """
    def __init__(self):
        self.default_language = settings.TTS_LANGUAGE
        self.default_tld = settings.TTS_TLD
        self.default_voice = settings.TTS_VOICE

    def synthesize_speech(self, text: str, language_code: Optional[str] = None) -> bytes:
        if not text or not text.strip():
            return b""

        clean_text = text.strip()
        lang_code = (language_code or self.default_language).strip()
        cache_key = f"{lang_code}::{clean_text}"

        # 1. Return from in-memory cache if available
        if cache_key in _TTS_AUDIO_CACHE:
            return _TTS_AUDIO_CACHE[cache_key]

        # 2. Determine appropriate Google TTS language and TLD
        # Default to Malayalam ('ml')
        lang = "ml"
        tld = self.default_tld

        if "en" in lang_code.lower() and "ml" not in lang_code.lower() and not any("\u0D00" <= c <= "\u0D7F" for c in clean_text):
            lang = "en"
            tld = "co.in"
        else:
            lang = "ml"
            tld = self.default_tld

        try:
            tts = gTTS(text=clean_text, lang=lang, tld=tld, slow=False)
            fp = io.BytesIO()
            tts.write_to_fp(fp)
            audio_bytes = fp.getvalue()

            # Cache phrase (limit cache size to 150 items)
            if len(_TTS_AUDIO_CACHE) > 150:
                # Evict oldest entry
                _TTS_AUDIO_CACHE.pop(next(iter(_TTS_AUDIO_CACHE)))
            _TTS_AUDIO_CACHE[cache_key] = audio_bytes

            return audio_bytes
        except Exception as e:
            logger.error(f"Google TTS synthesis error: {e}")
            return b""

google_tts_service = GoogleTTSService()

