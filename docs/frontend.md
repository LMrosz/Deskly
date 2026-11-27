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
odliczanie do terminu (`data-deadline` z datą ISO 8601) i kopiowanie do schowka
(`<button data-copy="#id">`, np. kody zapasowe).

Powtarzające się przyciski w wierszach („Zarezerwuj”, „Anuluj”) mają
`aria-label` z kodem stanowiska, żeby czytnik ekranu odróżniał je od siebie.

## Motyw jasny i ciemny

Kolory są zdefiniowane wyłącznie jako zmienne CSS na `:root`. Ciemny motyw
nadpisuje te same zmienne:

- `@media (prefers-color-scheme: dark)` z `:root:not([data-theme="light"])` –
  zgodnie z systemem, o ile użytkownik nie wybrał jasnego,
- `:root[data-theme="dark"]` – wybrany ręcznie.

Wybór zapisuje widok `core:set_theme` w ciasteczku `deskly_theme`
(`light`/`dark`/`system`), a szablon bazowy ustawia `data-theme` już po stronie
serwera – strona nie mruga przy wczytywaniu i działa bez JavaScriptu.
Nowe kolory dodajemy zawsze jako zmienną w obu motywach.
