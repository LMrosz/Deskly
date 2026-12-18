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
Migracje bazy danych wykonują się automatycznie przy starcie kontenera `web`.

Usługi uruchamiane przez Docker Compose:

| Usługa | Rola |
|---|---|
| `web` | aplikacja Django |
| `db` | PostgreSQL |
| `redis` | kolejka zadań Celery |
| `worker` | wykonuje zadania w tle (zwalnianie rezerwacji, e-maile) |
| `beat` | harmonogram: co minutę zwalnianie rezerwacji, przypomnienia i sprawdzenie dostępności |
| `mailpit` | lokalna skrzynka do podglądu e-maili: http://localhost:8025 |

### Dane demonstracyjne

Do pustej bazy można wgrać biuro z historią rezerwacji, usterkami i zespołami,
żeby od razu zobaczyć KPI i statystyki:

```sh
docker compose exec web python manage.py seed_demo
```

Domyślnie: 80 stanowisk w 4 strefach, 120 pracowników, 150 dni historii i 7 dni
nadchodzących rezerwacji. Każdą liczbę można zmienić, np.
`seed_demo --desks 200 --users 300 --zones 6 --history-days 90 --seed 7`.

Konta demo (hasło `deskly-demo`, zmiana: `--password`):

| Login | Rola |
|---|---|
| `demo-admin` | administrator (panel `/admin/`) |
| `demo-zarzadca` | zarządca biura |
| `demo-zarzad` | zarząd |
| `demo-p001` … | pracownicy; pierwsza osoba z każdego zespołu jest kierownikiem |

Ewidencja zdarzeń jest niezmienna (RB-08), więc danych demo nie da się usunąć
z poziomu aplikacji. Żeby zacząć od pustej bazy: `docker compose down -v`.

### Języki (PL/EN)

Interfejs i e-maile są dostępne po polsku (domyślnie) i angielsku. Język
przełącza się w nawigacji; zalogowanemu zapamiętujemy wybór w profilu, więc
e-maile przychodzą w jego języku. Teksty w kodzie są po polsku, tłumaczenie
angielskie jest w `locale/en/LC_MESSAGES/django.po`.

Po dodaniu nowych tekstów (narzędzia gettext są w obrazie `web`):

```sh
docker compose exec web python manage.py makemessages -l en --no-obsolete -i ".venv" -i "*/tests/*"
# uzupełnij puste msgstr w locale/en/LC_MESSAGES/django.po
docker compose exec web python manage.py compilemessages -l en -i ".venv"
```

Plik `django.mo` jest w repozytorium, a test `apps/core/tests/test_catalog.py`
pilnuje, żeby żaden tekst nie został bez tłumaczenia.

Testy:

```sh
docker compose exec web python -m pytest
```

Technologie: Python 3.14, Django 5.2 LTS, PostgreSQL 17, Celery 5.7 z Redisem.

## Role

| Rola | Co może |
|---|---|
| pracownik | rezerwuje stanowiska, potwierdza obecność kodem QR, zgłasza usterki, widzi dni zespołowe |
| zarządca biura | obsługuje usterki (zlecenie naprawy, wyłączenie stanowiska), lista do sprzątania, kody QR, KPI i statystyki |
| kierownik zespołu | planuje dni zespołowe i sprawdza obecność zespołu (rolę daje prowadzenie zespołu w panelu admina) |
| zarząd | KPI oraz statystyki zajętości biura z eksportem CSV |

## Zarządzanie użytkownikami

Administrator (konto z uprawnieniem `is_staff`, np. `demo-admin`) ma w menu pozycję **Użytkownicy**:

- lista kont ze stronicowaniem, wyszukiwaniem po imieniu, nazwisku, loginie i e-mailu oraz filtrem roli i statusu,
- zakładanie konta z hasłem początkowym, rolą i językiem,
- zmiana danych i roli,
- ustawienie nowego hasła (np. gdy ktoś zapomniał swojego),
- wyłączenie i przywrócenie konta – wyłączenie zwalnia przyszłe aktywne rezerwacje tej osoby
  (wpis „dezaktywacja konta” w ewidencji zdarzeń, nie liczy się do KPI-1). Własnego konta wyłączyć nie można.

## Konto użytkownika

Po kliknięciu własnego imienia w menu każdy użytkownik widzi panel konta:

- **Przegląd** – najbliższa rezerwacja, liczba zaplanowanych i odsetek potwierdzonych obecności z ostatnich 30 dni,
- **Dane** – imię, nazwisko i e-mail (na niego idą przypomnienia),
- **Ustawienia** – język, motyw, włączanie/wyłączanie przypomnień e-mail oraz zwykła godzina przyjścia podpowiadana przy rezerwacji,
- **Hasło** – zmiana hasła.

## Struktura projektu

```
apps/                 aplikacje Django
  accounts/           użytkownicy, role, logowanie
  core/               strona główna i elementy wspólne
  desks/              stanowiska i kody QR
  maintenance/        zgłoszenia usterek, lista do sprzątania
  monitoring/         wykrywanie awarii usługi check-in (RB-09)
  notifications/      powiadomienia e-mail
  reports/            KPI i statystyki zajętości biura
  reservations/       rezerwacje, check-in, zwalnianie, ewidencja zdarzeń
  teams/              zespoły i dni zespołowe
  <app>/tests/        testy danej aplikacji
config/               konfiguracja projektu
  settings/           base, development, test
docker/web/           Dockerfile i skrypt startowy aplikacji
requirements/         zależności: base (produkcyjne), dev (testy, narzędzia)
locale/               tłumaczenia (angielski)
static/               style i pliki statyczne wspólne dla projektu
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
| `DESKLY_KPI_PEAK_WEEKDAYS` | `1,2,3` | dni szczytowe w raporcie KPI (0 = poniedziałek) |
| `DESKLY_KPI_UNUSED_TARGET_PERCENT` | `10` | cel KPI-1: najwyżej tyle % niewykorzystanych |
| `DESKLY_KPI_RECOVERED_TARGET_PERCENT` | `40` | cel KPI-3: co najmniej tyle % odzyskanych |
| `DESKLY_KPI_OPERATIONAL_DESK_TARGET_PERCENT` | `95` | cel zarządcy: rezerwacje na sprawnych stanowiskach |
| `DESKLY_KPI_TEAM_PRESENCE_THRESHOLD_PERCENT` | `75` | jaka część zespołu musi przyjść w dzień zespołowy |
| `DESKLY_KPI_TEAM_DAYS_TARGET_PERCENT` | `80` | cel: odsetek udanych dni zespołowych |
| `DESKLY_CHECK_IN_EARLIEST` | `07:00` | od której godziny działa check-in (RB-04) |
| `DESKLY_OUTAGE_GRACE_MINUTES` | `15` | przesunięcie terminu po awarii check-in (RB-09) |
| `DESKLY_CHECK_IN_HEALTH_URL` | `http://localhost:8000/health/` | adres sprawdzany przez monitoring |
| `DESKLY_EVENING_REMINDER_TIME` | `18:00` | godzina przypomnienia dnia poprzedniego (RB-07) |
| `DESKLY_MORNING_REMINDER_MINUTES` | `60` | ile minut przed przyjściem wysłać przypomnienie (RB-07) |
| `DESKLY_SITE_URL` | `http://localhost:8000` | publiczny adres aplikacji do linków w e-mailach |
| `DESKLY_DESKS_PAGE_SIZE` | `20` | stanowisk na stronę listy |
| `DESKLY_QR_PRINT_PAGE_SIZE` | `12` | kodów QR na arkusz do druku |
| `DESKLY_USERS_PAGE_SIZE` | `25` | kont na stronę listy użytkowników |
