export interface Category {
  id: number;
  name: string;
  description?: string;
  image?: string;
  product_count?: number;
}

export interface Product {
  id: number;
  category_id: number;
  name: string;
  description?: string;
  price: number;
  image?: string;
  unit: string; // 'piece' | 'cup' | 'plate'
  available: boolean;
}

export interface CartItem {
  product: Product;
  quantity: number;
  item_total: number;
}

export interface OrderItem {
  id: number;
  product_id: number;
  product_name: string;
  product_unit: string;
  product_image?: string;
  quantity: number;
  unit_price: number;
  item_total: number;
}

export interface Order {
  id: number;
  order_number: string;
  status: string;
  subtotal: number;
  tax: number;
  total: number;
  created_at: string;
  items: OrderItem[];
}

export interface Bill {
  id: number;
  order_id: number;
  bill_number: string;
  order_number: string;
  subtotal: number;
  tax: number;
  total: number;
  qr_code: string;
  created_at: string;
  items: OrderItem[];
  restaurant_name: string;
  restaurant_tagline: string;
}

export type ConversationState =
  | "WELCOME"
  | "STARTING"
  | "GREETING"
  | "MENU"
  | "ASKING_QUANTITY"
  | "ADDING_ITEM"
  | "ASKING_ANYTHING_ELSE"
  | "CART"
  | "ASKING_ORDER_CONFIRMATION"
  | "BILL"
  | "CANCELLED"
  | "END";

export type VoiceStatus = "IDLE" | "LISTENING" | "PROCESSING" | "SPEAKING" | "ERROR";

export interface VoiceProcessPayload {
  transcript: string;
  current_state: ConversationState;
  selected_product_id?: number | null;
  cart_items?: {
    product_id: number;
    product_name: string;
    quantity: number;
    unit_price: number;
    unit: string;
  }[];
}

export interface VoiceProcessResult {
  intent: string;
  next_state: ConversationState;
  matched_product?: Product | null;
  quantity?: number | null;
  confidence?: number | null;
  match_type?: string | null;
  detected_language?: string | null;
  normalized_text?: string | null;
  spoken_response: string;
  prompt_title: string;
  prompt_subtitle?: string | null;
  action?: string | null;
  matched_items?: {
    product: Product;
    quantity: number;
    confidence?: number;
    match_type?: string;
  }[];
  related_products?: Product[];
}

