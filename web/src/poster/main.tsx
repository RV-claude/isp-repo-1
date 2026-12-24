import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { Poster } from "./Poster";
import "./poster.css";

createRoot(document.getElementById("root")!).render(<StrictMode><Poster /></StrictMode>);
