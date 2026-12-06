/* profile.js - US-03 Profile Management */
(function () {
  "use strict";
  const { api, toast } = window.Bizz;

  const form = document.getElementById("profile-form");
  const saveBtn = document.getElementById("save-btn");
  const resetBtn = document.getElementById("reset-btn");
  const FIELDS = ["name", "email", "company", "phone", "industry", "location", "bio"];
  const EMAIL_RE = /^[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}$/;

  let saved = readForm();                       // last saved values (for "Discard changes")

  function readForm() {
    const out = {};
    FIELDS.forEach((f) => { out[f] = form.elements[f].value; });
    return out;
  }
  function writeForm(values) { FIELDS.forEach((f) => { form.elements[f].value = values[f] ?? ""; }); updateCount(); }
  const isDirty = () => FIELDS.some((f) => form.elements[f].value !== saved[f]);

  /* ---------- error display ---------- */
  function clearErrors() {
    form.querySelectorAll(".field").forEach((f) => f.classList.remove("has-error"));
    form.querySelectorAll("[data-error-for]").forEach((p) => { p.textContent = ""; });
    form.querySelectorAll("[aria-invalid]").forEach((i) => i.removeAttribute("aria-invalid"));
  }
  function showErrors(errors) {
    let first = null;
    Object.entries(errors).forEach(([name, msg]) => {
      const input = form.elements[name], p = form.querySelector(`[data-error-for="${name}"]`);
      if (!input || !p) return;
      p.textContent = msg;
      input.closest(".field").classList.add("has-error");
      input.setAttribute("aria-invalid", "true");
      first = first || input;
    });
    first?.focus();
  }
  function clientValidate(v) {
    const e = {};
    if (v.name.trim().length < 2) e.name = "Full name must be at least 2 characters.";
    if (!EMAIL_RE.test(v.email.trim())) e.email = "Enter a valid email address.";
    return e;
  }

  /* ---------- live UI updates after a save ---------- */
  function renderAvatars(user) {
    document.querySelectorAll("[data-avatar]").forEach((el) => {
      el.replaceChildren();
      if (user.avatar_url) {
        const img = document.createElement("img");
        img.src = user.avatar_url + "?t=" + Date.now();
        img.alt = "Profile photo of " + user.name;
        el.append(img);
      } else {
        el.textContent = user.initials;
      }
    });
    document.getElementById("photo-remove").hidden = !user.avatar_url;
  }
  function renderUser(user) {
    document.querySelectorAll("[data-user-name]").forEach((n) => { n.textContent = user.name; });
    document.querySelectorAll("[data-user-email]").forEach((n) => { n.textContent = user.email; });
    renderAvatars(user);
    renderPending(user.pending_email);
  }
  function renderPending(pending, devLink) {
    const box = document.getElementById("pending-email");
    box.hidden = !pending;
    document.getElementById("pending-email-value").textContent = pending || "";
    const a = document.getElementById("dev-link");
    if (devLink) { a.href = devLink; a.textContent = "Development only: open the verification link"; a.hidden = false; }
    else { a.hidden = true; }
  }
  function updateCount() { document.getElementById("bio-count").textContent = form.elements.bio.value.length; }

  /* ---------- save ---------- */
  form.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    clearErrors();
    const values = readForm();
    const local = clientValidate(values);
    if (Object.keys(local).length) { showErrors(local); return; }

    saveBtn.disabled = true; saveBtn.textContent = "Saving\u2026";
    const { ok, status, data } = await api("/api/profile", { method: "PUT", json: values });
    saveBtn.disabled = false; saveBtn.textContent = "Save changes";

    if (ok) {
      renderUser(data.user);
      renderPending(data.user.pending_email, data.dev_verify_link);
      // keep the typed (pending) email in the box, but treat everything as saved
      saved = readForm();
      toast(data.message, "success", 7000);
    } else if (status === 422) {
      showErrors(data.errors || {});
      toast(data.error, "error");
    } else {
      toast(data.error || "Could not save your profile. Try again.", "error");
    }
  });

  resetBtn.addEventListener("click", () => { clearErrors(); writeForm(saved); toast("Changes discarded.", "info", 2500); });
  form.elements.bio.addEventListener("input", updateCount);
  form.addEventListener("input", (e) => {                       // clear an error as soon as the user edits that field
    const f = e.target.closest(".field");
    if (f?.classList.contains("has-error")) { f.classList.remove("has-error"); f.querySelector("[data-error-for]").textContent = ""; }
  });
  window.addEventListener("beforeunload", (e) => { if (isDirty()) { e.preventDefault(); e.returnValue = ""; } });

  /* ---------- pending email actions ---------- */
  document.getElementById("email-resend").addEventListener("click", async () => {
    const { ok, data } = await api("/api/profile/email/resend", { method: "POST" });
    if (ok) { renderPending(document.getElementById("pending-email-value").textContent, data.dev_verify_link); toast(data.message); }
    else toast(data.error, "error");
  });
  document.getElementById("email-cancel").addEventListener("click", async () => {
    const { ok, data } = await api("/api/profile/email/cancel", { method: "POST" });
    if (ok) {
      renderPending(null);
      form.elements.email.value = data.user.email; saved = readForm();
      toast(data.message, "info");
    } else toast(data.error, "error");
  });

  /* ---------- profile photo ---------- */
  const photoInput = document.getElementById("photo-input");
  document.getElementById("photo-change").addEventListener("click", () => photoInput.click());

  photoInput.addEventListener("change", async () => {
    const file = photoInput.files[0];
    photoInput.value = "";
    if (!file) return;
    if (!/^image\/(png|jpe?g|webp)$/.test(file.type)) { toast("Upload a PNG, JPG or WEBP image.", "error"); return; }
    if (file.size > 2 * 1024 * 1024) { toast("Image is too large. Maximum size is 2 MB.", "error"); return; }

    const fd = new FormData(); fd.append("photo", file);
    const { ok, data } = await api("/api/profile/photo", { method: "POST", form: fd });
    if (ok) { renderAvatars(data.user); toast(data.message); } else toast(data.error, "error");
  });

  document.getElementById("photo-remove").addEventListener("click", async () => {
    const { ok, data } = await api("/api/profile/photo", { method: "DELETE" });
    if (ok) { renderAvatars(data.user); toast(data.message, "info"); } else toast(data.error, "error");
  });
})();
