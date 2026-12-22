/* settings.js - notification switches (saved instantly) */
(function () {
  "use strict";
  const { api, toast } = window.Bizz;

  document.querySelectorAll(".switch[data-pref]").forEach((sw) => {
    sw.addEventListener("click", async () => {
      const next = sw.getAttribute("aria-checked") !== "true";
      sw.setAttribute("aria-checked", String(next));           // optimistic
      sw.disabled = true;
      const { ok, data } = await api("/api/settings", { method: "PUT", json: { key: sw.dataset.pref, value: next } });
      sw.disabled = false;
      if (ok) toast(data.message, "success", 2000);
      else { sw.setAttribute("aria-checked", String(!next)); toast(data.error || "Could not save.", "error"); }
    });
  });
})();

