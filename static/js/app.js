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

/* Blokuje ponowne wysłanie formularza (np. podwójne kliknięcie „Zarezerwuj”). */
Deskly.ready(function () {
  "use strict";

  document.addEventListener("submit", function (event) {
    var form = event.target;
    if (event.defaultPrevented || (form.method || "").toLowerCase() !== "post") {
      return;
    }
    if (form.dataset.submitted) {
      event.preventDefault();
      return;
    }
    form.dataset.submitted = "true";
    form.setAttribute("aria-busy", "true");
    /* Wyłączamy przyciski dopiero po zebraniu danych formularza,
       inaczej nazwa i wartość klikniętego przycisku nie zostałyby wysłane. */
    window.setTimeout(function () {
      form.querySelectorAll("button[type=submit]").forEach(function (button) {
        button.disabled = true;
      });
    }, 0);
  });

  /* Powrót przyciskiem „wstecz” przywraca stronę z pamięci – odblokuj formularze. */
  window.addEventListener("pageshow", function (event) {
    if (!event.persisted) {
      return;
    }
    document.querySelectorAll("form[data-submitted]").forEach(function (form) {
      delete form.dataset.submitted;
      form.removeAttribute("aria-busy");
      form.querySelectorAll("button[type=submit]").forEach(function (button) {
        button.disabled = false;
      });
    });
  });
});

/* Nawigacja: wyróżnienie bieżącej strony i menu rozwijane na telefonie. */
Deskly.ready(function () {
  "use strict";

  var header = document.querySelector("body > header");
  var nav = header && header.querySelector("nav");
  if (!nav) {
    return;
  }

  var best = null;
  nav.querySelectorAll("a[href]").forEach(function (link) {
    var path = new URL(link.href, window.location.href).pathname;
    if (path !== "/" && window.location.pathname.indexOf(path) === 0) {
      if (!best || path.length > best.path.length) {
        best = { link: link, path: path };
      }
    }
  });
  if (best) {
    best.link.setAttribute("aria-current", "page");
  }

  var toggle = document.createElement("button");
  toggle.type = "button";
  toggle.className = "nav-toggle";
  toggle.setAttribute("aria-expanded", "false");
  toggle.setAttribute("aria-label", Deskly.text({ pl: "Menu", en: "Menu" }));
  toggle.innerHTML = '<span class="nav-toggle-bars" aria-hidden="true"></span>';
  toggle.addEventListener("click", function () {
    var open = header.classList.toggle("nav-open");
    toggle.setAttribute("aria-expanded", open ? "true" : "false");
  });
  header.insertBefore(toggle, nav);
});
