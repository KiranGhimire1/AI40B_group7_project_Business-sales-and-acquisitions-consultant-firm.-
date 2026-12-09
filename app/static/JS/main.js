/* main.js: messages fade away by themselves (errors stay until you click them) */
(function () {
  "use strict";
  document.querySelectorAll(".flash").forEach(function (message) {
    function hide() {
      message.classList.add("is-leaving");
      setTimeout(function () { message.remove(); }, 300);
    }
    message.addEventListener("click", hide);
    if (!message.classList.contains("flash--error")) setTimeout(hide, 6000);
  });
})();
