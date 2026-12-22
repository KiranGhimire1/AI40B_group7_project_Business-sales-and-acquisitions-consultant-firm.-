/* matching.js: Buyer Matching extras. The form also works without JavaScript. */
(function () {
  "use strict";
  var form = document.getElementById("prefs-form");
  if (!form) return;

  /* ---------- the maximum budget can not be lower than the minimum ---------- */
  var low = document.getElementById("min_price");
  var high = document.getElementById("max_price");
  var message = document.getElementById("budget-error");
  function checkBudget() {
    var wrong = low.value !== "" && high.value !== "" && Number(low.value) > Number(high.value);
    message.textContent = wrong ? "Maximum budget must be at least the minimum budget." : "";
    high.closest(".field").classList.toggle("has-error", wrong);
    return !wrong;
  }
  low.addEventListener("input", checkBudget);
  high.addEventListener("input", checkBudget);
  form.addEventListener("submit", function (event) { if (!checkBudget()) { event.preventDefault(); high.focus(); } });
})();
