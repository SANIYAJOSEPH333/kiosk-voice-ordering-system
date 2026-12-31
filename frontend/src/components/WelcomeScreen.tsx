import React from "react";
import { Mic } from "lucide-react";
import { useOrder } from "../state/OrderContext";

export const WelcomeScreen: React.FC = () => {
  const { startKiosk, conversationState } = useOrder();

  if (conversationState !== "WELCOME") {
    return null;
  }

  return (
    <div className="min-h-screen w-full bg-white flex flex-col items-center justify-between p-6 sm:p-10 select-none">
      
      {/* Top Restaurant Branding */}
      <header className="w-full flex flex-col items-center text-center pt-2 sm:pt-4">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gray-900 text-white flex items-center justify-center font-bold text-lg">
            വൈ
          </div>
          <div className="text-left">
            <h1 className="font-display font-extrabold text-2xl sm:text-3xl text-gray-900 tracking-tight leading-none">
              വൈന്നേരം
            </h1>
            <p className="text-xs sm:text-sm text-gray-500 font-medium mt-0.5">
              Authentic Kerala Delicacies & Tea Stall
            </p>
          </div>
        </div>
      </header>

      {/* Center Visual & Welcome Heading */}
      <main className="flex flex-col items-center justify-center max-w-lg w-full my-auto py-6">
        
        {/* Clean Food Image Container */}
        <div className="w-full max-w-[380px] sm:max-w-[420px] rounded-2xl overflow-hidden border border-gray-200 shadow-sm bg-gray-50">
          <img
            src="/images/welcome_brand.jpg"
            alt="Kerala Delicacies"
            className="w-full h-auto max-h-[48vh] object-cover object-center block"
          />
        </div>

        {/* Clear Welcome Heading */}
        <div className="text-center mt-6">
          <h2 className="text-3xl sm:text-4xl font-extrabold text-gray-900 tracking-tight">
            സ്വാഗതം
          </h2>
          <p className="text-sm text-gray-500 mt-1 font-medium">
            Welcome • Touch START to begin ordering
          </p>
        </div>

        {/* Prominent Touchscreen START Button */}
        <button
          onClick={startKiosk}
          type="button"
          aria-label="Touch Start to begin ordering"
          className="mt-6 w-full max-w-sm py-4 sm:py-5 px-8 rounded-xl bg-gray-900 hover:bg-black text-white font-display font-extrabold text-xl sm:text-2xl tracking-wider uppercase transition-all duration-150 active:scale-98 shadow-sm flex items-center justify-center gap-3 cursor-pointer"
        >
          <span>START</span>
          <span className="text-gray-400 font-normal">|</span>
          <span className="text-base sm:text-lg font-bold">തുടങ്ങുക</span>
        </button>

        {/* Subtle Voice Interaction Hint */}
        <div className="mt-4 flex items-center gap-2 text-xs text-gray-500 font-medium">
          <Mic className="w-4 h-4 text-gray-400" />
          <span>വോയ്‌സ് അല്ലെങ്കിൽ ടച്ച് ഉപയോഗിച്ച് ഓർഡർ ചെയ്യാം</span>
        </div>

      </main>

      {/* Bottom Footer Notice */}
      <footer className="w-full text-center pb-2">
        <p className="text-[11px] text-gray-400 font-medium">
          Self-Service Kiosk • Powered by Voice AI
        </p>
      </footer>

    </div>
  );
};
