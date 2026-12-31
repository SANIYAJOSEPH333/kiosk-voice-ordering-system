# വൈന്നേരം — Voice-First Restaurant Self-Ordering Kiosk

A voice-first self-ordering kiosk web application for **വൈന്നേരം** (*Traditional Kerala Delicacies & Tea Stall*). Customers can browse the menu, add/modify/remove items, confirm orders, and view printable bills using touch **or** natural voice commands in **Malayalam, Manglish, and English**.

---

## Features

- **Voice Ordering Pipeline:** End-to-end speech-to-text, natural language understanding, conversational state machine, and text-to-speech (`ml-IN` support).
  - **Cloud STT:** Deepgram (`nova-2`) and Sarvam AI (`saaras:v4`) integration with audio upload support.
  - **NLU:** Rule-based phonetic/fuzzy matcher (`backend/voice/nlu.py`) plus optional Gemini (`gemini-1.5-flash`) Malayalam NLU (`backend/voice/gemini_nlu.py`) backed by a stateful ordering flow (`state_machine.py`).
  - **TTS:** Server-side speech synthesis endpoint (`/api/voice/tts`) alongside browser speech synthesis fallback.
- **Full Ordering Flow:** Welcome screen, categorized menu with local food imagery, quantity modal, cart management (add/update/remove), "Anything else?" prompt, cancel order flow, and GST-calculated bill screen with UPI VPA details.
- **Auto-Seeded SQLite Database:** Automatically initializes tables and seeds 3 categories and 10 Kerala menu items on backend startup (configurable for PostgreSQL via `DATABASE_URL`).
- **Single-URL Production Serving:** FastAPI serves both the REST API (`/api/*`) and the built frontend (`frontend/dist`) from port `8000`.

---

## Tech Stack

- **Backend:** Python 3.13, FastAPI, Uvicorn, SQLAlchemy, Pydantic Settings, SQLite (default)
- **Frontend:** React 19, TypeScript, Vite 8, Tailwind CSS 3, Lucide React, Canvas Confetti
- **Voice / AI Services:** Deepgram Nova-2 (STT), Sarvam Saaras v4 (Malayalam STT), Google Gemini (optional NLU)

---

## Project Structure

```text
kiosk-voice-ordering-system/
├── backend/
│   ├── main.py                 # FastAPI app, CORS, static images & SPA serving
│   ├── config.py               # Environment settings (Pydantic Settings)
│   ├── database/
│   │   ├── database.py         # SQLAlchemy engine & session
│   │   ├── seed.py             # Auto-seeds categories, products & default admin
│   │   └── update_images.py    # Helper for updating image paths
│   ├── models/models.py        # ORM models
│   ├── schemas/schemas.py      # Request/response schemas
│   ├── routes/
│   │   ├── menu.py             # Categories & products endpoints
│   │   ├── orders.py           # Order creation & lookup
│   │   ├── bills.py            # Bill generation endpoint
│   │   └── voice.py            # Voice processing, STT & TTS endpoints
│   ├── voice/
│   │   ├── stt_service.py      # Deepgram / Sarvam STT integration
│   │   ├── gemini_nlu.py       # Gemini-based Malayalam NLU
│   │   ├── nlu.py              # Local rule & phonetic NLU engine
│   │   ├── product_knowledge.py# Menu aliases & Malayalam/Manglish mapping
│   │   ├── state_machine.py    # Conversational kiosk order state machine
│   │   └── tts_service.py      # Text-to-speech synthesis
│   └── tests/                  # Pytest unit & regression suites
├── frontend/
│   ├── public/images/          # Local menu & category photos
│   ├── src/
│   │   ├── components/         # Welcome, Menu, FoodCard, Cart, Bill, VoiceStatusBar, modals
│   │   ├── services/api.ts     # Backend API client
│   │   ├── state/OrderContext.tsx
│   │   └── voice/              # Browser speech recognition & synthesis wrappers
│   ├── package.json
│   └── vite.config.ts          # Dev server proxy to :8000
├── .env.example                # Environment variable template
├── .gitignore
├── restaurant_voice_training.json
└── test_*.py / verify_*.py     # Scenario & end-to-end verification scripts
```

---

## Seeded Menu

| Category | Item | Price (₹) | Unit |
| :--- | :--- | :---: | :--- |
| Snacks | Pazham Pori | 10 | piece |
| Snacks | Ulli Vada | 10 | piece |
| Snacks | Parippu Vada | 10 | piece |
| Snacks | Medhu Vada | 10 | piece |
| Snacks | Mulaku Bajji | 10 | piece |
| Snacks | Egg Bajji | 15 | piece |
| Snacks | Chicken Cutlet | 25 | piece |
| Beverages | Tea | 10 | cup |
| Beverages | Coffee | 10 | cup |
| Meals | Paal Kappa & Fish Curry | 100 | plate |

---

## Getting Started

### 1. Configure Environment Variables

Copy `.env.example` to `.env` in the project root and fill in your API keys as needed:

```bash
cp .env.example .env
```

Key variables (see [`.env.example`](.env.example) and [`backend/config.py`](backend/config.py)):

| Variable | Description | Default |
| :--- | :--- | :--- |
| `DEEPGRAM_API_KEY` | Deepgram Nova-2 STT API key | `""` |
| `DEEPGRAM_MODEL` | Deepgram model name | `nova-2` |
| `SARVAM_API_KEY` | Sarvam AI STT API key (Malayalam) | `""` |
| `SARVAM_MODEL` | Sarvam model name | `saaras:v4` |
| `GEMINI_API_KEY` | Optional Gemini API key for NLU | `""` |
| `GEMINI_MODEL` | Gemini model name | `gemini-1.5-flash` |
| `DATABASE_URL` | SQLAlchemy database URL | `sqlite:///./kiosk.db` |
| `RESTAURANT_NAME` | Displayed kiosk restaurant name | `വൈന്നേരം` |
| `RESTAURANT_TAGLINE` | Tagline shown on the kiosk | `Traditional Kerala Delicacies & Tea Stall` |
| `UPI_VPA` | UPI ID for bill payments | `vainneram@upi` |
| `TAX_RATE` | GST tax rate | `0.05` |

### 2. Run the Backend

From the project root:

```bash
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

On startup, the backend automatically creates and seeds `kiosk.db` if it does not exist.

- **Health check:** `http://localhost:8000/api/health`
- **Swagger API docs:** `http://localhost:8000/docs`

### 3. Run the Frontend (Development)

```bash
cd frontend
npm install
npm run dev
```

Vite runs at `http://localhost:5173` and proxies `/api` and `/images` requests to `http://127.0.0.1:8000`.

### 4. Production Build (Single URL)

```bash
cd frontend
npm run build
```

Once built, `http://localhost:8000` serves both the frontend SPA and backend API from the FastAPI server.

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service health check |
| `GET` | `/api/menu/categories` | List all menu categories |
| `GET` | `/api/menu/products` | List menu products |
| `GET` | `/api/menu/products/{product_id}` | Get a single product by ID |
| `POST` | `/api/orders` | Create a new order |
| `GET` | `/api/orders/{order_id}` | Retrieve an order by ID |
| `GET` | `/api/bills/{order_id}` | Get the generated bill (with GST) for an order |
| `POST` | `/api/voice/process` | Process transcribed text through NLU & state machine |
| `POST` | `/api/voice/process-audio` | Transcribe audio and process the order command |
| `POST` | `/api/voice/transcribe` | Speech-to-text transcription |
| `POST` / `GET` | `/api/voice/tts` | Synthesize speech audio |

---

## Testing

Run the backend test suite with pytest:

```bash
pytest backend/tests
```

Additional root-level scenario and verification scripts (e.g., `test_order_only_scenarios.py`, `test_cart_and_confirmation_scenarios.py`, `verify_bill_printing.py`) can be executed directly with Python.

---

## Notes

- `.env`, `kiosk.db`, `node_modules/`, `frontend/dist/`, temporary audio files, and archive files are excluded via `.gitignore`.
- The default seeded staff account is for local demo/testing (`admin@kiosk.local` / `admin123` in `backend/database/seed.py`) — change or remove it before any public deployment.
