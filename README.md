# FlexDesk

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
