import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import { setDefaultTokenStore } from "./hooks/useSession";
import { browserTokenStore, createTokenStore } from "./services/tokenStore";
import "./styles/tokens.css";
import "./styles/app.css";

async function start() {
  // The remembered sign-in comes from Windows Credential Manager before the first render.
  setDefaultTokenStore(await createTokenStore().catch(() => browserTokenStore()));
  ReactDOM.createRoot(document.getElementById("root") as HTMLElement).render(
    <React.StrictMode>
      <App />
    </React.StrictMode>,
  );
}

void start();
