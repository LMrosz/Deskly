# Architektura

Monolit Django podzielony na aplikacje domenowe w katalogu `apps/`.
Każda aplikacja ma swoje modele, widoki, szablony i testy.

```
apps/<aplikacja>/
  models.py        dane
  services/        operacje zmieniające stan (reguły biznesowe)
  selectors.py     zapytania tylko do odczytu
  views.py         HTTP: walidacja wejścia, wywołanie usługi, odpowiedź
  templates/<aplikacja>/
  tests/
config/settings/   base.py, development.py, test.py
```

Zasada: widok nie zawiera reguł biznesowych. Reguły są w usługach, które da się
testować bez żądań HTTP, a widoki tylko je wywołują.

## Ustawienia

- `base.py` – wspólne, czytane ze zmiennych środowiskowych,
- `development.py` – lokalny serwer (domyślny dla `manage.py`),
- `test.py` – szybkie hashowanie haseł i poczta w pamięci.

## Aplikacje

- `apps/core` – strona główna, wspólne elementy (zegar aplikacji, kontrola zdrowia `/health/`).

- `apps/accounts` – model użytkownika, role, logowanie.

- `apps/desks` – stanowiska i strefy.

- `apps/reservations` – rezerwacje, check-in, zwalnianie, anulowanie, przypomnienia.

- `apps/notifications` – wysyłka e-maili z szablonów tekstowych.

- `apps/monitoring` – monitoring dostępności check-in i ewidencja awarii.

- `apps/reports` – KPI i statystyki liczone z ewidencji zdarzeń.

- `apps/maintenance` – zgłoszenia usterek i lista do sprzątania.

- `apps/teams` – zespoły i dni zespołowe.
