import React from "react";
import { XCircle } from "lucide-react";
import { useOrder } from "../state/OrderContext";

interface CancelOrderButtonProps {
  className?: string;
  variant?: "fixed-bottom" | "inline";
}

export const CancelOrderButton: React.FC<CancelOrderButtonProps> = ({
  className = "",
  variant = "fixed-bottom",
}) => {
  const { cancelOrder } = useOrder();

  if (variant === "fixed-bottom") {
    return (
      <div className="w-full py-3 px-4 flex justify-center items-center border-t border-gray-200 bg-white/95 backdrop-blur-sm">
        <button
          onClick={cancelOrder}
          type="button"
          aria-label="Cancel Order and return to welcome screen"
          className={`flex items-center gap-2 px-5 py-2.5 rounded-xl font-medium text-xs tracking-wider text-gray-500 hover:text-red-600 bg-white hover:bg-red-50 border border-gray-200 hover:border-red-200 transition-colors active:scale-95 cursor-pointer ${className}`}
        >
          <XCircle className="w-4 h-4 text-gray-400 group-hover:text-red-500" />
          <span>ഓർഡർ റദ്ദാക്കുക (CANCEL ORDER)</span>
        </button>
      </div>
    );
  }

  return (
    <button
      onClick={cancelOrder}
      type="button"
      aria-label="Cancel Order"
      className={`flex items-center gap-1.5 px-3 py-2 rounded-lg font-medium text-xs tracking-wider text-gray-500 hover:text-red-600 bg-white hover:bg-red-50 border border-gray-200 hover:border-red-200 transition-colors active:scale-95 cursor-pointer ${className}`}
    >
      <XCircle className="w-3.5 h-3.5 text-gray-400" />
      <span>ഓർഡർ റദ്ദാക്കുക</span>
    </button>
  );
};
