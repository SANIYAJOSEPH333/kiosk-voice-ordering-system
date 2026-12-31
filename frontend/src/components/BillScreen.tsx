import React, { useEffect, useState } from "react";
import {
  QrCode,
  CheckCircle,
  RefreshCw,
  Printer,
  Loader2,
  AlertCircle,
} from "lucide-react";
import confetti from "canvas-confetti";
import { useOrder } from "../state/OrderContext";

export const BillScreen: React.FC = () => {
  const { currentBill, cancelOrder, conversationState } = useOrder();
  const [printStatus, setPrintStatus] = useState<"idle" | "preparing" | "error">("idle");
  const [printError, setPrintError] = useState<string | null>(null);

  useEffect(() => {
    if (conversationState === "BILL") {
      try {
        confetti({
          particleCount: 60,
          spread: 60,
          origin: { y: 0.6 },
          colors: ["#111827", "#16A34A", "#6B7280", "#E5E7EB"],
        });
      } catch {
        // Confetti fallback
      }
    }
  }, [conversationState]);

  // Clean up print state after print dialog closes
  useEffect(() => {
    const handleAfterPrint = () => {
      setPrintStatus("idle");
    };
    window.addEventListener("afterprint", handleAfterPrint);
    return () => {
      window.removeEventListener("afterprint", handleAfterPrint);
    };
  }, []);

  if (conversationState !== "BILL" || !currentBill) {
    return null;
  }

  const handlePrintBill = () => {
    setPrintError(null);
    setPrintStatus("preparing");

    // Allow UI to render the "Preparing bill..." visual state before opening print dialog
    setTimeout(() => {
      try {
        window.print();
        setPrintStatus("idle");
      } catch (err) {
        console.error("Print dialog invocation error:", err);
        setPrintStatus("error");
        setPrintError("Unable to open the print dialog. Please try again.");
      }
    }, 250);
  };

  const billDate = new Date(currentBill.created_at);
  const formattedDate = billDate.toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  });
  const formattedTime = billDate.toLocaleTimeString("en-IN", {
    hour: "2-digit",
    minute: "2-digit",
    hour12: true,
  });
  const fullDateTimeDisplay = `${formattedDate}, ${formattedTime}`;

  return (
    <>
      {/* =========================================================================
          1. KIOSK TOUCHSCREEN DISPLAY (Visible on Screen, Hidden during Print)
          ========================================================================= */}
      <div className="kiosk-screen-only min-h-screen bg-white text-gray-900 flex flex-col justify-between items-center p-4 sm:p-8 animate-fade-in no-print select-none">
        
        {/* Top Header Status */}
        <div className="w-full max-w-lg text-center py-2">
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-50 border border-emerald-200 text-emerald-800 font-bold text-xs uppercase tracking-wider mb-2">
            <CheckCircle className="w-4 h-4 stroke-[2.5]" />
            <span>ഓർഡർ സ്ഥിരീകരിച്ചു • Order Confirmed</span>
          </div>
          <h1 className="font-display font-extrabold text-2xl sm:text-3xl text-gray-900 tracking-tight">
            പേയ്‌മെന്റ് രസീത് (Bill Receipt)
          </h1>
          <p className="text-xs sm:text-sm text-gray-500 mt-0.5 font-medium">
            പണം അടയ്ക്കുന്നതിനായി താഴെയുള്ള ക്യു ആർ കോഡ് സ്കാൻ ചെയ്യുക. നന്ദി!
          </p>
        </div>

        {/* Clean Digital Receipt Container */}
        <div className="w-full max-w-md bg-white border border-gray-200 rounded-2xl p-6 sm:p-7 shadow-sm flex flex-col gap-4 text-gray-900">
          
          {/* Restaurant Header */}
          <div className="text-center pb-3 border-b border-gray-100">
            <h2 className="font-display font-extrabold text-xl sm:text-2xl text-gray-900">
              {currentBill.restaurant_name || "വൈന്നേരം"}
            </h2>
            <p className="text-xs text-gray-500 mt-0.5 font-medium">
              {currentBill.restaurant_tagline || "Traditional Kerala Delicacies & Tea Stall"}
            </p>
            
            <div className="mt-3 flex items-center justify-between text-xs text-gray-600 bg-gray-50 p-2.5 rounded-lg border border-gray-200 font-mono">
              <span>ഓർഡർ: <strong>{currentBill.order_number}</strong></span>
              <span>ബിൽ: <strong>{currentBill.bill_number}</strong></span>
            </div>
            <div className="text-[11px] text-gray-400 text-right mt-1 font-mono">
              {fullDateTimeDisplay}
            </div>
          </div>

          {/* Itemized Table */}
          <div className="divide-y divide-gray-100 text-xs sm:text-sm">
            <div className="pb-1.5 font-bold text-gray-400 flex justify-between uppercase tracking-wider text-[10px]">
              <span>വിഭവം (Item)</span>
              <span className="text-right">ആകെ (Total)</span>
            </div>

            {currentBill.items.map((item) => (
              <div key={item.id} className="py-2 flex justify-between items-start">
                <div>
                  <div className="font-semibold text-gray-900 text-sm">{item.product_name}</div>
                  <div className="text-[11px] text-gray-500">
                    {item.quantity} × ₹{item.unit_price.toFixed(2)} / {item.product_unit}
                  </div>
                </div>
                <div className="font-bold text-gray-900 text-right text-sm">
                  ₹{item.item_total.toFixed(2)}
                </div>
              </div>
            ))}
          </div>

          {/* Totals Section */}
          <div className="pt-3 border-t border-gray-200 space-y-1 text-xs sm:text-sm">
            <div className="flex justify-between text-gray-600">
              <span>ഉപആകെ (Subtotal)</span>
              <span className="font-medium text-gray-900">₹{currentBill.subtotal.toFixed(2)}</span>
            </div>
            <div className="flex justify-between text-gray-600">
              <span>ജിഎസ്ടി (GST 5%)</span>
              <span className="font-medium text-gray-900">₹{currentBill.tax.toFixed(2)}</span>
            </div>
            <div className="pt-2 border-t border-gray-200 flex justify-between items-baseline">
              <span className="text-base font-extrabold uppercase text-gray-900">
                ആകെ തുക (Grand Total)
              </span>
              <span className="text-2xl font-extrabold font-display text-gray-900">
                ₹{currentBill.total.toFixed(2)}
              </span>
            </div>
          </div>

          {/* QR Code Container */}
          <div className="mt-1 p-4 rounded-xl bg-gray-50 border border-gray-200 flex flex-col items-center justify-center">
            <div className="text-gray-700 font-bold text-xs uppercase tracking-wider mb-2 flex items-center gap-1.5">
              <QrCode className="w-4 h-4 text-gray-800" />
              <span>UPI ആപ്പുകൾ വഴി സ്കാൻ ചെയ്യുക</span>
            </div>
            
            <div className="p-2 bg-white rounded-lg border border-gray-200 shadow-2xs">
              <img
                src={currentBill.qr_code}
                alt="Payment UPI QR Code"
                className="w-44 h-44 sm:w-48 sm:h-48 object-contain"
              />
            </div>

            <p className="text-[10px] text-gray-500 mt-2 font-medium">
              GPay • PhonePe • Paytm • BHIM • Amazon Pay
            </p>
          </div>

        </div>

        {/* Error Alert if Print Fails */}
        {printError && (
          <div className="w-full max-w-md mt-3 p-3 rounded-xl bg-red-50 border border-red-200 text-red-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-red-600 shrink-0" />
            <span className="flex-1 font-medium">{printError}</span>
            <button
              onClick={() => setPrintError(null)}
              type="button"
              className="px-2 py-0.5 bg-red-100 hover:bg-red-200 text-red-800 rounded font-semibold text-xs"
            >
              ശരി
            </button>
          </div>
        )}

        {/* Bottom Action Controls */}
        <div className="w-full max-w-md my-4 flex flex-col gap-2.5">
          
          {/* Touchscreen PRINT BILL Button */}
          <button
            id="print-bill-btn"
            onClick={handlePrintBill}
            disabled={printStatus === "preparing"}
            type="button"
            className="w-full min-h-[52px] py-3.5 px-6 rounded-xl bg-gray-900 hover:bg-black text-white font-display font-extrabold text-base uppercase tracking-wider flex items-center justify-center gap-2.5 transition-all duration-150 shadow-sm active:scale-98 cursor-pointer disabled:opacity-50"
          >
            {printStatus === "preparing" ? (
              <>
                <Loader2 className="w-5 h-5 animate-spin" />
                <span>Preparing bill... (ബിൽ പ്രിന്റ് ചെയ്യുന്നു...)</span>
              </>
            ) : (
              <>
                <Printer className="w-5 h-5" />
                <span>PRINT BILL (ബിൽ പ്രിന്റ് ചെയ്യുക)</span>
              </>
            )}
          </button>

          {/* New Order Button */}
          <button
            onClick={cancelOrder}
            type="button"
            className="w-full py-3 px-4 rounded-xl bg-white hover:bg-gray-50 border border-gray-300 text-gray-700 font-semibold text-xs uppercase tracking-wider flex items-center justify-center gap-2 transition-colors active:scale-98 cursor-pointer"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            <span>പുതിയ ഓർഡർ തുടങ്ങുക (START NEW ORDER)</span>
          </button>
        </div>

      </div>

      {/* =========================================================================
          2. DEDICATED PRINT RECEIPT (Hidden on Screen, Printed on Paper)
          ========================================================================= */}
      <div id="printable-receipt" className="hidden print:block">
        <div style={{ textAlign: "center", marginBottom: "4px" }}>
          <div style={{ fontSize: "16px", fontWeight: "bold", textTransform: "uppercase", letterSpacing: "1px" }}>
            {currentBill.restaurant_name || "വൈന്നേരം"}
          </div>
          <div style={{ fontSize: "10px", margin: "2px 0 4px 0", color: "#333333" }}>
            {currentBill.restaurant_tagline || "Traditional Kerala Delicacies & Tea Stall"}
          </div>
          <div style={{ borderTop: "1.5px solid #000000", margin: "4px 0" }} />
          <div style={{ fontSize: "13px", fontWeight: "bold", letterSpacing: "1px", margin: "3px 0" }}>
            BILL / RECEIPT
          </div>
          <div style={{ borderTop: "1px dashed #000000", margin: "4px 0" }} />
        </div>

        {/* Bill Metadata */}
        <div style={{ fontSize: "11px", margin: "4px 0", lineHeight: "1.4" }}>
          <div style={{ display: "flex", justifyContent: "space-between" }}>
            <span>Bill No:</span>
            <strong>{currentBill.bill_number}</strong>
          </div>
          <div style={{ display: "flex", justifyContent: "space-between" }}>
            <span>Order No:</span>
            <strong>{currentBill.order_number}</strong>
          </div>
          <div style={{ display: "flex", justifyContent: "space-between" }}>
            <span>Date:</span>
            <span>{formattedDate}</span>
          </div>
          <div style={{ display: "flex", justifyContent: "space-between" }}>
            <span>Time:</span>
            <span>{formattedTime}</span>
          </div>
        </div>

        <div style={{ borderTop: "1px dashed #000000", margin: "5px 0" }} />

        {/* Itemized Table Header */}
        <div style={{ display: "flex", justifyContent: "space-between", fontSize: "10px", fontWeight: "bold", paddingBottom: "2px" }}>
          <span style={{ flex: "1 1 55%", textAlign: "left" }}>ITEM</span>
          <span style={{ flex: "0 0 15%", textAlign: "center" }}>QTY</span>
          <span style={{ flex: "0 0 30%", textAlign: "right" }}>PRICE</span>
        </div>

        <div style={{ borderTop: "1px dotted #000000", margin: "3px 0 4px 0" }} />

        {/* Itemized Rows */}
        <div style={{ fontSize: "11px" }}>
          {currentBill.items.map((item, idx) => (
            <div key={idx} style={{ display: "flex", justifyContent: "space-between", margin: "3px 0" }}>
              <span style={{ flex: "1 1 55%", textAlign: "left", wordBreak: "break-word" }}>
                {item.product_name}
              </span>
              <span style={{ flex: "0 0 15%", textAlign: "center" }}>
                {item.quantity}
              </span>
              <span style={{ flex: "0 0 30%", textAlign: "right", fontWeight: "600" }}>
                ₹{item.item_total.toFixed(2)}
              </span>
            </div>
          ))}
        </div>

        <div style={{ borderTop: "1px dashed #000000", margin: "6px 0" }} />

        {/* Subtotal, Tax, Grand Total */}
        <div style={{ fontSize: "11px", lineHeight: "1.5" }}>
          <div style={{ display: "flex", justifyContent: "space-between" }}>
            <span>Subtotal:</span>
            <span>₹{currentBill.subtotal.toFixed(2)}</span>
          </div>
          <div style={{ display: "flex", justifyContent: "space-between" }}>
            <span>Tax (GST 5%):</span>
            <span>₹{currentBill.tax.toFixed(2)}</span>
          </div>
          <div style={{ borderTop: "1.5px solid #000000", margin: "4px 0" }} />
          <div style={{ display: "flex", justifyContent: "space-between", fontSize: "13px", fontWeight: "bold" }}>
            <span>TOTAL:</span>
            <span>₹{currentBill.total.toFixed(2)}</span>
          </div>
          <div style={{ borderTop: "1.5px solid #000000", margin: "4px 0" }} />
        </div>

        {/* High-Contrast Printable QR Code Section */}
        <div style={{ textAlign: "center", margin: "8px 0" }}>
          <div style={{ fontSize: "10px", fontWeight: "bold", marginBottom: "4px" }}>
            Scan to pay externally
          </div>
          <div style={{ display: "inline-block", padding: "4px", backgroundColor: "#ffffff", border: "1px solid #000000" }}>
            <img
              src={currentBill.qr_code}
              alt="Payment QR Code"
              className="receipt-qr-code-img"
              style={{ width: "140px", height: "140px", display: "block", margin: "0 auto" }}
            />
          </div>
          <div style={{ fontSize: "9px", marginTop: "3px", color: "#333333" }}>
            Scan to make payment
          </div>
        </div>

        <div style={{ borderTop: "1px dashed #000000", margin: "6px 0" }} />

        {/* Receipt Footer */}
        <div style={{ textAlign: "center", marginTop: "6px", fontSize: "11px" }}>
          <div style={{ fontWeight: "bold" }}>Thank you! Visit again!</div>
          <div style={{ fontSize: "9px", marginTop: "2px" }}>നന്ദി! വീണ്ടും സന്ദർശിക്കുക</div>
        </div>
      </div>
    </>
  );
};
