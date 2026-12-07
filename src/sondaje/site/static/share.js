/* Share control (docs/ux/sharing.md §11, T-055). No third-party script and no request on page
   load: the device share menu (navigator.share), copy link (Clipboard API) and Escape to close.
   Without this script, the links still work and the address stays in its field. */
(function () {
  "use strict";
  var boxes = document.querySelectorAll("[data-share-control]");
  Array.prototype.forEach.call(boxes, function (box) {
    var url = box.getAttribute("data-share-url");
    var menu = box.querySelector("details");
    var status = box.querySelector("[data-share-status]");
    var fallback = box.querySelector("[data-share-fallback]");
    var field = box.querySelector("[data-share-field]");
    var native = box.querySelector("[data-share-native]");
    var copy = box.querySelector("[data-share-copy]");
    function say(message) {
      status.textContent = message;
      setTimeout(function () {
        if (status.textContent === message) { status.textContent = ""; }
      }, 3000);
    }
    if (navigator.share) {
      native.hidden = false;
      native.addEventListener("click", function () {
        navigator.share({
          title: box.getAttribute("data-share-title"),
          text: box.getAttribute("data-share-text"),
          url: url
        }).catch(function () { /* cancelled: nothing happens */ });
      });
    }
    if (navigator.clipboard && window.isSecureContext) {
      copy.hidden = false;
      fallback.hidden = true;
      copy.addEventListener("click", function () {
        navigator.clipboard.writeText(url).then(function () {
          say(copy.getAttribute("data-done"));
        }, function () {
          fallback.hidden = false;
          field.select();
          say(copy.getAttribute("data-failed"));
        });
      });
    }
    field.addEventListener("focus", function () { field.select(); });
    box.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && menu.open) {
        menu.open = false;
        menu.querySelector("summary").focus();
      }
    });
  });
})();
