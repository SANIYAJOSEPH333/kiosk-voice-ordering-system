import io
import wave
import struct
import math
from fastapi.testclient import TestClient
from backend.main import app
from backend.voice.stt_service import stt_service

client = TestClient(app)

def generate_sine_wav(duration=1.0, freq=440, sample_rate=16000):
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        
        samples = bytearray()
        for i in range(int(sample_rate * duration)):
            val = int(8000 * math.sin(2 * math.pi * freq * i / sample_rate))
            samples.extend(struct.pack('<h', val))
        wf.writeframes(samples)
    return buf.getvalue()

def test_wav_reading():
    wav_bytes = generate_sine_wav()
    assert len(wav_bytes) > 44
    assert wav_bytes[:4] == b'RIFF'
    
    # Test fallback STT handler with this WAV
    result = stt_service._fallback_transcribe_wav(wav_bytes, language_code="en-IN")
    assert result.success is True

def test_transcribe_endpoint():
    wav_bytes = generate_sine_wav(duration=1.5)
    files = {"file": ("test_speech.wav", wav_bytes, "audio/wav")}
    data = {"language_code": "en-IN"}
    
    res = client.post("/api/voice/transcribe", files=files, data=data)
    assert res.status_code == 200
    res_data = res.json()
    assert "success" in res_data
    assert "transcript" in res_data

def test_process_audio_endpoint():
    wav_bytes = generate_sine_wav(duration=1.5)
    files = {"file": ("user_speech.wav", wav_bytes, "audio/wav")}
    data = {
        "current_state": "MENU",
        "cart_items": "[]",
        "language_code": "en-IN"
    }
    
    res = client.post("/api/voice/process-audio", files=files, data=data)
    assert res.status_code == 200
    res_data = res.json()
    assert "intent" in res_data
    assert "next_state" in res_data

def test_deepgram_stt_service_initialization():
    from backend.voice.stt_service import DeepgramSTTService
    svc = DeepgramSTTService(deepgram_api_key="test_key_dg", deepgram_model="nova-2")
    assert svc.deepgram_api_key == "test_key_dg"
    assert svc.deepgram_model == "nova-2"
    assert "deepgram.com" in svc.deepgram_api_url

