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

/* Potwierdzenie przed akcjami, których nie da się cofnąć: <form data-confirm="klucz">. */
Deskly.confirmations = {
  "cancel-reservation": {
    pl: "Na pewno anulować tę rezerwację? Stanowisko od razu stanie się wolne dla innych.",
    en: "Cancel this reservation? The desk becomes free for others right away."
  }
};

Deskly.ready(function () {
  "use strict";

  document.addEventListener("submit", function (event) {
    var key = event.target.dataset && event.target.dataset.confirm;
    var texts = key && Deskly.confirmations[key];
    if (texts && !window.confirm(Deskly.text(texts))) {
      event.preventDefault();
    }
  }, true);
});

/* Odliczanie do terminu potwierdzenia obecności: <span data-deadline="ISO 8601">. */
Deskly.ready(function () {
  "use strict";

  var SOON_MINUTES = 30;
  var items = document.querySelectorAll("[data-deadline]");
  if (!items.length) {
    return;
  }

  function label(minutes) {
    if (minutes <= 0) {
      return Deskly.text({ pl: "termin minął", en: "deadline passed" });
    }
    if (minutes < 60) {
      return Deskly.text({ pl: "zostało " + minutes + " min", en: minutes + " min left" });
    }
    var hours = Math.floor(minutes / 60);
    if (hours < 24) {
      return Deskly.text({
        pl: "zostało " + hours + " h " + (minutes % 60) + " min",
        en: hours + " h " + (minutes % 60) + " min left"
      });
    }
    return "";
  }

  function update() {
    var now = Date.now();
    items.forEach(function (item) {
      var deadline = Date.parse(item.dataset.deadline);
      if (isNaN(deadline)) {
        return;
      }
      var output = item.querySelector(".countdown");
      if (!output) {
        output = document.createElement("small");
        output.className = "countdown";
        output.setAttribute("aria-live", "polite");
        item.appendChild(output);
      }
      var minutes = Math.ceil((deadline - now) / 60000);
      output.textContent = label(minutes);
      output.classList.toggle("is-soon", minutes > 0 && minutes <= SOON_MINUTES);
      output.classList.toggle("is-over", minutes <= 0);
    });
  }

  update();
  window.setInterval(update, 30000);
});

/* Raporty: pod komórkami z wartością procentową rysuje pasek. */
Deskly.ready(function () {
  "use strict";

  var PERCENT = /^\s*(\d+(?:[.,]\d+)?)\s*%/;

  document.querySelectorAll("main td").forEach(function (cell) {
    var match = PERCENT.exec(cell.textContent);
    if (!match) {
      return;
    }
    var value = Math.min(100, parseFloat(match[1].replace(",", ".")));
    cell.classList.add("has-bar");
    cell.style.setProperty("--percent", value);
    cell.dataset.percent = value;
  });
});

Deskly.confirmations["disable-desk"] = {
  pl: "Wyłączyć stanowisko? Wszystkie jego przyszłe rezerwacje zostaną anulowane, a pracownicy dostaną e-mail.",
  en: "Take the desk out of order? All its upcoming reservations will be cancelled and employees notified by email."
};

/* Lista sprzątania: kliknięcie odhacza stanowisko; stan pamiętany w przeglądarce dla danego dnia. */
Deskly.ready(function () {
  "use strict";

  document.querySelectorAll(".checklist").forEach(function (list) {
    var key = "deskly-checklist:" + window.location.pathname + ":" + (list.dataset.day || window.location.search);
    var done = {};
    try {
      done = JSON.parse(window.localStorage.getItem(key)) || {};
    } catch (error) {
      done = {};
    }

    function save() {
      try {
        window.localStorage.setItem(key, JSON.stringify(done));
      } catch (error) {
        /* Brak dostępu do pamięci przeglądarki – odhaczenia działają do odświeżenia strony. */
      }
    }

    list.querySelectorAll("li").forEach(function (item) {
      var id = item.textContent.trim();
      item.setAttribute("role", "checkbox");
      item.tabIndex = 0;

      function render() {
        item.classList.toggle("is-done", !!done[id]);
        item.setAttribute("aria-checked", done[id] ? "true" : "false");
      }

      function flip() {
        if (done[id]) {
          delete done[id];
        } else {
          done[id] = true;
        }
        save();
        render();
      }

      item.addEventListener("click", flip);
      item.addEventListener("keydown", function (event) {
        if (event.key === " " || event.key === "Enter") {
          event.preventDefault();
          flip();
        }
      });
      render();
    });

    var reset = document.querySelector("[data-checklist-reset]");
    if (reset) {
      reset.addEventListener("click", function () {
        Object.keys(done).forEach(function (id) {
          delete done[id];
        });
        save();
        list.querySelectorAll("li").forEach(function (item) {
          item.classList.remove("is-done");
          item.setAttribute("aria-checked", "false");
        });
      });
    }
  });
});

/* Statystyki: w każdej kolumnie z paskami wyróżnia najwyższą wartość.
   Tabele, w których wiersze to różne miary, mają klasę no-peak. */
Deskly.ready(function () {
  "use strict";

  document.querySelectorAll("main table:not(.no-peak)").forEach(function (table) {
    var columns = {};
    table.querySelectorAll("td.has-bar").forEach(function (cell) {
      (columns[cell.cellIndex] = columns[cell.cellIndex] || []).push(cell);
    });
    Object.keys(columns).forEach(function (index) {
      var cells = columns[index];
      if (cells.length < 3) {
        return;
      }
      var peak = cells.reduce(function (best, cell) {
        return parseFloat(cell.dataset.percent) > parseFloat(best.dataset.percent) ? cell : best;
      });
      if (parseFloat(peak.dataset.percent) > 0) {
        peak.classList.add("is-peak");
        peak.title = Deskly.text({ pl: "Najwyższa wartość", en: "Highest value" });
      }
    });
  });
});

Deskly.confirmations["regenerate-qr"] = {
  pl: "Wygenerować nowy kod QR? Obecna naklejka przestanie działać – trzeba wydrukować i nakleić nową.",
  en: "Generate a new QR code? The current sticker will stop working – you will need to print and attach a new one."
};

Deskly.confirmations["cancel-team-day"] = {
  pl: "Odwołać dzień zespołowy? Członkowie zespołu dostaną e-mail; ich rezerwacje zostaną.",
  en: "Cancel the team day? Team members will get an email; their reservations stay."
};

Deskly.confirmations["resolve-fault"] = {
  pl: "Oznaczyć usterkę jako naprawioną? Zgłoszenie zniknie z listy, a stanowisko wróci do rezerwacji, jeśli nie ma innych otwartych zgłoszeń.",
  en: "Mark the fault as fixed? The report leaves the list and the desk becomes bookable again if it has no other open reports."
};

Deskly.confirmations["check-out"] = {
  pl: "Zwolnić stanowisko na resztę dnia? Ktoś inny będzie mógł je zarezerwować.",
  en: "Free the desk for the rest of the day? Someone else will be able to book it."
};

Deskly.confirmations["deactivate-user"] = {
  pl: "Wyłączyć konto? Ta osoba nie zaloguje się, a jej przyszłe rezerwacje zostaną zwolnione.",
  en: "Deactivate this account? The person will not be able to log in and their upcoming reservations will be released."
};

Deskly.confirmations["disable-two-factor"] = {
  pl: "Wyłączyć logowanie dwuetapowe? Do konta wystarczy wtedy samo hasło.",
  en: "Turn off two-step login? Your password alone will then be enough to sign in."
};

Deskly.confirmations["reset-two-factor"] = {
  pl: "Wyłączyć logowanie dwuetapowe tej osobie? Zrób to tylko, gdy potwierdzisz jej tożsamość.",
  en: "Turn off two-step login for this person? Only do this after confirming who they are."
};

Deskly.confirmations["reset-layout"] = {
  pl: "Ułożyć wszystkie stanowiska tej strefy od nowa w siatce? Obecny układ zostanie utracony.",
  en: "Put all desks of this zone back into the automatic grid? The current layout will be lost."
};

/* Edytor układu: przeciąganie stanowisk po siatce, dwuklik obraca o 90°.
   Źródłem prawdy są pola tabeli – skrypt tylko je wypełnia i rysuje plan. */
Deskly.ready(function () {
  "use strict";

  var svg = document.querySelector(".layout-editor svg");
  if (!svg) {
    return;
  }
  var form = svg.closest("form");
  var cell = Number(svg.dataset.cell);
  var dirty = false;
  window.addEventListener("beforeunload", function (event) {
    if (dirty) {
      event.preventDefault();
      event.returnValue = "";
    }
  });
  form.addEventListener("submit", function () {
    dirty = false;
  });
  var groups = Array.prototype.slice.call(svg.querySelectorAll("[data-desk-id]"));
  var MARGIN = 2;

  function field(group, name) {
    return form.elements[name + "-" + group.dataset.deskId];
  }

  function cellOf(group) {
    var x = field(group, "x").value;
    var y = field(group, "y").value;
    return x === "" || y === "" ? null : { x: Number(x), y: Number(y) };
  }

  function draw(group) {
    var at = cellOf(group);
    if (!at) {
      return;
    }
    var rect = group.querySelector("rect");
    var text = group.querySelector("text");
    var long = Math.max(rect.width.baseVal.value, rect.height.baseVal.value);
    var short = Math.min(rect.width.baseVal.value, rect.height.baseVal.value);
    var rotated = field(group, "r").value === "90";
    var w = rotated ? short : long;
    var h = rotated ? long : short;
    var cx = at.x * cell + cell / 2;
    var cy = at.y * cell + cell / 2;
    rect.setAttribute("x", cx - w / 2);
    rect.setAttribute("y", cy - h / 2);
    rect.setAttribute("width", w);
    rect.setAttribute("height", h);
    text.setAttribute("x", cx);
    text.setAttribute("y", cy);
  }

  function fitCanvas() {
    var cols = 1;
    var rows = 1;
    groups.forEach(function (group) {
      var at = cellOf(group);
      if (at) {
        cols = Math.max(cols, at.x + 1);
        rows = Math.max(rows, at.y + 1);
      }
    });
    svg.setAttribute("viewBox", "0 0 " + (cols + MARGIN) * cell + " " + (rows + MARGIN) * cell);
  }

  function setCell(group, at) {
    field(group, "x").value = at.x;
    field(group, "y").value = at.y;
    group.classList.remove("is-auto");
    draw(group);
  }

  function svgPoint(event) {
    var point = svg.createSVGPoint();
    point.x = event.clientX;
    point.y = event.clientY;
    return point.matrixTransform(svg.getScreenCTM().inverse());
  }

  var drag = null;

  groups.forEach(function (group) {
    group.addEventListener("pointerdown", function (event) {
      event.preventDefault();
      drag = { group: group, start: svgPoint(event) };
      group.setPointerCapture(event.pointerId);
      group.classList.add("is-dragging");
    });

    group.addEventListener("pointermove", function (event) {
      if (!drag || drag.group !== group) {
        return;
      }
      var now = svgPoint(event);
      group.setAttribute("transform", "translate(" + (now.x - drag.start.x) + " " + (now.y - drag.start.y) + ")");
    });

    group.addEventListener("pointerup", function (event) {
      if (!drag || drag.group !== group) {
        return;
      }
      var now = svgPoint(event);
      var from = cellOf(group) || { x: 0, y: 0 };
      var rect = group.querySelector("rect");
      var centerX = Number(rect.getAttribute("x")) + rect.width.baseVal.value / 2 + now.x - drag.start.x;
      var centerY = Number(rect.getAttribute("y")) + rect.height.baseVal.value / 2 + now.y - drag.start.y;
      var to = { x: Math.max(0, Math.floor(centerX / cell)), y: Math.max(0, Math.floor(centerY / cell)) };
      group.removeAttribute("transform");
      group.classList.remove("is-dragging");
      drag = null;
      // Upuszczenie na zajętą kratkę zamienia stanowiska miejscami.
      groups.forEach(function (other) {
        var at = cellOf(other);
        if (other !== group && at && at.x === to.x && at.y === to.y) {
          setCell(other, from);
        }
      });
      setCell(group, to);
      fitCanvas();
      dirty = true;
    });

    group.addEventListener("dblclick", function () {
      var rotation = field(group, "r");
      rotation.value = rotation.value === "90" ? "0" : "90";
      draw(group);
      dirty = true;
    });
  });

  form.addEventListener("change", function (event) {
    var row = event.target.closest("tr[data-desk-id]");
    if (row) {
      dirty = true;
      draw(svg.querySelector('[data-desk-id="' + row.dataset.deskId + '"]'));
      fitCanvas();
    }
  });
});

Deskly.confirmations["object-to-profiling"] = {
  pl: "Wnieść sprzeciw? Twój profil zostanie od razu usunięty, a Twoje rezerwacje przestaną być używane do analiz. Sprzeciw możesz później wycofać.",
  en: "Object to profiling? Your profile will be deleted right away and your reservations will no longer be used for analysis. You can withdraw the objection later."
};


/* Przycisk „Kopiuj”: <button data-copy="#id"> kopiuje tekst wskazanego elementu. */
Deskly.ready(function () {
  "use strict";

  document.querySelectorAll("button[data-copy]").forEach(function (button) {
    var label = button.textContent;
    button.addEventListener("click", function () {
      var target = document.querySelector(button.dataset.copy);
      if (!target || !navigator.clipboard) {
        return;
      }
      var text = Array.prototype.map.call(target.querySelectorAll("li"), function (item) {
        return item.textContent.trim();
      }).join("\n") || target.textContent.trim();
      navigator.clipboard.writeText(text).then(function () {
        button.textContent = Deskly.text({ pl: "Skopiowano", en: "Copied" });
        window.setTimeout(function () {
          button.textContent = label;
        }, 2000);
      });
    });
  });
});
