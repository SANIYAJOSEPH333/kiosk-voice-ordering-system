import React, { createContext, useContext, useState, useEffect, useRef, useCallback } from "react";
import type {
  Category,
  Product,
  CartItem,
  Bill,
  ConversationState,
  VoiceStatus,
  VoiceProcessPayload,
  VoiceProcessResult,
} from "../types";
import {
  fetchCategories,
  fetchProducts,
  createOrder as apiCreateOrder,
  fetchBill as apiFetchBill,
  processVoiceInput,
  processVoiceAudio,
} from "../services/api";
import {
  speechRecognizer,
  audioRecorder,
  vadMonitor,
  resumeGlobalAudioContext,
} from "../voice/speechRecognition";
import { speechSynthesizer } from "../voice/speechSynthesis";

interface OrderContextType {
  conversationState: ConversationState;
  voiceStatus: VoiceStatus;
  categories: Category[];
  products: Product[];
  selectedCategory: number | null;
  setSelectedCategory: (catId: number | null) => void;
  cart: CartItem[];
  subtotal: number;
  tax: number;
  total: number;
  selectedProduct: Product | null;
  selectedQuantity: number;
  setSelectedQuantity: (qty: number) => void;
  recommendedProducts: Product[];
  getRelatedProducts: (product?: Product | null) => Product[];
  currentBill: Bill | null;
  liveTranscript: string;
  machineSpeech: string;
  promptTitle: string;
  promptSubtitle: string;
  micError: string | null;
  isLoading: boolean;
  lastAddedItem: { product: Product; quantity: number } | null;

  // Actions
  startKiosk: () => void;
  selectProduct: (product: Product) => void;
  addProductToCart: (product: Product, qty: number) => void;
  setQuantityAndAdd: (qty: number) => void;
  answerAnythingElse: (wantsMore: boolean) => void;
  confirmOrder: () => Promise<void>;
  rejectOrderConfirmation: () => void;
  cancelOrder: () => void;
  updateCartItemQty: (productId: number, newQty: number) => void;
  removeCartItem: (productId: number) => void;
  toggleMic: () => void;
  manualSpeak: (text: string) => void;
  handleManualTextInput: (text: string) => void;
}

const PRODUCT_PAIRING_NAMES: Record<string, string[]> = {
  "Neyyappam": ["Kerala Tea", "Filter Coffee"],
  "Pazham Pori": ["Kerala Tea", "Filter Coffee"],
  "Parippu Vada": ["Kerala Tea", "Filter Coffee"],
  "Uzhunnu Vada": ["Kerala Tea", "Sambar Vada"],
  "Sambar Vada": ["Kerala Tea", "Filter Coffee"],
  "Mulaku Bajji": ["Kerala Tea", "Filter Coffee"],
  "Chicken Samosa": ["Kerala Tea", "Lime Juice"],
  "Kerala Tea": ["Pazham Pori", "Parippu Vada", "Neyyappam", "Chicken Samosa"],
  "Filter Coffee": ["Uzhunnu Vada", "Parippu Vada", "Neyyappam"],
  "Lime Juice": ["Chicken Samosa", "Mulaku Bajji"],
};

const OrderContext = createContext<OrderContextType | undefined>(undefined);

export const OrderProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [conversationState, setConversationState] = useState<ConversationState>("WELCOME");
  const [voiceStatus, setVoiceStatus] = useState<VoiceStatus>("IDLE");
  const [categories, setCategories] = useState<Category[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [selectedCategory, setSelectedCategory] = useState<number | null>(null);

  const [cart, setCart] = useState<CartItem[]>([]);
  const [selectedProduct, setSelectedProduct] = useState<Product | null>(null);
  const [selectedQuantity, setSelectedQuantity] = useState<number>(1);
  const [lastAddedItem, setLastAddedItem] = useState<{ product: Product; quantity: number } | null>(null);
  const [recommendedProducts, setRecommendedProducts] = useState<Product[]>([]);
  const [currentBill, setCurrentBill] = useState<Bill | null>(null);

  const [liveTranscript, setLiveTranscript] = useState<string>("");
  const [machineSpeech, setMachineSpeech] = useState<string>("");
  const [promptTitle, setPromptTitle] = useState<string>("സ്വാഗതം");
  const [promptSubtitle, setPromptSubtitle] = useState<string>("തുടങ്ങാൻ START അമർത്തുക.");
  const [micError, setMicError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);

  const stateRef = useRef({
    conversationState,
    selectedProduct,
    selectedQuantity,
    cart,
    products,
  });

  const lastSpeechStartTimeRef = useRef<number>(0);
  const lastSpokenPhraseRef = useRef<string>("");

  useEffect(() => {
    stateRef.current = {
      conversationState,
      selectedProduct,
      selectedQuantity,
      cart,
      products,
    };
  }, [conversationState, selectedProduct, selectedQuantity, cart, products]);

  // Load menu items on initial mount
  useEffect(() => {
    async function loadInitialData() {
      try {
        setIsLoading(true);
        const [cats, prods] = await Promise.all([
          fetchCategories(),
          fetchProducts(),
        ]);
        setCategories(cats);
        setProducts(prods);
      } catch (err) {
        console.error("Failed to load kiosk menu:", err);
      } finally {
        setIsLoading(false);
      }
    }
    loadInitialData();
  }, []);

  // Cart financial calculations
  const subtotal = cart.reduce((sum, item) => sum + item.item_total, 0);
  const tax = Math.round(subtotal * 0.05 * 100) / 100;
  const total = Math.round((subtotal + tax) * 100) / 100;

  const getQuantityQuestion = (product: Product) => {
    const unit = product.unit.toLowerCase();
    if (unit === "cup") return `എത്ര കപ്പ് ${product.name} വേണം?`;
    if (unit === "plate") return `എത്ര പ്ലേറ്റ് ${product.name} വേണം?`;
    return `എത്ര ${product.name} വേണം?`;
  };

  const getRelatedProducts = useCallback((targetProd?: Product | null): Product[] => {
    const allProds = stateRef.current.products;
    if (allProds.length === 0) return [];

    if (targetProd) {
      const pairedNames = PRODUCT_PAIRING_NAMES[targetProd.name] || [];
      return allProds.filter(p => pairedNames.includes(p.name));
    }

    const currentCart = stateRef.current.cart;
    if (currentCart.length > 0) {
      const cartProdNames = new Set(currentCart.map(c => c.product.name));
      const pairedNamesList: string[] = [];

      for (let i = currentCart.length - 1; i >= 0; i--) {
        const item = currentCart[i];
        const names = PRODUCT_PAIRING_NAMES[item.product.name] || [];
        for (const n of names) {
          if (!cartProdNames.has(n) && !pairedNamesList.includes(n)) {
            pairedNamesList.push(n);
          }
        }
      }
      const matched = allProds.filter(p => pairedNamesList.includes(p.name));
      if (matched.length > 0) return matched.slice(0, 4);
    }

    const defaultPopular = ["Kerala Tea", "Pazham Pori", "Filter Coffee", "Parippu Vada"];
    return allProds.filter(p => defaultPopular.includes(p.name)).slice(0, 4);
  }, []);

  // Async Speech Callbacks Refs
  const handleVoiceTranscriptRef = useRef<(transcript: string, isFinal: boolean) => void>(() => {});
  const handleMicStatusRef = useRef<(isListening: boolean) => void>(() => {});
  const handleMicErrorRef = useRef<(err: string) => void>(() => {});
  const handleAudioRecordedRef = useRef<(blob: Blob) => void>(() => {});

  const stopListening = useCallback(() => {
    console.log("[VOICE] stopListening requested");
    audioRecorder.stopRecording(true);
    speechRecognizer.stop();
    setVoiceStatus("IDLE");
  }, []);

  const cancelOrder = useCallback(() => {
    speechSynthesizer.cancel();
    speechRecognizer.stop();
    audioRecorder.stopRecording(true);
    setCart([]);
    setSelectedProduct(null);
    setSelectedQuantity(1);
    setRecommendedProducts([]);
    setCurrentBill(null);
    setLiveTranscript("");
    setMachineSpeech("");
    setMicError(null);
    setConversationState("WELCOME");
    setPromptTitle("സ്വാഗതം");
    setPromptSubtitle("തുടങ്ങാൻ START ബട്ടൺ അമർത്തുക.");
    stopListening();
  }, [stopListening]);

  const isStartingListeningRef = useRef<boolean>(false);

  const startListening = useCallback(async () => {
    console.log(`[VOICE FLOW] startListening() called (isSpeaking=${speechSynthesizer.isSpeaking()}, state=${stateRef.current.conversationState})`);
    if (speechSynthesizer.isSpeaking()) {
      console.log("[VOICE FLOW] startListening deferred: Assistant is currently speaking");
      return;
    }
    if (audioRecorder.isListeningNow() || isStartingListeningRef.current) {
      console.log("[VOICE FLOW] Already listening or starting, skipping duplicate startListening");
      return;
    }
    isStartingListeningRef.current = true;
    try {
      await resumeGlobalAudioContext();
      console.log("[VOICE FLOW] Resumed AudioContext for listening");
      console.log("[VOICE] state changed: LISTENING (active continuous microphone)");
      setMicError(null);
      setVoiceStatus("LISTENING");

      // Start raw audio recording pipeline (Sarvam Saaras v4 authoritative backend STT)
      console.log("[VOICE FLOW] Calling audioRecorder.startRecording()");
      audioRecorder.startRecording(
        (blob) => handleAudioRecordedRef.current(blob),
        (s) => handleMicStatusRef.current(s),
        (e) => handleMicErrorRef.current(e)
      );
    } catch (e: any) {
      console.warn("[VOICE FLOW] startListening setup notice:", e);
    } finally {
      isStartingListeningRef.current = false;
    }
  }, []);

  // Machine Speech helper that synchronizes voice state & cleanly yields to listening
  const speakMachineText = useCallback((text: string, onDone?: () => void) => {
    if (!text || !text.trim()) {
      if (onDone) onDone();
      return;
    }

    console.log(`[VOICE FLOW] speakMachineText() called for: "${text}"`);
    console.log(`[VOICE] state changed: SPEAKING ("${text}")`);
    setMachineSpeech(text);
    setVoiceStatus("SPEAKING");
    lastSpeechStartTimeRef.current = Date.now();
    lastSpokenPhraseRef.current = text;
    
    // Mute microphone immediately so the assistant is never cut off by its own voice
    speechRecognizer.setMutedForTTS(true);
    speechRecognizer.resetTurn();

    speechSynthesizer.speak(
      text,
      () => {
        console.log("[VOICE FLOW] speakMachineText onStart fired");
        setVoiceStatus("SPEAKING");
        lastSpeechStartTimeRef.current = Date.now();
        speechRecognizer.setMutedForTTS(true);
      },
      () => {
        // ASSISTANT FINISHED SPEAKING -> IMMEDIATE UNMUTE -> LISTENING
        console.log("[VOICE FLOW] speakMachineText onEnd fired -> unlocking mic & starting listening");
        speechRecognizer.resetTurn();
        speechRecognizer.setMutedForTTS(false);

        const currentState = stateRef.current.conversationState;
        if (currentState !== "END") {
          console.log(`[VOICE] state changed: LISTENING (state=${currentState})`);
          setVoiceStatus("LISTENING");
          startListening();
        } else {
          setVoiceStatus("IDLE");
        }
        if (onDone) onDone();
      },
      1.15
    );
  }, [startListening]);

  const addProductToCart = useCallback((prod: Product, qty: number) => {
    if (!prod || qty <= 0) return;

    setLastAddedItem({ product: prod, quantity: qty });

    setCart(prev => {
      const existing = prev.find(item => item.product.id === prod.id);
      if (existing) {
        return prev.map(item =>
          item.product.id === prod.id
            ? {
                ...item,
                quantity: item.quantity + qty,
                item_total: (item.quantity + qty) * prod.price,
              }
            : item
        );
      }
      return [...prev, { product: prod, quantity: qty, item_total: qty * prod.price }];
    });

    setSelectedProduct(null);
    setSelectedQuantity(1);
    setConversationState("ASKING_ANYTHING_ELSE");
  }, []);

  const selectProduct = useCallback((product: Product) => {
    setSelectedProduct(product);
    setSelectedQuantity(1);
    setConversationState("ASKING_QUANTITY");

    const question = getQuantityQuestion(product);
    setPromptTitle(product.name);
    setPromptSubtitle(`₹${product.price} / ${product.unit} — ${question}`);
    speakMachineText(question);
  }, [speakMachineText]);

  const setQuantityAndAdd = useCallback((qty: number) => {
    const prod = stateRef.current.selectedProduct;
    if (!prod || qty <= 0) return;

    addProductToCart(prod, qty);

    const confirmationText = "വേറെ എന്തെങ്കിലും വേണോ?";
    setPromptTitle(`${qty} × ${prod.name} ചേർത്തു`);
    setPromptSubtitle(confirmationText);
    speakMachineText(confirmationText);
  }, [addProductToCart, speakMachineText]);

  const answerAnythingElse = useCallback((wantsMore: boolean) => {
    if (wantsMore) {
      setSelectedProduct(null);
      setConversationState("MENU");
      setPromptTitle("ഞങ്ങളുടെ മെനു");
      setPromptSubtitle("വിഭവങ്ങൾ തിരഞ്ഞെടുക്കൂ");
    } else {
      setConversationState("CART");
      const currentCart = stateRef.current.cart;
      const currentSubtotal = currentCart.reduce((s, i) => s + i.item_total, 0);
      const currentTotal = Math.round(currentSubtotal * 1.05);

      const cartSpeech = `ശരി! ഇതാണ് നിങ്ങളുടെ കാർട്ട്. നിങ്ങളുടെ ആകെ തുക ${currentTotal} രൂപയാണ്. ഈ ഓർഡർ തുടരട്ടേ?`;
      setPromptTitle("നിങ്ങളുടെ കാർട്ട്");
      setPromptSubtitle(`ആകെ തുക: ₹${currentTotal}. ഈ ഓർഡർ തുടരട്ടേ?`);
      speakMachineText(cartSpeech);
    }
  }, [speakMachineText]);

  const confirmOrder = useCallback(async () => {
    try {
      setIsLoading(true);
      const currentCart = stateRef.current.cart;
      if (currentCart.length === 0) {
        setIsLoading(false);
        return;
      }

      const itemsPayload = currentCart.map(item => ({
        product_id: item.product.id,
        quantity: item.quantity,
      }));

      const createdOrder = await apiCreateOrder(itemsPayload);
      const billData = await apiFetchBill(createdOrder.id);

      setCurrentBill(billData);
      setConversationState("BILL");
      setVoiceStatus("IDLE");

      stopListening();

      const finalSpeech = `ഇതാണ് നിങ്ങളുടെ ബിൽ. നിങ്ങളുടെ ആകെ തുക ${Math.round(billData.total)} രൂപയാണ്. പണം അടയ്ക്കുന്നതിനായി സ്ക്രീനിലുള്ള ക്യു ആർ കോഡ് സ്കാൻ ചെയ്യുക. നന്ദി!`;
      setPromptTitle("ഓർഡർ സ്ഥിരീകരിച്ചു & ബിൽ തയ്യാറായി");
      setPromptSubtitle(`ഓർഡർ #${billData.order_number}`);

      speakMachineText(finalSpeech);
    } catch (err) {
      console.error("Order creation failed:", err);
      setPromptSubtitle("ഓർഡർ ചെയ്യാൻ കഴിഞ്ഞില്ല. ദയവായി വീണ്ടും ശ്രമിക്കുക.");
    } finally {
      setIsLoading(false);
    }
  }, [speakMachineText, stopListening]);

  const rejectOrderConfirmation = useCallback(() => {
    setConversationState("CART");
    setPromptTitle("കാർട്ടിൽ മാറ്റങ്ങൾ വരുത്താം");
    setPromptSubtitle("വിഭവങ്ങൾ കൂട്ടുകയോ കുറയ്ക്കുകയോ ചെയ്യാം.");
    speakMachineText("ഓർഡർ സ്ഥിരീകരിച്ചിട്ടില്ല. നിങ്ങൾക്ക് കൂടുതൽ വിഭവങ്ങൾ ചേർക്കുകയോ മാറ്റുകയോ ചെയ്യാം.");
  }, [speakMachineText]);

  const updateCartItemQty = useCallback((productId: number, newQty: number) => {
    if (newQty <= 0) {
      removeCartItem(productId);
      return;
    }
    setCart(prev =>
      prev.map(item =>
        item.product.id === productId
          ? { ...item, quantity: newQty, item_total: newQty * item.product.price }
          : item
      )
    );
  }, []);

  const removeCartItem = useCallback((productId: number) => {
    setCart(prev => {
      const filtered = prev.filter(item => item.product.id !== productId);
      if (filtered.length === 0) {
        setConversationState("MENU");
        speakMachineText("നിങ്ങളുടെ കാർട്ട് ശൂന്യമാണ്. മെനുവിലേക്ക് മടങ്ങുന്നു.");
      }
      return filtered;
    });
  }, [speakMachineText]);

  // Central response handler from Backend Voice Engine
  const applyBackendResponse = useCallback((res: VoiceProcessResult) => {
    const responseId = `${res.intent}_${res.action}_${res.matched_product?.id || ""}_${res.quantity || ""}_${Date.now()}`;
    console.log(`[VOICE RESPONSE APPLY] responseId=${responseId}`);
    console.log(`[VOICE RESPONSE APPLY] action=${res.action}`);

    console.log(`[REMOVE LIVE DEBUG] transcript="${res.normalized_text || ""}"`);
    console.log(`[REMOVE LIVE DEBUG] backend intent="${res.intent}"`);
    console.log(`[REMOVE LIVE DEBUG] backend action="${res.action}"`);
    console.log(`[REMOVE LIVE DEBUG] backend quantity=${res.quantity}`);
    console.log(`[REMOVE LIVE DEBUG] backend matched_product="${res.matched_product?.name || "None"}"`);
    console.log(`[REMOVE LIVE DEBUG] frontend received response=`, res);

    console.log(`[REMOVE TRACE] frontend_received_action=${res.action}`);

    if (res.related_products && res.related_products.length > 0) {
      setRecommendedProducts(res.related_products);
    }

    if (res.action === "CANCEL_ORDER") {
      cancelOrder();
      console.log(`[VOICE RESPONSE APPLY] applied=true`);
      return;
    }

    if (res.action === "REMOVE_ITEM") {
      const prodToRemove = res.matched_product || stateRef.current.selectedProduct;

      setCart(prev => {
        const cartBeforeStr = JSON.stringify(prev.map(i => `${i.product.name} × ${i.quantity}`));
        console.log(`[REMOVE LIVE DEBUG] frontend cart before=${cartBeforeStr}`);
        console.log(`[REMOVE TRACE] cart_before=${cartBeforeStr}`);

        const itemInCart = prev.find(
          item =>
            (prodToRemove && (item.product.id === prodToRemove.id || item.product.name.toLowerCase() === prodToRemove.name.toLowerCase()))
        );
        const currentCartQty = itemInCart ? itemInCart.quantity : 0;
        const removeQty = (res.quantity && res.quantity > 0) ? res.quantity : null;

        let resultingQty = 0;
        let op = "REMOVE_ITEM";

        if (removeQty === null || removeQty === undefined) {
          resultingQty = 0;
          op = "REMOVE_ITEM";
        } else if (removeQty < currentCartQty) {
          resultingQty = currentCartQty - removeQty;
          op = "DECREASE_QUANTITY";
        } else {
          // removeQty >= currentCartQty: remove all available items, never allow negative quantity
          resultingQty = 0;
          op = "REMOVE_ITEM";
        }

        console.log(`[QUANTITY REMOVE DEBUG] product=${prodToRemove?.name || (itemInCart ? itemInCart.product.name : "Unknown")}`);
        console.log(`[QUANTITY REMOVE DEBUG] currentQty=${currentCartQty}`);
        console.log(`[QUANTITY REMOVE DEBUG] requestedRemoveQty=${removeQty}`);
        console.log(`[QUANTITY REMOVE DEBUG] resultingQty=${resultingQty}`);
        console.log(`[QUANTITY REMOVE DEBUG] operation=${op}`);

        console.log(`[REMOVE LIVE DEBUG] frontend operation=${op} (removeQty=${removeQty}, currentQty=${currentCartQty}, resultingQty=${resultingQty})`);
        console.log(`[REMOVE TRACE] frontend_operation=${op} (removeQty=${removeQty}, currentQty=${currentCartQty}, resultingQty=${resultingQty})`);

        if (op === "STAY") {
          return prev;
        }

        const updated = prev.map(item => {
          const isMatch = prodToRemove
            ? (item.product.id === prodToRemove.id || item.product.name.toLowerCase() === prodToRemove.name.toLowerCase())
            : false;

          if (isMatch) {
            if (op === "REMOVE_ITEM" || resultingQty <= 0) {
              return null; // Full removal
            }
            return {
              ...item,
              quantity: resultingQty,
              item_total: resultingQty * item.product.price,
            };
          }
          return item;
        }).filter((item): item is CartItem => item !== null);

        const cartAfterStr = JSON.stringify(updated.map(i => `${i.product.name} × ${i.quantity}`));
        console.log(`[REMOVE LIVE DEBUG] frontend cart after=${cartAfterStr}`);
        console.log(`[REMOVE TRACE] cart_after=${cartAfterStr}`);

        if (updated.length === 0) {
          setConversationState("MENU");
        }
        return updated;
      });

      if (res.next_state) {
        setConversationState(res.next_state);
      }
      setPromptTitle(res.prompt_title || (prodToRemove ? `${prodToRemove.name} മാറ്റി` : "വിഭവം മാറ്റി"));
      if (res.prompt_subtitle) setPromptSubtitle(res.prompt_subtitle);
      if (res.spoken_response) speakMachineText(res.spoken_response);
      console.log(`[VOICE RESPONSE APPLY] applied=true`);
      return;
    }

    if (res.action === "ADD_ITEM") {
      if (res.matched_items && res.matched_items.length > 0) {
        setLastAddedItem({ product: res.matched_items[0].product, quantity: res.matched_items[0].quantity });
        setCart(prev => {
          const cartBeforeStr = JSON.stringify(prev.map(i => `${i.product.name} × ${i.quantity}`));
          console.log(`[REMOVE LIVE DEBUG] frontend cart before=${cartBeforeStr}`);
          console.log(`[REMOVE LIVE DEBUG] frontend operation=ADD_MULTI`);

          const updated = [...prev];
          for (const item of res.matched_items!) {
            if (!item.product || item.quantity <= 0) continue;
            const existingIdx = updated.findIndex(ci => ci.product.id === item.product.id || ci.product.name.toLowerCase() === item.product.name.toLowerCase());
            if (existingIdx >= 0) {
              const existing = updated[existingIdx];
              const newQty = existing.quantity + item.quantity;
              updated[existingIdx] = {
                ...existing,
                quantity: newQty,
                item_total: newQty * item.product.price,
              };
            } else {
              updated.push({
                product: item.product,
                quantity: item.quantity,
                item_total: item.quantity * item.product.price,
              });
            }
          }
          const cartAfterStr = JSON.stringify(updated.map(i => `${i.product.name} × ${i.quantity}`));
          console.log(`[REMOVE LIVE DEBUG] frontend cart after=${cartAfterStr}`);
          return updated;
        });
        setSelectedProduct(null);
        setSelectedQuantity(1);
        setConversationState(res.next_state || "ASKING_ANYTHING_ELSE");
        setPromptTitle(res.prompt_title || "വിഭവങ്ങൾ ചേർത്തു");
        if (res.prompt_subtitle) setPromptSubtitle(res.prompt_subtitle);
        if (res.spoken_response) speakMachineText(res.spoken_response);
        console.log(`[VOICE RESPONSE APPLY] applied=true`);
        return;
      }

      if (res.quantity) {
        const prodToAdd = res.matched_product || stateRef.current.selectedProduct;
        if (prodToAdd) {
          setLastAddedItem({ product: prodToAdd, quantity: res.quantity });
          setCart(prev => {
            const cartBeforeStr = JSON.stringify(prev.map(i => `${i.product.name} × ${i.quantity}`));
            console.log(`[REMOVE LIVE DEBUG] frontend cart before=${cartBeforeStr}`);
            console.log(`[REMOVE LIVE DEBUG] frontend operation=ADD (qty=${res.quantity})`);

            const existingIdx = prev.findIndex(ci => ci.product.id === prodToAdd.id || ci.product.name.toLowerCase() === prodToAdd.name.toLowerCase());
            let updated: CartItem[];
            if (existingIdx >= 0) {
              const existing = prev[existingIdx];
              const newQty = existing.quantity + res.quantity!;
              updated = prev.map((ci, idx) =>
                idx === existingIdx
                  ? { ...existing, quantity: newQty, item_total: newQty * prodToAdd.price }
                  : ci
              );
            } else {
              updated = [...prev, { product: prodToAdd, quantity: res.quantity!, item_total: res.quantity! * prodToAdd.price }];
            }
            const cartAfterStr = JSON.stringify(updated.map(i => `${i.product.name} × ${i.quantity}`));
            console.log(`[REMOVE LIVE DEBUG] frontend cart after=${cartAfterStr}`);
            return updated;
          });
        }
        setSelectedProduct(null);
        setSelectedQuantity(1);
        setConversationState(res.next_state || "ASKING_ANYTHING_ELSE");
        setPromptTitle(res.prompt_title || `${res.quantity} എണ്ണം ചേർത്തു`);
        if (res.prompt_subtitle) setPromptSubtitle(res.prompt_subtitle);
        if (res.spoken_response) speakMachineText(res.spoken_response);
        console.log(`[VOICE RESPONSE APPLY] applied=true`);
        return;
      }
    }

    if (res.action === "RECOMMEND_PAIRING") {
      if (res.related_products && res.related_products.length > 0) {
        setRecommendedProducts(res.related_products);
      }
      setConversationState(res.next_state || "ASKING_ANYTHING_ELSE");
      setPromptTitle(res.prompt_title || "നിങ്ങൾക്കായി നിർദ്ദേശിക്കുന്നത്");
      if (res.prompt_subtitle) setPromptSubtitle(res.prompt_subtitle);
      if (res.spoken_response) speakMachineText(res.spoken_response);
      console.log(`[VOICE RESPONSE APPLY] applied=true`);
      return;
    }

    if (res.action === "SELECT_PRODUCT" && res.matched_product) {
      setSelectedProduct(res.matched_product);
      setSelectedQuantity(1);
      setConversationState("ASKING_QUANTITY");
      setPromptTitle(res.prompt_title || res.matched_product.name);
      if (res.prompt_subtitle) setPromptSubtitle(res.prompt_subtitle);
      if (res.spoken_response) speakMachineText(res.spoken_response);
      console.log(`[VOICE RESPONSE APPLY] applied=true`);
      return;
    }

    if (res.action === "PROCEED_CART") {
      answerAnythingElse(false);
      console.log(`[VOICE RESPONSE APPLY] applied=true`);
      return;
    }

    if (res.action === "START_ORDER") {
      setSelectedProduct(null);
      setConversationState("MENU");
      setPromptTitle(res.prompt_title || "ഞങ്ങളുടെ മെനു");
      setPromptSubtitle(res.prompt_subtitle || "നമസ്കാരം! വൈന്നേരത്തിലേക്ക് സ്വാഗതം. എന്താണ് കഴിക്കാൻ വേണ്ടത്?");
      if (res.spoken_response) speakMachineText(res.spoken_response);
      console.log(`[VOICE RESPONSE APPLY] applied=true`);
      return;
    }

    if (res.action === "SHOW_MENU") {
      setSelectedProduct(null);
      setConversationState("MENU");
      setPromptTitle(res.prompt_title || "ഞങ്ങളുടെ മെനു");
      setPromptSubtitle(res.prompt_subtitle || "എന്താണ് കഴിക്കാൻ വേണ്ടത്?");
      if (res.spoken_response) speakMachineText(res.spoken_response);
      console.log(`[VOICE RESPONSE APPLY] applied=true`);
      return;
    }

    if (res.action === "CONFIRM_ORDER") {
      confirmOrder();
      console.log(`[VOICE RESPONSE APPLY] applied=true`);
      return;
    }

    if (res.action === "MODIFY_CART") {
      rejectOrderConfirmation();
      console.log(`[VOICE RESPONSE APPLY] applied=true`);
      return;
    }

    setConversationState(res.next_state);
    setPromptTitle(res.prompt_title);
    if (res.prompt_subtitle) setPromptSubtitle(res.prompt_subtitle);
    if (res.spoken_response) speakMachineText(res.spoken_response);
    console.log(`[VOICE RESPONSE APPLY] applied=true`);
  }, [cancelOrder, answerAnythingElse, confirmOrder, rejectOrderConfirmation, speakMachineText]);

  // Process text input with Backend NLU
  const processInputWithBackend = useCallback(async (transcriptText: string) => {
    if (!transcriptText || !transcriptText.trim()) return;
    if (speechSynthesizer.isSpeaking()) return;

    console.log(`[STT] transcript: "${transcriptText}"`);
    console.log("[VOICE] state changed: PROCESSING");
    setVoiceStatus("PROCESSING");
    speechRecognizer.setMutedForTTS(true);
    audioRecorder.stopRecording(true);
    setIsLoading(true);

    try {
      const currentState = stateRef.current.conversationState;
      const selectedProd = stateRef.current.selectedProduct;
      const currentCart = stateRef.current.cart;

      const payload: VoiceProcessPayload = {
        transcript: transcriptText,
        current_state: currentState,
        selected_product_id: selectedProd ? selectedProd.id : null,
        cart_items: currentCart.map(i => ({
          product_id: i.product.id,
          product_name: i.product.name,
          quantity: i.quantity,
          unit_price: i.product.price,
          unit: i.product.unit,
        })),
      };

      const res = await processVoiceInput(payload);
      applyBackendResponse(res);
      if (!res.spoken_response) {
        const curState = stateRef.current.conversationState;
        if (curState !== "WELCOME" && curState !== "BILL" && curState !== "END") {
          speechRecognizer.setMutedForTTS(false);
          setVoiceStatus("LISTENING");
          startListening();
        }
      }
    } catch (err) {
      console.error("Voice processing error:", err);
      setPromptSubtitle("വോയ്‌സ് മനസ്സിലാക്കാൻ കഴിഞ്ഞില്ല. ദയവായി സ്ക്രീനിൽ തൊടുക.");
      speechRecognizer.setMutedForTTS(false);
      const curState = stateRef.current.conversationState;
      if (curState !== "WELCOME" && curState !== "BILL" && curState !== "END") {
        setVoiceStatus("LISTENING");
        startListening();
      }
    } finally {
      setIsLoading(false);
    }
  }, [applyBackendResponse, startListening]);

  // Audio blob received from live turn
  const handleAudioRecorded = useCallback(async (audioBlob: Blob) => {
    if (!audioBlob || audioBlob.size < 500) return;
    if (speechSynthesizer.isSpeaking()) {
      console.log("[MIC] Audio captured during assistant speech. Discarding to prevent echo.");
      return;
    }

    const peak = audioRecorder.getMaxPeakRecorded();
    const avgVol = audioRecorder.getAvgVolumeRecorded();

    console.log(`[MIC] audio blob size: ${audioBlob.size} bytes (peak=${peak}%, avgVol=${avgVol}%)`);

    // If audio blob is completely empty (< 1000 bytes and 0 peak), quietly resume listening
    if (audioBlob.size < 1000 && peak === 0 && avgVol === 0) {
      console.log("[MIC] Quiet pause detected. Resuming listening loop.");
      const curState = stateRef.current.conversationState;
      if (curState !== "WELCOME" && curState !== "BILL" && curState !== "END") {
        startListening();
      }
      return;
    }

    console.log("[VAD TRACE] STT request starting");
    console.log("[RECORDER] sending to backend");
    console.log("[VOICE DEBUG] Sending audio to /voice/process-audio");
    console.log("[STT] request started");
    console.log("[VOICE] state changed: PROCESSING");
    setVoiceStatus("PROCESSING");
    speechRecognizer.setMutedForTTS(true);
    setIsLoading(true);

    try {
      const currentState = stateRef.current.conversationState;
      const selectedProd = stateRef.current.selectedProduct;
      const currentCart = stateRef.current.cart;

      const cartPayload = currentCart.map(i => ({
        product_id: i.product.id,
        product_name: i.product.name,
        quantity: i.quantity,
        unit_price: i.product.price,
        unit: i.product.unit,
      }));

      const res = await processVoiceAudio(
        audioBlob,
        currentState,
        selectedProd ? selectedProd.id : null,
        cartPayload,
        "ml-IN"
      );

      console.log("[VAD TRACE] STT response received", res);
      console.log("[VOICE DEBUG] STT/backend response:", res);
      console.log("[STT] request completed");
      console.log("[STT] raw response:", res);

      const transcriptText = res.normalized_text || "";
      if (transcriptText) {
        console.log(`[STT] transcript: "${transcriptText}"`);
        setLiveTranscript(transcriptText);
      }

      applyBackendResponse(res);

      // If backend did not provide a spoken response (e.g., quiet/unclear ambient turn), immediately resume listening!
      if (!res.spoken_response) {
        const curState = stateRef.current.conversationState;
        if (curState !== "WELCOME" && curState !== "BILL" && curState !== "END") {
          speechRecognizer.setMutedForTTS(false);
          setVoiceStatus("LISTENING");
          startListening();
        }
      }
    } catch (err: any) {
      console.warn("[STT] Audio processing notice:", err);
      setPromptSubtitle("വോയ്‌സ് മനസ്സിലാക്കാൻ കഴിഞ്ഞില്ല. ദയവായി സ്ക്രീനിൽ തൊടുക അല്ലെങ്കിൽ വീണ്ടും പറയുക.");
      speechRecognizer.setMutedForTTS(false);
      const curState = stateRef.current.conversationState;
      if (curState !== "WELCOME" && curState !== "BILL" && curState !== "END") {
        setVoiceStatus("LISTENING");
        startListening();
      }
    } finally {
      setIsLoading(false);
    }
  }, [applyBackendResponse, startListening]);

  // Passive interim transcript handler (for preview only; authoritative STT is backend Sarvam Saaras v4)
  const handleVoiceTranscript = useCallback((transcript: string, _isFinal: boolean) => {
    if (!transcript || !transcript.trim()) return;
    if (speechSynthesizer.isSpeaking()) return;

    setLiveTranscript(transcript);
  }, []);

  const handleMicStatus = useCallback((isListening: boolean) => {
    if (isListening) {
      setVoiceStatus(prev => (prev !== "PROCESSING" && prev !== "SPEAKING" ? "LISTENING" : prev));
      setMicError(null);
    }
  }, []);

  const handleMicError = useCallback((err: string) => {
    console.warn(`[VOICE_ERROR] Speech error callback: "${err}"`);
    setVoiceStatus("ERROR");
    setMicError(err);
  }, []);

  // Connect references
  useEffect(() => {
    handleVoiceTranscriptRef.current = handleVoiceTranscript;
    handleMicStatusRef.current = handleMicStatus;
    handleMicErrorRef.current = handleMicError;
    handleAudioRecordedRef.current = handleAudioRecorded;
  }, [handleVoiceTranscript, handleMicStatus, handleMicError, handleAudioRecorded]);

  // Continuous microphone listening across all active kiosk states (only active after START, not on WELCOME, BILL, or END)
  useEffect(() => {
    console.log(`[VOICE FLOW] State useEffect: conversationState=${conversationState}, isSpeaking=${speechSynthesizer.isSpeaking()}, isMuted=${speechRecognizer.isMuted()}`);
    if (conversationState !== "WELCOME" && conversationState !== "END" && conversationState !== "BILL") {
      if (!speechSynthesizer.isSpeaking() && !audioRecorder.isListeningNow() && !speechRecognizer.isMuted()) {
        console.log("[VOICE FLOW] State useEffect -> calling startListening()");
        startListening();
      } else {
        console.log("[VOICE FLOW] State useEffect -> skipped startListening (TTS active, mic muted, or already listening)");
      }
    } else {
      console.log("[VOICE FLOW] State useEffect -> inactive state, calling stopListening()");
      stopListening();
    }
  }, [conversationState, startListening, stopListening]);

  // START Interaction Trigger
  const startKiosk = useCallback(async () => {
    console.log("[VOICE FLOW] startKiosk() clicked by user");
    console.log("[VOICE DEBUG] START clicked");
    console.log("[VOICE] User clicked START -> Requesting Mic & Transitioning to MENU");
    
    // Mute microphone immediately so startup greeting is never cut off or interrupted by acoustic echo
    speechRecognizer.setMutedForTTS(true);
    speechRecognizer.resetTurn();

    // Immediately resume AudioContext on user click gesture
    await resumeGlobalAudioContext();

    setConversationState("MENU");
    setPromptTitle("ഞങ്ങളുടെ മെനു");
    setPromptSubtitle("നമസ്കാരം! വൈന്നേരത്തിലേക്ക് സ്വാഗതം. എന്താണ് കഴിക്കാൻ വേണ്ടത്?");
    setMicError(null);
    setLiveTranscript("");

    // Initiate single microphone acquisition in user gesture context
    vadMonitor.acquireMicrophone().catch(e => {
      console.warn("[MIC] Acquisition notice on START gesture:", e);
    });

    const greetingText = "നമസ്കാരം! വൈന്നേരത്തിലേക്ക് സ്വാഗതം. എന്താണ് കഴിക്കാൻ വേണ്ടത്?";
    speakMachineText(greetingText);
  }, [speakMachineText]);

  const toggleMic = useCallback(async () => {
    await resumeGlobalAudioContext();
    if (voiceStatus === "LISTENING") {
      if (audioRecorder.hasReceivedAudioChunks() && audioRecorder.getChunkCount() > 2) {
        console.log("[MIC] User tapped Mic Active -> Manually finalizing recording turn and sending to STT");
        audioRecorder.stopRecording(false);
      } else {
        stopListening();
      }
    } else {
      startListening();
    }
  }, [voiceStatus, startListening, stopListening]);

  const manualSpeak = useCallback((text: string) => {
    speakMachineText(text);
  }, [speakMachineText]);

  const handleManualTextInput = useCallback((text: string) => {
    setLiveTranscript(text);
    processInputWithBackend(text);
  }, [processInputWithBackend]);

  return (
    <OrderContext.Provider
      value={{
        conversationState,
        voiceStatus,
        categories,
        products,
        selectedCategory,
        setSelectedCategory,
        cart,
        subtotal,
        tax,
        total,
        selectedProduct,
        selectedQuantity,
        setSelectedQuantity,
        recommendedProducts,
        getRelatedProducts,
        currentBill,
        liveTranscript,
        machineSpeech,
        promptTitle,
        promptSubtitle,
        micError,
        isLoading,
        lastAddedItem,
        startKiosk,
        selectProduct,
        addProductToCart,
        setQuantityAndAdd,
        answerAnythingElse,
        confirmOrder,
        rejectOrderConfirmation,
        cancelOrder,
        updateCartItemQty,
        removeCartItem,
        toggleMic,
        manualSpeak,
        handleManualTextInput,
      }}
    >
      {children}
    </OrderContext.Provider>
  );
};

export const useOrder = () => {
  const context = useContext(OrderContext);
  if (!context) throw new Error("useOrder must be used within an OrderProvider");
  return context;
};

