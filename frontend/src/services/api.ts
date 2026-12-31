import type { Category, Product, Order, Bill, VoiceProcessPayload, VoiceProcessResult } from "../types";

const API_BASE =
  import.meta.env.VITE_API_URL ||
  (typeof window !== "undefined" && window.location.port === "5173"
    ? "http://localhost:8000/api"
    : "/api");

export async function fetchCategories(): Promise<Category[]> {
  const res = await fetch(`${API_BASE}/menu/categories`);
  if (!res.ok) throw new Error("Failed to load categories");
  return res.json();
}

export async function fetchProducts(categoryId?: number, search?: string): Promise<Product[]> {
  const params = new URLSearchParams();
  if (categoryId !== undefined && categoryId !== null) {
    params.append("category_id", categoryId.toString());
  }
  if (search) {
    params.append("search", search);
  }
  const url = `${API_BASE}/menu/products${params.toString() ? `?${params.toString()}` : ""}`;
  const res = await fetch(url);
  if (!res.ok) throw new Error("Failed to load menu products");
  return res.json();
}

export async function fetchProductById(productId: number): Promise<Product> {
  const res = await fetch(`${API_BASE}/menu/products/${productId}`);
  if (!res.ok) throw new Error("Product not found");
  return res.json();
}

export async function createOrder(items: { product_id: number; quantity: number }[]): Promise<Order> {
  const res = await fetch(`${API_BASE}/orders`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ items }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Failed to create order" }));
    throw new Error(err.detail || "Order creation failed");
  }
  return res.json();
}

export async function fetchBill(orderId: number): Promise<Bill> {
  const res = await fetch(`${API_BASE}/bills/${orderId}`);
  if (!res.ok) throw new Error("Failed to load bill");
  return res.json();
}

export async function processVoiceInput(payload: VoiceProcessPayload): Promise<VoiceProcessResult> {
  console.log(`[VOICE FRONTEND]\nSending text transcript: "${payload.transcript}" in state [${payload.current_state}]`);
  try {
    const res = await fetch(`${API_BASE}/voice/process`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      console.warn(`[VOICE_ERROR] Server returned error ${res.status}`);
      throw new Error(`Voice processing failed with status ${res.status}`);
    }
    const data = await res.json();
    console.log(`[VOICE FRONTEND]\nTranscript processed: "${data.normalized_text || payload.transcript}" (Intent: ${data.intent})`);
    return data;
  } catch (err: any) {
    console.warn(`[VOICE_ERROR] Network/API Error in processVoiceInput: ${err.message}`);
    throw err;
  }
}

export async function processVoiceAudio(
  audioBlob: Blob,
  currentState: string,
  selectedProductId: number | null,
  cartItems: any[],
  languageCode: string = "ml-IN"
): Promise<VoiceProcessResult> {
  const filename = audioBlob.type.includes("wav") ? "user_speech.wav" : "user_speech.webm";
  console.log(`[STT] request started`);
  console.log(`[STT] Blob MIME type: ${audioBlob.type}`);
  console.log(`[STT] Blob size: ${audioBlob.size} bytes`);
  console.log(`[STT] FormData field name: file`);
  console.log(`[STT] filename: ${filename}`);
  
  const formData = new FormData();
  formData.append("file", audioBlob, filename);
  formData.append("current_state", currentState);
  if (selectedProductId) {
    formData.append("selected_product_id", selectedProductId.toString());
  }
  formData.append("cart_items", JSON.stringify(cartItems));
  formData.append("language_code", languageCode);

  try {
    console.log(`[STT] request sent to ${API_BASE}/voice/process-audio`);
    const res = await fetch(`${API_BASE}/voice/process-audio`, {
      method: "POST",
      body: formData,
    });

    console.log(`[STT] HTTP response status: ${res.status}`);

    if (!res.ok) {
      const errText = await res.text();
      console.error(`[STT] error response (${res.status}): ${errText}`);
      throw new Error(`Voice audio processing failed with status ${res.status}: ${errText}`);
    }

    const data: VoiceProcessResult = await res.json();
    console.log(`[STT] backend response JSON:`, data);
    console.log(`[STT] transcript: "${data.normalized_text || ""}"`);
    return data;
  } catch (err: any) {
    console.error(`[STT] request failed: ${err.message}`);
    throw err;
  }
}

export async function transcribeAudioDirect(
  audioBlob: Blob,
  languageCode: string = "ml-IN"
): Promise<{ success: boolean; transcript: string; language_code: string; engine?: string; error?: string }> {
  console.log(`[STT] request started (direct transcribe)`);
  console.log(`[STT] audio bytes: ${audioBlob.size} (type: ${audioBlob.type})`);
  
  const formData = new FormData();
  formData.append("file", audioBlob, audioBlob.type.includes("wav") ? "test_speech.wav" : "test_speech.webm");
  formData.append("language_code", languageCode);

  try {
    console.log(`[STT] request sent to ${API_BASE}/voice/transcribe`);
    const res = await fetch(`${API_BASE}/voice/transcribe`, {
      method: "POST",
      body: formData,
    });

    console.log(`[STT] status: ${res.status}`);

    if (!res.ok) {
      const errText = await res.text();
      console.error(`[STT] error response (${res.status}): ${errText}`);
      throw new Error(`Transcription failed with status ${res.status}: ${errText}`);
    }

    const data = await res.json();
    console.log(`[STT] raw response:`, JSON.stringify(data));
    console.log(`[STT] transcript: "${data.transcript || ""}"`);
    return data;
  } catch (err: any) {
    console.error(`[STT] request failed: ${err.message}`);
    throw err;
  }
}

export async function fetchGoogleTTSAudio(text: string, languageCode: string = "ml-IN"): Promise<Blob> {
  console.log(`[TTS DEBUG] Calling endpoint: ${API_BASE}/voice/tts for text: "${text}" (${languageCode})`);
  const res = await fetch(`${API_BASE}/voice/tts`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, language_code: languageCode }),
  });
  console.log(`[TTS DEBUG] Endpoint response status: ${res.status}`);
  if (!res.ok) {
    const errText = await res.text().catch(() => "");
    console.error(`[TTS DEBUG] TTS request failed with status ${res.status}: ${errText}`);
    throw new Error(`TTS request failed with status ${res.status}: ${errText}`);
  }
  const blob = await res.blob();
  console.log(`[TTS DEBUG] Returned audio blob: ${blob.size} bytes (${blob.type})`);
  return blob;
}

