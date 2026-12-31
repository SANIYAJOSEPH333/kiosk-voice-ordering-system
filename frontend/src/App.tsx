import React from "react";
import { OrderProvider, useOrder } from "./state/OrderContext";
import { WelcomeScreen } from "./components/WelcomeScreen";
import { MenuScreen } from "./components/MenuScreen";
import { CartScreen } from "./components/CartScreen";
import { BillScreen } from "./components/BillScreen";

const KioskContent: React.FC = () => {
  const { conversationState } = useOrder();

  switch (conversationState) {
    case "WELCOME":
      return <WelcomeScreen />;
    case "MENU":
    case "ASKING_QUANTITY":
    case "ADDING_ITEM":
    case "ASKING_ANYTHING_ELSE":
      return <MenuScreen />;
    case "CART":
    case "ASKING_ORDER_CONFIRMATION":
      return <CartScreen />;
    case "BILL":
    case "END":
      return <BillScreen />;
    default:
      return <WelcomeScreen />;
  }
};

export default function App() {
  return (
    <OrderProvider>
      <div className="min-h-screen bg-white text-gray-900 font-sans antialiased">
        <KioskContent />
      </div>
    </OrderProvider>
  );
}
