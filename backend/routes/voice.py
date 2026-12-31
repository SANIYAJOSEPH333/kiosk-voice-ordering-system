import json
import logging
from typing import Optional, List
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session

from backend.database.database import get_db
from backend.schemas.schemas import VoiceProcessIn, VoiceProcessOut, VoiceCartItem, VoiceTTSIn
from backend.voice.state_machine import process_voice_state
from backend.voice.stt_service import stt_service
from backend.voice.tts_service import google_tts_service
from fastapi.responses import Response

logger = logging.getLogger("voice_pipeline")
router = APIRouter(prefix="/voice", tags=["Voice Engine"])

@router.post("/process", response_model=VoiceProcessOut)
def handle_voice_processing(req: VoiceProcessIn, db: Session = Depends(get_db)):
    """
    Processes text transcript, matches products using multi-signal matcher,
    and returns state transition and spoken response.
    """
    print(f"\n[VOICE BACKEND] Received transcript: \"{req.transcript}\" in state [{req.current_state}]")
    return process_voice_state(req, db, language_code="ml-IN")

@router.post("/process-audio", response_model=VoiceProcessOut)
async def handle_audio_voice_processing(
    file: UploadFile = File(...),
    current_state: str = Form("MENU"),
    selected_product_id: Optional[int] = Form(None),
    cart_items: Optional[str] = Form("[]"),
    language_code: Optional[str] = Form("ml-IN"),
    db: Session = Depends(get_db)
):
    """
    End-to-End Voice Pipeline Endpoint:
    Customer Audio -> Sarvam Saaras v4 STT -> Transcript -> NLU & Multi-Signal Product Matcher -> PostgreSQL/SQLite Validation -> Response
    """
    audio_bytes = await file.read()
    if not audio_bytes:
        print("[BACKEND STT] error: 0 bytes received in request")
        raise HTTPException(status_code=400, detail="Empty audio file provided.")

    print(f"\n[BACKEND STT] request received")
    print(f"[BACKEND STT] filename: {file.filename or 'audio.wav'}")
    print(f"[BACKEND STT] content type: {file.content_type or 'audio/wav'}")
    print(f"[BACKEND STT] file size: {len(audio_bytes)} bytes")
    print(f"[BACKEND STT] STT request started (language: {language_code or 'ml-IN'})")

    # 1. Transcribe with Sarvam Saaras v4 / Backend Engine
    stt_res = await stt_service.transcribe_audio(
        audio_bytes=audio_bytes,
        filename=file.filename or "audio.wav",
        content_type=file.content_type or "audio/wav",
        language_code=language_code or "ml-IN"
    )

    transcript = stt_res.transcript if stt_res.success else ""
    detected_lang = stt_res.language_code

    print(f"[BACKEND STT] STT response: success={stt_res.success}, engine={stt_res.engine}, error={stt_res.error}")
    print(f"[BACKEND STT] transcript: \"{transcript}\"")

    # Parse cart items from Form JSON
    parsed_cart: List[VoiceCartItem] = []
    if cart_items:
        try:
            raw_list = json.loads(cart_items)
            for item in raw_list:
                parsed_cart.append(VoiceCartItem(**item))
        except Exception as e:
            logger.warning(f"Failed to parse cart_items JSON: {e}")

    req = VoiceProcessIn(
        transcript=transcript,
        current_state=current_state,
        selected_product_id=selected_product_id,
        cart_items=parsed_cart
    )

    if not transcript or not transcript.strip():
        # If no speech was detected in audio turn
        return VoiceProcessOut(
            intent="unclear",
            next_state=current_state,
            confidence=0.0,
            match_type="NONE",
            detected_language=detected_lang or language_code or "ml-IN",
            normalized_text="",
            spoken_response="", # Do not interrupt user with spoken error on ambient silence
            prompt_title="കേൾക്കുന്നു...",
            prompt_subtitle="ദയവായി ഓർഡർ ചെയ്യേണ്ട വിഭവം പറയൂ (ഉദാഹരണത്തിന്: 'പഴംപൊരി', 'രണ്ട് ചായ') അല്ലെങ്കിൽ സ്ക്രീനിൽ തൊടൂ.",
            action="STAY"
        )

    # 2. Execute NLU & State Machine
    return process_voice_state(req, db, language_code=detected_lang or "ml-IN")

@router.post("/transcribe")
async def handle_audio_transcription(
    file: UploadFile = File(...),
    language_code: Optional[str] = Form("ml-IN")
):
    """
    Direct audio transcription endpoint using Sarvam Saaras v4 STT or Google Speech Engine.
    """
    audio_bytes = await file.read()
    if not audio_bytes:
        print("[BACKEND STT /transcribe] error: 0 bytes received in request")
        raise HTTPException(status_code=400, detail="Empty audio file provided.")

    print(f"\n[BACKEND STT /transcribe] request received: filename={file.filename}, type={file.content_type}, size={len(audio_bytes)} bytes")

    stt_res = await stt_service.transcribe_audio(
        audio_bytes=audio_bytes,
        filename=file.filename or "audio.wav",
        content_type=file.content_type or "audio/wav",
        language_code=language_code or "ml-IN"
    )

    print(f"[BACKEND STT /transcribe] response: success={stt_res.success}, transcript=\"{stt_res.transcript}\", error={stt_res.error}")

    return {
        "success": stt_res.success,
        "transcript": stt_res.transcript,
        "language_code": stt_res.language_code,
        "engine": stt_res.engine,
        "error": stt_res.error
    }

@router.post("/tts")
def handle_google_tts(req: VoiceTTSIn):
    """
    Synthesizes text into high-quality natural speech audio stream using Google TTS.
    Supports Malayalam ('ml-IN' / 'ml') and Indian English ('en-IN').
    """
    if not req.text or not req.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty.")

    audio_bytes = google_tts_service.synthesize_speech(req.text, req.language_code or "ml-IN")
    if not audio_bytes:
        raise HTTPException(status_code=500, detail="TTS synthesis failed.")

    return Response(
        content=audio_bytes,
        media_type="audio/mpeg",
        headers={
            "Content-Disposition": "inline; filename=speech.mp3",
            "Cache-Control": "public, max-age=86400"
        }
    )

@router.get("/tts")
def handle_google_tts_get(text: str, language_code: Optional[str] = "ml-IN"):
    """
    GET version for direct browser audio element playback.
    """
    if not text or not text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty.")

    audio_bytes = google_tts_service.synthesize_speech(text, language_code or "ml-IN")
    if not audio_bytes:
        raise HTTPException(status_code=500, detail="TTS synthesis failed.")

    return Response(
        content=audio_bytes,
        media_type="audio/mpeg",
        headers={
            "Content-Disposition": "inline; filename=speech.mp3",
            "Cache-Control": "public, max-age=86400"
        }
    )


