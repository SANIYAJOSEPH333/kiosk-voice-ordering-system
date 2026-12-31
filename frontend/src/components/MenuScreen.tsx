import React, { useState, useMemo } from "react";
import { ShoppingBag, Search } from "lucide-react";
import { useOrder } from "../state/OrderContext";
import { FoodCard } from "./FoodCard";
import { CancelOrderButton } from "./CancelOrderButton";
import { QuantityModal } from "./QuantityModal";
import { AnythingElseModal } from "./AnythingElseModal";
import { VoiceStatusBar } from "./VoiceStatusBar";

export const MenuScreen: React.FC = () => {
  const {
    products,
    categories,
    selectedCategory,
    setSelectedCategory,
    cart,
    total,
    answerAnythingElse,
    conversationState,
  } = useOrder();

  const [searchQuery, setSearchQuery] = useState("");

  const filteredProducts = useMemo(() => {
    return products.filter((p) => {
      const matchesCategory =
        selectedCategory === null || p.category_id === selectedCategory;
      const matchesSearch =
        searchQuery === "" ||
        p.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        (p.description && p.description.toLowerCase().includes(searchQuery.toLowerCase()));
      return matchesCategory && matchesSearch;
    });
  }, [products, selectedCategory, searchQuery]);

  // Show menu when in MENU, ASKING_QUANTITY, or ASKING_ANYTHING_ELSE
  if (
    conversationState !== "MENU" &&
    conversationState !== "ASKING_QUANTITY" &&
    conversationState !== "ASKING_ANYTHING_ELSE"
  ) {
    return null;
  }

  const totalCartCount = cart.reduce((sum, item) => sum + item.quantity, 0);

  return (
    <div className="min-h-screen bg-white text-gray-900 flex flex-col justify-between select-none">
      
      {/* Top Header */}
      <header className="sticky top-0 z-40 bg-white/95 backdrop-blur-sm border-b border-gray-200 px-4 sm:px-8 py-3.5 flex items-center justify-between shadow-xs">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-gray-900 flex items-center justify-center text-white font-bold text-base">
            വൈ
          </div>
          <div>
            <h1 className="font-display font-extrabold text-base sm:text-lg text-gray-900 tracking-tight leading-tight">
              വൈന്നേരം
            </h1>
            <p className="text-[11px] text-gray-500 font-medium">
              Authentic Kerala Delicacies & Tea Stall
            </p>
          </div>
        </div>

        {/* Header Cart Badge */}
        {totalCartCount > 0 ? (
          <button
            onClick={() => answerAnythingElse(false)}
            type="button"
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-gray-900 hover:bg-black text-white font-semibold text-xs uppercase tracking-wider transition-all duration-150 active:scale-95 shadow-sm cursor-pointer"
          >
            <ShoppingBag className="w-4 h-4 text-white" />
            <span>കാർട്ട് ({totalCartCount})</span>
            <span className="bg-white/20 px-2 py-0.5 rounded text-white font-bold">
              ₹{total.toFixed(0)}
            </span>
          </button>
        ) : (
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg border border-gray-200 text-gray-400 text-xs font-medium">
            <ShoppingBag className="w-4 h-4" />
            <span>കാർട്ട് ശൂന്യമാണ്</span>
          </div>
        )}
      </header>

      {/* Voice Status Bar */}
      <VoiceStatusBar />

      {/* Category Navigation & Search Bar */}
      <div className="max-w-6xl w-full mx-auto px-4 sm:px-6 pt-3 pb-2 flex flex-col sm:flex-row items-center justify-between gap-3">
        
        {/* Clean Category Tabs */}
        <div className="flex items-center gap-2 overflow-x-auto w-full sm:w-auto pb-1 scrollbar-none">
          <button
            onClick={() => setSelectedCategory(null)}
            type="button"
            className={`px-4 py-2 rounded-lg text-xs sm:text-sm font-semibold tracking-wide transition-colors shrink-0 cursor-pointer ${
              selectedCategory === null
                ? "bg-gray-900 text-white border border-gray-900"
                : "bg-white border border-gray-200 text-gray-700 hover:border-gray-300 hover:text-gray-900"
            }`}
          >
            എല്ലാം (All)
          </button>

          {categories.map((cat) => (
            <button
              key={cat.id}
              onClick={() => setSelectedCategory(cat.id)}
              type="button"
              className={`px-4 py-2 rounded-lg text-xs sm:text-sm font-semibold tracking-wide transition-colors shrink-0 cursor-pointer ${
                selectedCategory === cat.id
                  ? "bg-gray-900 text-white border border-gray-900"
                  : "bg-white border border-gray-200 text-gray-700 hover:border-gray-300 hover:text-gray-900"
              }`}
            >
              {cat.name}
            </button>
          ))}
        </div>

        {/* Search Input */}
        <div className="relative w-full sm:w-64">
          <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="വിഭവങ്ങൾ തിരയുക (Search)..."
            className="w-full bg-white border border-gray-200 rounded-lg pl-9 pr-3 py-2 text-xs sm:text-sm text-gray-900 placeholder-gray-400 focus:outline-none focus:border-gray-400 transition-colors"
          />
        </div>

      </div>

      {/* Main Food Items Grid */}
      <main className="flex-1 max-w-6xl w-full mx-auto p-4 sm:p-6">
        {filteredProducts.length === 0 ? (
          <div className="py-16 text-center text-gray-500">
            <p className="text-base font-semibold text-gray-800">വിഭവങ്ങൾ ലഭ്യമല്ല.</p>
            <p className="text-xs mt-1 text-gray-500">മറ്റൊരു വാക്ക് നൽകി തിരയുക.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4 sm:gap-6">
            {filteredProducts.map((prod) => (
              <FoodCard key={prod.id} product={prod} />
            ))}
          </div>
        )}
      </main>

      {/* Floating View Cart Button on Mobile */}
      {totalCartCount > 0 && (
        <div className="sm:hidden sticky bottom-14 z-30 px-4 py-2 bg-white/90 backdrop-blur-sm border-t border-gray-200">
          <button
            onClick={() => answerAnythingElse(false)}
            type="button"
            className="w-full py-3.5 px-5 rounded-xl bg-gray-900 text-white font-bold text-sm tracking-wider uppercase flex items-center justify-between shadow-md active:scale-98 cursor-pointer"
          >
            <div className="flex items-center gap-2">
              <ShoppingBag className="w-4 h-4" />
              <span>കാർട്ട് കാണിക്കൂ ({totalCartCount})</span>
            </div>
            <span>₹{total.toFixed(0)}</span>
          </button>
        </div>
      )}

      {/* Modals for Quantity & Anything Else Prompts */}
      <QuantityModal />
      <AnythingElseModal />

      {/* Cancel Order Button at the bottom */}
      <CancelOrderButton />

    </div>
  );
};
