/* Admin area script: confirmations, small helpers. */
(function () {
  "use strict";
  document.querySelectorAll("[data-confirm]").forEach(function (el) {
    el.addEventListener("click", function (e) {
      var msg = el.getAttribute("data-confirm-message") || (el.closest("form") ? "حذف؟" : "Confirm?");
      if (!window.confirm(msg)) e.preventDefault();
    });
  });
})();
