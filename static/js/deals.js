~/* My deals filters, and chat: quick replies, offers, Enter to send, auto refresh. */
(function () {
  "use strict";
  const $ = (s) => document.querySelector(s);
  const all = (s) => document.querySelectorAll(s);

  let tab = "all";
  const find = $("[data-find]");
  function filter() {
    const q = find.value.trim().toLowerCase();
    let shown = 0;
    all("[data-item]").forEach((el) => {
      el.hidden = !(el.textContent.toLowerCase().includes(q) && (el.dataset.tags || "all").split(" ").includes(tab));
      if (!el.hidden) shown++;
    });
    const none = $("[data-none]");
    if (none) none.hidden = shown > 0 || !$("[data-item]");
  }
  if (find) find.addEventListener("input", filter);
  all("[data-tab]").forEach((b) => b.addEventListener("click", () => {
    tab = b.dataset.tab;
    all("[data-tab]").forEach((x) => x.setAttribute("aria-pressed", x === b));
    filter();
  }));

  const chat = $("[data-chat]");
  if (!chat) return;
  const box = $("#body");
  const count = () => ($("[data-count]").textContent = box.value.length + "/1000");
  const put = (text) => { box.value = text.slice(0, 1000); count(); box.focus(); };
  const bottom = () => (chat.scrollTop = chat.scrollHeight);
  bottom();
  box.addEventListener("input", count);
  box.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
      e.preventDefault();
      if (box.value.trim()) box.form.requestSubmit();
    }
  });
  box.form.addEventListener("submit", () => (box.form.querySelector(".composer__foot button").disabled = true));
  all("[data-quick]").forEach((b) => b.addEventListener("click", () => put(b.dataset.quick)));
  const add = $("[data-offer-add]");
  if (add) add.addEventListener("click", () => {
    const n = Math.round(Number($("[data-offer]").value));
    if (n > 0) put("Offer: " + add.dataset.offerAdd + " " + n.toLocaleString("en-US") + "\n" + box.value);
  });

  // Check for new messages every 8 seconds while the tab is visible.
  setInterval(async () => {
    if (document.hidden) return;
    try {
      const page = new DOMParser().parseFromString(await (await fetch(location.href)).text(), "text/html");
      const fresh = page.querySelector("[data-chat]");
      if (!fresh || fresh.innerHTML === chat.innerHTML) return;
      const atEnd = chat.scrollHeight - chat.scrollTop - chat.clientHeight < 80;
      chat.innerHTML = fresh.innerHTML;
      if (atEnd) bottom();
    } catch (e) { /* offline: try again next time */ }
  }, 8000);
})();
