# Interfejs

Interfejs to szablony Django renderowane po stronie serwera, jeden arkusz stylów
i – tam, gdzie pomaga – drobne skrypty. Bez frameworków front-endowych i bez
zewnętrznych bibliotek, więc nie ma kroku budowania.

- style: `static/css/deskly.css`, uporządkowane sekcjami (układ, nawigacja,
  komponenty, strony),
- najpierw style dla zwykłych elementów HTML (`button`, `table`, `form`),
  klasy tylko tam, gdzie element musi wyglądać inaczej niż zwykle,
- układ działa od szerokości telefonu (skan kodu QR odbywa się na telefonie),
- każda strona musi działać bez JavaScriptu – skrypty tylko ją usprawniają.

## JavaScript

Plik `static/js/app.js` jest ładowany z `defer` na każdej stronie.
Obiekt `Deskly` udostępnia:

- `Deskly.ready(fn)` – uruchomienie po wczytaniu strony,
- `Deskly.text({pl: "...", en: "..."})` – tekst w języku strony
  (atrybut `lang` elementu `<html>`).

Usprawnienia są dopisywane jako osobne bloki w `app.js`, np. zamykanie
komunikatów, blokada podwójnego wysłania formularza, menu na telefonie,
pytanie o potwierdzenie (`<form data-confirm="klucz">` + `Deskly.confirmations`)
i odliczanie do terminu (`data-deadline` z datą ISO 8601).
