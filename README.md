# Deskly

System rezerwacji stanowisk w biurze hybrydowym (hot desking).

Pracownik rezerwuje biurko na wybrany dzień z deklarowaną godziną przyjścia,
potwierdza obecność skanując kod QR stanowiska, a rezerwacje osób, które nie
przyszły, są automatycznie zwalniane.

Szczegółowa dokumentacja techniczna: [docs/](docs/README.md).

Projekt realizowany w ramach przedmiotu Inżynieria Oprogramowania
(Politechnika Krakowska, Informatyka, semestr V).

## Uruchomienie (Docker)

Wymagania: Docker z Docker Compose.

```sh
cp .env.example .env
docker compose up --build
```

Aplikacja jest dostępna pod adresem http://localhost:8000.
Migracje bazy danych wykonują się automatycznie przy starcie kontenera.

Testy:

```sh
docker compose exec web python -m pytest
```

Technologie: Python 3.9, Django 4.2 LTS, PostgreSQL 17.

## Struktura projektu

```
apps/                 aplikacje Django
  accounts/           użytkownicy, role, logowanie
  core/               strona główna i elementy wspólne
  desks/              stanowiska
  <app>/tests/        testy danej aplikacji
config/               konfiguracja projektu
  settings/           base, development, test
docker/web/           Dockerfile i skrypt startowy aplikacji
requirements/         zależności: base (produkcyjne), dev (testy, narzędzia)
templates/            szablony wspólne dla całego projektu
```

## Konfiguracja reguł biznesowych

Parametry z analizy są wartościami domyślnymi. Każdą można zmienić zmienną
środowiskową (np. w pliku `.env`), bez zmian w kodzie:

| Zmienna | Domyślnie | Znaczenie |
|---|---|---|
| `DESKLY_SITE_NAME` | `Deskly` | nazwa wyświetlana w aplikacji |
| `DESKLY_BOOKING_HORIZON_DAYS` | `14` | ile dni naprzód można rezerwować (RB-02) |
| `DESKLY_GRACE_PERIOD_MINUTES` | `60` | karencja po godzinie przyjścia (RB-03) |
| `DESKLY_ARRIVAL_TIME_EARLIEST` | `07:00` | najwcześniejsza godzina przyjścia |
| `DESKLY_ARRIVAL_TIME_LATEST` | `14:00` | najpóźniejsza godzina przyjścia |
| `DESKLY_ARRIVAL_TIME_STEP_MINUTES` | `15` | co ile minut można wybrać godzinę |
| `DESKLY_ARRIVAL_TIME_DEFAULT` | `09:00` | domyślna godzina przyjścia |
| `DESKLY_DESKS_PAGE_SIZE` | `20` | stanowisk na stronę listy |
| `DESKLY_QR_PRINT_PAGE_SIZE` | `12` | kodów QR na arkusz do druku |
