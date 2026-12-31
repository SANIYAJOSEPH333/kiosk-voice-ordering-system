import React from "react";
import { PlusCircle, ShoppingBag, Mic } from "lucide-react";
import { useOrder } from "../state/OrderContext";

export const AnythingElseModal: React.FC = () => {
  const {
    conversationState,
    answerAnythingElse,
    cart,
    products,
    recommendedProducts,
    getRelatedProducts,
    addProductToCart,
    manualSpeak,
    lastAddedItem,
  } = useOrder();

  if (conversationState !== "ASKING_ANYTHING_ELSE") {
    return null;
  }

  const currentItem = lastAddedItem || (cart.length > 0 ? cart[cart.length - 1] : null);

  const pairedRecommendations = (
    recommendedProducts.length > 0
      ? recommendedProducts
      : getRelatedProducts(currentItem?.product)
  ).filter(p => !cart.some(c => c.product.id === p.id)).slice(0, 4);

  const displayItems = pairedRecommendations.length > 0 
    ? pairedRecommendations 
    : products.filter(p => !cart.some(c => c.product.id === p.id)).slice(0, 4);

  const handleQuickAdd = (product: typeof products[0]) => {
    addProductToCart(product, 1);
    manualSpeak(`1 ${product.name} ചേർത്തു! വേറെ എന്തെങ്കിലും വേണോ?`);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-xs animate-fade-in select-none">
      <div className="w-full max-w-lg bg-white border border-gray-200 rounded-2xl shadow-xl overflow-hidden flex flex-col animate-slide-up text-center p-6 sm:p-8">
        
        {/* Success Confirmation Badge */}
        {currentItem && (
          <div className="inline-flex items-center gap-1.5 self-center px-3 py-1 rounded-full bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-semibold mb-3">
            <span>✓ {currentItem.quantity}× {currentItem.product.name} ചേർത്തു</span>
          </div>
        )}

        {/* Machine Question Header */}
        <h2 className="text-2xl sm:text-3xl font-extrabold text-gray-900 tracking-tight">
          വേറെ എന്തെങ്കിലും വേണോ?
        </h2>

        <p className="mt-1 text-xs sm:text-sm text-gray-500 font-medium">
          "കൂടുതൽ വിഭവങ്ങൾ ചേർക്കാൻ 'അതെ' എന്നോ, കാർട്ട് കാണാൻ 'ഇല്ല' എന്നോ പറയൂ."
        </p>

        {/* Subtle Voice Hint */}
        <div className="mt-3 inline-flex items-center justify-center gap-1.5 self-center px-3 py-1 rounded-lg bg-gray-50 border border-gray-200 text-xs text-gray-600 font-medium">
          <Mic className="w-3.5 h-3.5 text-emerald-600" />
          <span><strong>"അതെ"</strong> (Yes) അല്ലെങ്കിൽ <strong>"ഇല്ല"</strong> (No) എന്ന് പറയൂ</span>
        </div>

        {/* Primary Action Buttons */}
        <div className="mt-6 grid grid-cols-1 sm:grid-cols-2 gap-3 w-full">
          
          {/* YES: Return to Menu */}
          <button
            onClick={() => answerAnythingElse(true)}
            type="button"
            className="flex flex-col items-center justify-center gap-1.5 p-4 rounded-xl bg-white hover:bg-gray-50 border border-gray-300 text-gray-900 transition-all duration-150 active:scale-98 text-center cursor-pointer shadow-xs"
          >
            <PlusCircle className="w-6 h-6 text-gray-800" />
            <span className="font-bold text-sm sm:text-base text-gray-900">അതെ, കൂടുതൽ വേണം</span>
            <span className="text-[11px] text-gray-500">മെനുവിലേക്ക് മടങ്ങുക (Add More)</span>
          </button>

          {/* NO: Move to Cart */}
          <button
            onClick={() => answerAnythingElse(false)}
            type="button"
            className="flex flex-col items-center justify-center gap-1.5 p-4 rounded-xl bg-gray-900 hover:bg-black text-white transition-all duration-150 active:scale-98 text-center cursor-pointer shadow-sm"
          >
            <ShoppingBag className="w-6 h-6 text-white" />
            <span className="font-bold text-sm sm:text-base text-white">ഇല്ല, കാർട്ട് കാണിക്കൂ</span>
            <span className="text-[11px] text-gray-300">ഓർഡർ പൂർത്തിയാക്കുക (Checkout)</span>
          </button>

        </div>

        {/* Paired Recommendations */}
        {displayItems.length > 0 && (
          <div className="mt-5 pt-4 border-t border-gray-100">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-gray-400 mb-2">
              നിർദ്ദേശിക്കുന്ന വിഭവങ്ങൾ (Recommended):
            </div>
            <div className="flex flex-wrap items-center justify-center gap-1.5">
              {displayItems.map(item => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => handleQuickAdd(item)}
                  className="px-3 py-1.5 rounded-lg bg-white hover:bg-gray-50 border border-gray-200 hover:border-gray-300 text-xs text-gray-800 font-medium transition-colors active:scale-95 flex items-center gap-1 cursor-pointer shadow-2xs"
                >
                  <span>+ 1 {item.name}</span>
                  <span className="text-[11px] text-gray-500">(₹{Math.round(item.price)})</span>
                </button>
              ))}
            </div>
          </div>
        )}

      </div>
    </div>
  );
};
