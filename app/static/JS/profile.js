/* profile.js: Profile Management extras. Every form also works without JavaScript. */
(function () {
  "use strict";

  /* ---------- About: live character counter ---------- */
  var bio = document.getElementById("bio");
  var count = document.getElementById("bio-count");
  if (bio && count) bio.addEventListener("input", function () { count.textContent = bio.value.length; });

  /* ---------- Photo: check the file, show a preview, then offer "Save photo" ---------- */
  var photo = document.getElementById("photo");
  var save = document.getElementById("photo-save");
  var hint = document.getElementById("photo-hint");
  var avatar = document.querySelector(".account [data-avatar]");
  if (photo && save && hint && avatar) {
    photo.addEventListener("change", function () {
      var file = photo.files[0];
      save.hidden = true;
      if (!file) return;
      if (!/^image\/(png|jpeg|webp)$/.test(file.type)) { hint.textContent = "Unsupported file. Choose a PNG, JPG or WEBP image."; photo.value = ""; return; }
      if (file.size > 2 * 1024 * 1024) { hint.textContent = "Image is too large. Maximum size is 2 MB."; photo.value = ""; return; }
      var reader = new FileReader();
      reader.onload = function () {
        avatar.replaceChildren();
        var image = document.createElement("img");
        image.src = reader.result;
        image.alt = "";
        avatar.append(image);
      };
      reader.readAsDataURL(file);
      hint.textContent = file.name + " is ready. Press Save photo to keep it.";
      save.hidden = false;
    });
  }

  /* ---------- Details: warn before leaving with unsaved changes ---------- */
  var details = document.getElementById("details-form");
  if (details) {
    var changed = false;
    details.addEventListener("input", function () { changed = true; });
    details.addEventListener("submit", function () { changed = false; });
    window.addEventListener("beforeunload", function (event) { if (changed) { event.preventDefault(); event.returnValue = ""; } });
  }

  /* ---------- Password: strength meter and "passwords match" check ---------- */
  var fresh = document.getElementById("new_password");
  var again = document.getElementById("confirm_password");
  var bar = document.getElementById("meter-bar");
  var text = document.getElementById("meter-text");
  var same = document.getElementById("confirm-text");
  if (fresh && bar && text) {
    var words = ["Too short", "Weak", "Fair", "Good", "Strong"];
    fresh.addEventListener("input", function () {
      var value = fresh.value, level = 0;
      if (value.length >= 8) level++;
      if (/[A-Za-z]/.test(value) && /\d/.test(value)) level++;
      if (value.length >= 12) level++;
      if (/[^A-Za-z0-9]/.test(value) && value.length >= 8) level++;
      bar.style.width = (level * 25) + "%";
      bar.dataset.level = level;
      text.textContent = value ? "Strength: " + words[level] : "At least 8 characters, with a letter and a number.";
      check();
    });
  }
  function check() {
    if (!again || !same) return;
    same.textContent = again.value ? (again.value === fresh.value ? "Passwords match." : "Passwords do not match yet.") : "";
  }
  if (again) again.addEventListener("input", check);
})();
