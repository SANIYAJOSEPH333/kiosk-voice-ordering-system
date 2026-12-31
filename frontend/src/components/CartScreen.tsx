import React from "react";
import { Plus, Minus, Trash2, ArrowLeft, CheckCircle2, ShoppingCart, Mic, Loader2 } from "lucide-react";
import { useOrder } from "../state/OrderContext";
import { CancelOrderButton } from "./CancelOrderButton";

export const CartScreen: React.FC = () => {
  const {
    cart,
    subtotal,
    tax,
    total,
    updateCartItemQty,
    removeCartItem,
    confirmOrder,
    answerAnythingElse,
    rejectOrderConfirmation,
    conversationState,
    isLoading,
  } = useOrder();

  if (conversationState !== "CART" && conversationState !== "ASKING_ORDER_CONFIRMATION") {
    return null;
  }

  const getUnitDisplay = (unit: string) => {
    switch (unit.toLowerCase()) {
      case "cup":
        return "/ കപ്പ് (cup)";
      case "plate":
        return "/ പ്ലേറ്റ് (plate)";
      default:
        return "/ എണ്ണം (pc)";
    }
  };

  return (
    <div className="min-h-screen flex flex-col justify-between bg-white text-gray-900 select-none">
      
      {/* Top Header */}
      <header className="sticky top-0 z-30 bg-white/95 backdrop-blur-sm border-b border-gray-200 px-4 sm:px-8 py-3.5 flex items-center justify-between shadow-xs">
        <button
          onClick={() => answerAnythingElse(true)}
          type="button"
          className="flex items-center gap-2 text-xs sm:text-sm font-semibold text-gray-600 hover:text-gray-900 transition-colors cursor-pointer"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>കൂടുതൽ വിഭവങ്ങൾ ചേർക്കുക (Back to Menu)</span>
        </button>

        <div className="flex items-center gap-2 text-gray-900">
          <ShoppingCart className="w-4 h-4 text-gray-800" />
          <h1 className="font-display font-extrabold text-base sm:text-lg tracking-tight">
            നിങ്ങളുടെ ഓർഡർ (Your Order)
          </h1>
        </div>

        <div className="text-xs font-semibold text-gray-700 bg-gray-100 px-3 py-1 rounded-full border border-gray-200">
          {cart.reduce((s, i) => s + i.quantity, 0)} items
        </div>
      </header>

      {/* Main Content Area: Responsive Checkout Layout */}
      <main className="flex-1 max-w-5xl w-full mx-auto p-4 sm:p-6 flex flex-col gap-5">
        
        {/* Machine Voice Prompt Banner */}
        <div className="p-3.5 rounded-xl bg-gray-50 border border-gray-200 flex flex-col items-center text-center">
          <p className="text-sm sm:text-base font-medium text-gray-800">
            "ഇതാണ് നിങ്ങളുടെ കാർട്ട്. ആകെ തുക <strong className="text-gray-950 font-extrabold">₹{Math.round(total)}</strong> ആണ്. ഈ ഓർഡർ തുടരട്ടേ?"
          </p>
          <div className="mt-1 flex items-center gap-1.5 text-xs text-emerald-700 font-medium">
            <Mic className="w-3.5 h-3.5 animate-pulse" />
            <span>ഉറപ്പിക്കാൻ "ശരി" അല്ലെങ്കിൽ "അതെ" എന്ന് പറയൂ, അല്ലെങ്കിൽ താഴെ ക്ലിക്ക് ചെയ്യൂ</span>
          </div>
        </div>

        {/* 2-Column Grid on Tablet/Desktop: Order Items on Left, Totals & Action on Right */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          
          {/* LEFT: Itemized Order List (col 1 to 7) */}
          <div className="lg:col-span-7 flex flex-col gap-3">
            <div className="text-xs font-bold uppercase tracking-wider text-gray-500 px-1">
              വിഭവങ്ങൾ (Items in Cart)
            </div>

            <div className="bg-white border border-gray-200 rounded-xl overflow-hidden divide-y divide-gray-100 shadow-xs">
              {cart.map((item) => (
                <div
                  key={item.product.id}
                  className="p-4 flex items-center justify-between gap-3 flex-wrap sm:flex-nowrap"
                >
                  {/* Product Thumbnail & Details */}
                  <div className="flex items-center gap-3 flex-1 min-w-[180px]">
                    <div className="w-14 h-14 sm:w-16 sm:h-16 rounded-lg overflow-hidden bg-gray-100 shrink-0 border border-gray-200">
                      <img
                        src={item.product.image}
                        alt={item.product.name}
                        className="w-full h-full object-cover"
                      />
                    </div>
                    <div>
                      <h3 className="font-bold text-sm sm:text-base text-gray-900 leading-tight">
                        {item.product.name}
                      </h3>
                      <p className="text-xs text-gray-500 font-medium mt-0.5">
                        ₹{Math.round(item.product.price)} {getUnitDisplay(item.product.unit)}
                      </p>
                    </div>
                  </div>

                  {/* Quantity Stepper */}
                  <div className="flex items-center gap-1 bg-gray-50 p-1 rounded-lg border border-gray-200">
                    <button
                      onClick={() => updateCartItemQty(item.product.id, item.quantity - 1)}
                      type="button"
                      aria-label="Decrease quantity"
                      className="w-7 h-7 rounded bg-white hover:bg-gray-100 border border-gray-200 flex items-center justify-center text-gray-800 transition-colors active:scale-90 cursor-pointer"
                    >
                      <Minus className="w-3.5 h-3.5" />
                    </button>
                    <span className="font-bold font-display text-sm px-2 min-w-[20px] text-center text-gray-900">
                      {item.quantity}
                    </span>
                    <button
                      onClick={() => updateCartItemQty(item.product.id, item.quantity + 1)}
                      type="button"
                      aria-label="Increase quantity"
                      className="w-7 h-7 rounded bg-gray-900 hover:bg-black text-white flex items-center justify-center transition-colors active:scale-90 cursor-pointer"
                    >
                      <Plus className="w-3.5 h-3.5 stroke-[2.5]" />
                    </button>
                  </div>

                  {/* Item Total & Remove */}
                  <div className="flex items-center gap-3 text-right min-w-[90px] justify-end">
                    <div className="font-extrabold text-sm sm:text-base text-gray-900">
                      ₹{Math.round(item.item_total)}
                    </div>
                    <button
                      onClick={() => removeCartItem(item.product.id)}
                      type="button"
                      aria-label="Remove item from cart"
                      className="text-gray-400 hover:text-red-600 p-1 transition-colors cursor-pointer"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* RIGHT: Order Summary & Checkout Actions (col 8 to 12) */}
          <div className="lg:col-span-5 flex flex-col gap-4 sticky top-20">
            <div className="text-xs font-bold uppercase tracking-wider text-gray-500 px-1">
              തുകയുടെ വിവരങ്ങൾ (Summary)
            </div>

            {/* Bill Summary Card */}
            <div className="bg-white border border-gray-200 rounded-xl p-5 shadow-xs flex flex-col gap-3">
              <div className="flex justify-between items-center text-xs sm:text-sm text-gray-600">
                <span>ഉപആകെ (Subtotal)</span>
                <span className="font-semibold text-gray-900">₹{subtotal.toFixed(2)}</span>
              </div>

              <div className="flex justify-between items-center text-xs sm:text-sm text-gray-600">
                <span>ജിഎസ്ടി (GST 5%)</span>
                <span className="font-semibold text-gray-900">₹{tax.toFixed(2)}</span>
              </div>

              <div className="pt-3 border-t border-gray-200 flex justify-between items-baseline">
                <div>
                  <span className="text-base font-extrabold text-gray-900">
                    ആകെ തുക (Total)
                  </span>
                  <p className="text-[10px] text-gray-400">നികുതി ഉൾപ്പെടെ (Incl. taxes)</p>
                </div>
                <span className="text-2xl sm:text-3xl font-extrabold font-display text-gray-900">
                  ₹{total.toFixed(2)}
                </span>
              </div>
            </div>

            {/* Primary & Secondary Actions */}
            <div className="flex flex-col gap-2.5">
              <button
                onClick={confirmOrder}
                disabled={isLoading || cart.length === 0}
                type="button"
                className="w-full py-4 px-6 rounded-xl bg-gray-900 hover:bg-black text-white font-extrabold text-base tracking-wider uppercase transition-all duration-150 active:scale-98 shadow-sm flex items-center justify-center gap-2 disabled:opacity-40 cursor-pointer"
              >
                {isLoading ? (
                  <>
                    <Loader2 className="w-5 h-5 animate-spin" />
                    <span>ഓർഡർ ചെയ്യുന്നു...</span>
                  </>
                ) : (
                  <>
                    <CheckCircle2 className="w-5 h-5 stroke-[2.5]" />
                    <span>ഓർഡർ സ്ഥിരീകരിക്കുക (₹{total.toFixed(2)})</span>
                  </>
                )}
              </button>

              <button
                onClick={rejectOrderConfirmation}
                type="button"
                className="w-full py-3 px-4 rounded-xl bg-white hover:bg-gray-50 border border-gray-300 text-gray-700 font-semibold text-xs tracking-wider uppercase transition-colors active:scale-98 text-center cursor-pointer"
              >
                മാറ്റങ്ങൾ വരുത്തുക (Modify Items)
              </button>
            </div>

          </div>

        </div>

      </main>

      {/* Cancel Order Button */}
      <CancelOrderButton />
    </div>
  );
};
