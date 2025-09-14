/* Deskly – drobne usprawnienia interfejsu. Strona działa także bez JS. */
window.Deskly = (function () {
  "use strict";

  var language = (document.documentElement.lang || "pl").slice(0, 2);

  document.documentElement.classList.add("js");

  return {
    language: language,
    /* Zwraca tekst w języku strony; domyślnie polski. */
    text: function (texts) {
      return texts[language] || texts.pl;
    },
    ready: function (callback) {
      if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", callback);
      } else {
        callback();
      }
    }
  };
})();

/* Komunikaty: przycisk zamknięcia, komunikaty o sukcesie znikają same. */
Deskly.ready(function () {
  "use strict";

  var HIDE_AFTER_MS = 6000;

  function hide(message) {
    message.classList.add("is-hiding");
    window.setTimeout(function () {
      message.remove();
    }, 300);
  }

  document.querySelectorAll(".message").forEach(function (message) {
    var close = document.createElement("button");
    close.type = "button";
    close.className = "message-close";
    close.setAttribute("aria-label", Deskly.text({ pl: "Zamknij", en: "Close" }));
    close.textContent = "×";
    close.addEventListener("click", function () {
      hide(message);
    });
    message.appendChild(close);

    if (message.classList.contains("message-success")) {
      window.setTimeout(function () {
        hide(message);
      }, HIDE_AFTER_MS);
    }
  });
});
