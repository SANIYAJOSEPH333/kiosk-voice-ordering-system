import React, { useState } from "react";
import { Mic, MicOff, Volume2, Loader2, Send, AlertCircle } from "lucide-react";
import { useOrder } from "../state/OrderContext";

export const VoiceStatusBar: React.FC = () => {
  const {
    voiceStatus,
    machineSpeech,
    liveTranscript,
    conversationState,
    toggleMic,
    handleManualTextInput,
  } = useOrder();

  const [textInput, setTextInput] = useState("");

  const handleSendText = (e: React.FormEvent) => {
    e.preventDefault();
    if (textInput.trim()) {
      handleManualTextInput(textInput.trim());
      setTextInput("");
    }
  };

  // Do not show voice status on Welcome or End screen
  if (conversationState === "WELCOME" || conversationState === "END") {
    return null;
  }

  const getSuggestions = () => {
    switch (conversationState) {
      case "MENU":
        return [
          { text: "2 ചായ" },
          { text: "പഴംപൊരി" },
          { text: "1 കാപ്പി" },
          { text: "ചിക്കൻ കട്ട്ലറ്റ്" },
          { text: "2 പരിപ്പുവട" },
          { text: "ഉള്ളിവട" },
          { text: "മുളകുബജ്ജി" },
          { text: "കാർട്ട് കാണിക്കൂ" },
        ];
      case "ASKING_QUANTITY":
        return [
          { text: "1" },
          { text: "2" },
          { text: "3" },
          { text: "4" },
          { text: "രണ്ടെണ്ണം" },
          { text: "മെനുവിലേക്ക്" },
        ];
      case "ASKING_ANYTHING_ELSE":
        return [
          { text: "അതെ, കൂടുതൽ വേണം" },
          { text: "ഇല്ല, കാർട്ട് കാണിക്കൂ" },
          { text: "2 ചായ" },
          { text: "അത്ര മതി" },
        ];
      case "CART":
      case "ASKING_ORDER_CONFIRMATION":
        return [
          { text: "ഓർഡർ ചെയ്യുക" },
          { text: "അതെ, തുടരുക" },
          { text: "1 ചായ കൂടി" },
          { text: "മാറ്റങ്ങൾ വരുത്തുക" },
        ];
      default:
        return [
          { text: "നമസ്കാരം" },
          { text: "റദ്ദാക്കുക" },
        ];
    }
  };

  return (
    <div className="w-full max-w-6xl mx-auto px-4 sm:px-6 py-2 select-none">
      <div className="bg-white border border-gray-200 rounded-xl p-3 sm:p-4 shadow-sm flex flex-col gap-2.5">
        
        {/* Top Row: Clean Status & Mic Control */}
        <div className="flex items-center justify-between gap-3">
          
          {/* Status Indicator */}
          <div className="flex items-center gap-2">
            {voiceStatus === "LISTENING" && (
              <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-semibold">
                <span className="relative flex h-2 w-2">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                  <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-600"></span>
                </span>
                <Mic className="w-3.5 h-3.5 text-emerald-700" />
                <span>കേൾക്കുന്നു • ഓർഡർ പറയൂ (Listening...)</span>
              </div>
            )}

            {voiceStatus === "PROCESSING" && (
              <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-blue-50 border border-blue-200 text-blue-800 text-xs font-semibold">
                <Loader2 className="w-3.5 h-3.5 text-blue-600 animate-spin" />
                <span>പ്രോസസ്സ് ചെയ്യുന്നു... (Processing)</span>
              </div>
            )}

            {voiceStatus === "SPEAKING" && (
              <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-gray-100 border border-gray-300 text-gray-900 text-xs font-semibold">
                <Volume2 className="w-3.5 h-3.5 text-gray-700" />
                <span>സംസാരിക്കുന്നു... (Speaking)</span>
              </div>
            )}

            {voiceStatus === "IDLE" && (
              <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-gray-50 border border-gray-200 text-gray-600 text-xs font-medium">
                <Mic className="w-3.5 h-3.5 text-gray-400" />
                <span>തയ്യാറാണ് (Ready)</span>
              </div>
            )}

            {voiceStatus === "ERROR" && (
              <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-amber-50 border border-amber-200 text-amber-800 text-xs font-medium">
                <AlertCircle className="w-3.5 h-3.5 text-amber-600" />
                <span>മൈക്രോഫോൺ ലഭ്യമല്ല</span>
              </div>
            )}
          </div>

          {/* Mic Button */}
          <button
            onClick={toggleMic}
            type="button"
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold border transition-colors cursor-pointer ${
              voiceStatus === "LISTENING"
                ? "bg-gray-900 text-white border-gray-900 hover:bg-black"
                : "bg-white text-gray-700 border-gray-300 hover:bg-gray-50"
            }`}
          >
            {voiceStatus === "LISTENING" ? (
              <>
                <Mic className="w-3.5 h-3.5 text-white" />
                <span>മൈക്ക് ഓൺ</span>
              </>
            ) : (
              <>
                <MicOff className="w-3.5 h-3.5 text-gray-400" />
                <span>മൈക്ക് ഓഫ്</span>
              </>
            )}
          </button>
        </div>

        {/* Conversation Feedback Section */}
        {(machineSpeech || liveTranscript) && (
          <div className="flex flex-col gap-1.5 pt-1">
            {machineSpeech && (
              <div className="bg-gray-50 border border-gray-200 rounded-lg px-3 py-2 text-xs sm:text-sm text-gray-800">
                <span className="font-bold text-gray-900 mr-1.5">കിയോസ്ക്:</span>
                <span>"{machineSpeech}"</span>
              </div>
            )}

            {liveTranscript && (
              <div className="self-end bg-gray-100 border border-gray-200 text-gray-800 px-3 py-1.5 rounded-lg text-xs">
                <span className="text-gray-500 font-medium mr-1">നിങ്ങൾ:</span>
                <span className="font-semibold">"{liveTranscript}"</span>
              </div>
            )}
          </div>
        )}

        {/* Quick Suggestion Chips */}
        <div className="flex items-center gap-1.5 overflow-x-auto pb-0.5 scrollbar-none">
          <span className="text-[11px] text-gray-500 font-medium whitespace-nowrap">നിർദ്ദേശങ്ങൾ:</span>
          {getSuggestions().map((sug, idx) => (
            <button
              key={idx}
              type="button"
              onClick={() => handleManualTextInput(sug.text)}
              className="px-2.5 py-1 rounded-md text-xs bg-white hover:bg-gray-50 border border-gray-200 text-gray-700 hover:text-gray-900 hover:border-gray-300 font-medium transition-colors cursor-pointer shrink-0"
            >
              {sug.text}
            </button>
          ))}
        </div>

        {/* Minimal Search/Text Input */}
        <form onSubmit={handleSendText} className="flex items-center gap-2 pt-0.5">
          <input
            type="text"
            value={textInput}
            onChange={(e) => setTextInput(e.target.value)}
            placeholder="ഓർഡർ ടൈപ്പ് ചെയ്യുക (ഉദാ: '2 ചായ', 'പഴംപൊരി', 'കാർട്ട് കാണിക്കൂ')..."
            className="flex-1 bg-white border border-gray-200 rounded-lg px-3 py-2 text-xs sm:text-sm text-gray-900 placeholder-gray-400 focus:outline-none focus:border-gray-400 transition-colors"
          />
          <button
            type="submit"
            disabled={!textInput.trim()}
            className="px-4 py-2 rounded-lg bg-gray-900 hover:bg-black text-white text-xs font-semibold disabled:opacity-30 transition-colors flex items-center gap-1.5 cursor-pointer"
          >
            <Send className="w-3.5 h-3.5" />
            <span>അയക്കുക</span>
          </button>
        </form>

      </div>
    </div>
  );
};
