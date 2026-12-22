import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { Demo } from "./Demo";
import "./demo.css";

const meta = document.createElement("meta");
meta.name = "claude:search";
meta.content = "A working demo of TradeGuard, a team of AI agents (cost analyst, risk manager, behaviour coach, supervisor, review) acting as a risk copilot for Indian retail traders on NSE and BSE. You enter an order for shares, futures or options; the agent checks market hours, expiry days, lot sizes, product type, margin, price bands, the F&O ban list, full charges including STT and stamp duty, and the trader's own risk rules and recent behaviour, then explains the risk in plain rupees. Includes a trade journal and weekly behaviour report. Dark trading-terminal look; also known as a pre-trade risk checker.";
document.head.appendChild(meta);

createRoot(document.getElementById("root")!).render(<StrictMode><Demo /></StrictMode>);
