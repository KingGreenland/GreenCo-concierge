(() => {
  "use strict";
  const configured = String(window.GREENCO_CLONE_PUBLIC_URL || "").trim();
  let clone;
  try {
    clone = new URL(configured);
    if (clone.protocol !== "https:" || !clone.hostname || clone.username || clone.password) {
      throw new Error("The Clone endpoint must be an HTTPS URL.");
    }
  } catch (_) {
    document.getElementById("connection").textContent = "The Concierge endpoint is not configured safely.";
    return;
  }

  const base = clone.origin;
  const frame = document.getElementById("concierge");
  const connection = document.getElementById("connection");
  frame.src = base + "/concierge-widget";
  document.getElementById("open-brain").href = base;

  frame.addEventListener("load", () => {
    frame.contentWindow.postMessage(
      { type: "greenco-website-context", path: window.location.pathname },
      base
    );
    connection.textContent = "Website connected to the configured Clone interface. Runtime readiness is shown inside the Concierge.";
  });

  window.addEventListener("message", event => {
    if (event.origin !== base || !event.data || typeof event.data !== "object") return;
    if (event.data.type === "greenco-concierge-minimize") {
      frame.classList.add("minimized");
      connection.textContent = "Concierge minimized. Reopen it using the Open Concierge link.";
      return;
    }
    if (event.data.type === "greenco-concierge-navigate") {
      const path = event.data.path;
      if (typeof path !== "string" || !path.startsWith("/") || path.startsWith("//") || path.includes("\\")) return;
      let target;
      try { target = new URL(path, base); } catch (_) { return; }
      if (target.origin !== base) return;
      window.location.assign(target.href);
    }
  });
})();
