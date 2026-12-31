import React from "react";
import type { Product } from "../types";
import { Plus, Minus, Check } from "lucide-react";
import { useOrder } from "../state/OrderContext";

interface FoodCardProps {
  product: Product;
}

export const FoodCard: React.FC<FoodCardProps> = ({ product }) => {
  const { selectProduct, cart, updateCartItemQty } = useOrder();

  const inCartItem = cart.find((item) => item.product.id === product.id);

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
    <div className="group bg-white border border-gray-200 hover:border-gray-300 rounded-xl overflow-hidden shadow-sm hover:shadow-md transition-all duration-200 flex flex-col justify-between">
      
      {/* Product Image Area */}
      <div className="relative w-full h-44 sm:h-48 overflow-hidden bg-gray-100">
        <img
          src={product.image}
          alt={product.name}
          loading="lazy"
          className="w-full h-full object-cover object-center group-hover:scale-103 transition-transform duration-300 ease-out"
          onError={(e) => {
            (e.target as HTMLElement).style.display = "none";
          }}
        />

        {/* In-cart badge indicator */}
        {inCartItem && (
          <div className="absolute top-2.5 right-2.5 bg-gray-900 text-white font-semibold text-xs px-2.5 py-1 rounded-full shadow-sm flex items-center gap-1">
            <Check className="w-3.5 h-3.5 stroke-[2.5]" />
            <span>{inCartItem.quantity} in cart</span>
          </div>
        )}
      </div>

      {/* Card Details & Actions */}
      <div className="p-4 flex-1 flex flex-col justify-between gap-3">
        <div>
          <div className="flex items-start justify-between gap-2">
            <h3 className="font-display font-bold text-base sm:text-lg text-gray-900 leading-snug">
              {product.name}
            </h3>
          </div>
          <p className="text-xs text-gray-500 line-clamp-2 mt-1">
            {product.description || "Authentic traditional Kerala specialty."}
          </p>
        </div>

        {/* Price & Add / Stepper Section */}
        <div className="pt-3 border-t border-gray-100 flex items-center justify-between gap-2">
          <div>
            <div className="text-lg sm:text-xl font-extrabold text-gray-900">
              ₹{Math.round(product.price)}
            </div>
            <div className="text-[11px] text-gray-500 font-medium">
              {getUnitDisplay(product.unit)}
            </div>
          </div>

          {inCartItem ? (
            <div className="flex items-center gap-1.5 bg-gray-50 p-1 rounded-lg border border-gray-200">
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  updateCartItemQty(product.id, inCartItem.quantity - 1);
                }}
                type="button"
                aria-label={`Decrease ${product.name} quantity`}
                className="w-8 h-8 rounded-md bg-white hover:bg-gray-100 border border-gray-200 flex items-center justify-center text-gray-800 transition-colors active:scale-95 cursor-pointer"
              >
                <Minus className="w-4 h-4" />
              </button>
              <span className="font-bold text-sm text-gray-900 px-2 min-w-[24px] text-center font-display">
                {inCartItem.quantity}
              </span>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  updateCartItemQty(product.id, inCartItem.quantity + 1);
                }}
                type="button"
                aria-label={`Increase ${product.name} quantity`}
                className="w-8 h-8 rounded-md bg-gray-900 hover:bg-black text-white flex items-center justify-center transition-colors active:scale-95 cursor-pointer"
              >
                <Plus className="w-4 h-4 stroke-[2.5]" />
              </button>
            </div>
          ) : (
            <button
              onClick={() => selectProduct(product)}
              type="button"
              className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-gray-900 hover:bg-black text-white font-semibold text-xs uppercase tracking-wider transition-all duration-150 active:scale-95 cursor-pointer shadow-sm"
            >
              <Plus className="w-4 h-4 stroke-[2.5]" />
              <span>ചേർക്കുക</span>
            </button>
          )}
        </div>
      </div>
    </div>
  );
};
