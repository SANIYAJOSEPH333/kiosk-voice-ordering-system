import React, { useState } from "react";
import { Minus, Plus, Check, ArrowLeft, Mic } from "lucide-react";
import { useOrder } from "../state/OrderContext";

export const QuantityModal: React.FC = () => {
  const {
    selectedProduct,
    setQuantityAndAdd,
    answerAnythingElse,
    conversationState,
    selectedQuantity,
    setSelectedQuantity,
  } = useOrder();

  const [quantity, setQuantity] = useState<number>(selectedQuantity || 1);

  React.useEffect(() => {
    if (selectedQuantity && selectedQuantity > 0) {
      setQuantity(selectedQuantity);
    } else {
      setQuantity(1);
    }
  }, [selectedQuantity, selectedProduct]);

  if (conversationState !== "ASKING_QUANTITY" || !selectedProduct) {
    return null;
  }

  const handleIncrement = () => {
    const next = Math.min(quantity + 1, 50);
    setQuantity(next);
    setSelectedQuantity(next);
  };

  const handleDecrement = () => {
    const next = Math.max(quantity - 1, 1);
    setQuantity(next);
    setSelectedQuantity(next);
  };

  const handleConfirm = () => {
    setQuantityAndAdd(quantity);
  };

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

  const getUnitLabel = (unit: string) => {
    switch (unit.toLowerCase()) {
      case "cup":
        return "കപ്പ്";
      case "plate":
        return "പ്ലേറ്റ്";
      default:
        return "എണ്ണം";
    }
  };

  const getQuestionText = () => {
    const unit = selectedProduct.unit.toLowerCase();
    if (unit === "cup") return `എത്ര കപ്പ് ${selectedProduct.name} വേണം?`;
    if (unit === "plate") return `എത്ര പ്ലേറ്റ് ${selectedProduct.name} വേണം?`;
    return `എത്ര ${selectedProduct.name} വേണം?`;
  };

  const itemTotal = quantity * selectedProduct.price;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-xs animate-fade-in select-none">
      <div className="w-full max-w-md bg-white border border-gray-200 rounded-2xl shadow-xl overflow-hidden flex flex-col animate-slide-up">
        
        {/* Header / Back Navigation */}
        <div className="p-4 flex items-center justify-between border-b border-gray-100 bg-gray-50">
          <button
            onClick={() => answerAnythingElse(true)}
            type="button"
            className="flex items-center gap-1.5 text-xs font-semibold text-gray-600 hover:text-gray-900 transition-colors cursor-pointer"
          >
            <ArrowLeft className="w-4 h-4" />
            <span>മെനുവിലേക്ക് (Back to Menu)</span>
          </button>
          <div className="text-xs uppercase tracking-wider font-bold text-gray-500">
            അളവ് തിരഞ്ഞെടുക്കുക
          </div>
        </div>

        {/* Product Visual & Details */}
        <div className="p-6 text-center flex flex-col items-center">
          <div className="w-32 h-32 rounded-xl overflow-hidden border border-gray-200 shadow-xs mb-3 bg-gray-100">
            <img
              src={selectedProduct.image}
              alt={selectedProduct.name}
              className="w-full h-full object-cover object-center"
            />
          </div>

          <h2 className="text-xl sm:text-2xl font-bold text-gray-900">
            {selectedProduct.name}
          </h2>
          <p className="text-sm font-semibold text-gray-700 mt-0.5">
            ₹{Math.round(selectedProduct.price)} {getUnitDisplay(selectedProduct.unit)}
          </p>

          {/* Voice Prompt Box */}
          <div className="mt-3.5 p-2.5 rounded-xl bg-gray-50 border border-gray-200 w-full text-center">
            <p className="text-xs sm:text-sm font-medium text-gray-800">
              "{getQuestionText()}"
            </p>
            <div className="mt-1 flex items-center justify-center gap-1.5 text-[11px] text-gray-500 font-medium">
              <Mic className="w-3.5 h-3.5 text-emerald-600" />
              <span>ഒരു സംഖ്യ പറയുക (ഉദാ: 'രണ്ട്') അല്ലെങ്കിൽ താഴെ തൊടുക</span>
            </div>
          </div>

          {/* Touch Quantity Stepper */}
          <div className="mt-5 flex items-center justify-center gap-6 w-full">
            <button
              onClick={handleDecrement}
              disabled={quantity <= 1}
              type="button"
              aria-label="Decrease quantity"
              className="w-14 h-14 rounded-xl bg-gray-100 border border-gray-300 hover:bg-gray-200 active:scale-95 text-gray-900 flex items-center justify-center font-bold text-2xl transition-colors disabled:opacity-30 disabled:pointer-events-none cursor-pointer"
            >
              <Minus className="w-6 h-6" />
            </button>

            <div className="min-w-20 flex flex-col items-center">
              <span className="text-4xl font-extrabold text-gray-900 font-display">
                {quantity}
              </span>
              <span className="text-[11px] text-gray-500 uppercase tracking-wider font-semibold">
                {getUnitLabel(selectedProduct.unit)}
              </span>
            </div>

            <button
              onClick={handleIncrement}
              type="button"
              aria-label="Increase quantity"
              className="w-14 h-14 rounded-xl bg-gray-900 hover:bg-black active:scale-95 text-white flex items-center justify-center font-bold text-2xl transition-colors cursor-pointer shadow-sm"
            >
              <Plus className="w-6 h-6 stroke-[2.5]" />
            </button>
          </div>

          {/* Item Subtotal Calculation */}
          <div className="mt-4 text-xs sm:text-sm text-gray-600 font-medium">
            തുക (Subtotal):{" "}
            <span className="text-gray-900 font-extrabold text-base">
              ₹{itemTotal}
            </span>
          </div>

          {/* Confirm Button */}
          <button
            onClick={handleConfirm}
            type="button"
            className="mt-5 w-full py-3.5 rounded-xl bg-gray-900 hover:bg-black text-white font-bold text-sm tracking-wider uppercase transition-all duration-150 active:scale-98 shadow-sm flex items-center justify-center gap-2 cursor-pointer"
          >
            <Check className="w-4 h-4 stroke-[2.5]" />
            <span>ശരി, ചേർക്കൂ (Add to Order)</span>
          </button>
        </div>

      </div>
    </div>
  );
};
