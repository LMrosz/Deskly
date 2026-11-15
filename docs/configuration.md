# Konfiguracja

Ustawienia czytane są ze zmiennych środowiskowych. W Dockerze trafiają do
kontenera z pliku `.env` (wzór: `.env.example`), lokalnie można je ustawić w powłoce.

## Podstawowe

| Zmienna | Domyślnie | Znaczenie |
|---|---|---|
| `DJANGO_SECRET_KEY` | wartość tylko do developmentu | klucz podpisów sesji i tokenów – w produkcji **musi** być ustawiony |
| `DJANGO_DEBUG` | `1` | `0` wyłącza tryb debugowania |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | dozwolone nazwy hosta, oddzielone przecinkami |

## Baza danych

Bez zmiennej `POSTGRES_DB` aplikacja używa SQLite (wygodne do szybkich testów).
Gdy jest ustawiona, łączy się z PostgreSQL:

| Zmienna | Domyślnie |
|---|---|
| `POSTGRES_DB` | – (włącza PostgreSQL) |
| `POSTGRES_USER` | `postgres` |
| `POSTGRES_PASSWORD` | puste |
| `POSTGRES_HOST` | `localhost` (w Dockerze `db`) |
| `POSTGRES_PORT` | `5432` |

Docelową bazą jest PostgreSQL – część gwarancji (np. częściowe ograniczenia
unikalności, wyzwalacze) działa w pełni tylko na nim.

## Aplikacja

| Zmienna | Domyślnie | Znaczenie |
|---|---|---|
| `DESKLY_SITE_NAME` | `Deskly` | nazwa w nagłówku stron i w e-mailach |
| `DESKLY_DESKS_PAGE_SIZE` | `20` | stanowisk na stronę listy |
| `DESKLY_QR_PRINT_PAGE_SIZE` | `12` | kodów QR na jeden arkusz do druku |
| `DESKLY_QR_PRINT_MAX` | `400` | najwięcej kodów w widoku „Pokaż do druku wszystkie” |
| `DESKLY_USERS_PAGE_SIZE` | `25` | kont na stronę listy użytkowników |
| `DESKLY_FAULT_HORIZON_DAYS` | `14` | na ile dni do przodu prognozujemy usterki |
| `DESKLY_FAULT_HISTORY_DAYS` | `180` | z ilu ostatnich dni uczy się model usterek |
| `DESKLY_FAULT_TOP_SHARE` | `0.1` | jaka część stanowisk trafia na listę „do sprawdzenia” |
| `DESKLY_PROFILING_ENABLED` | `1` | `0` wyłącza profilowanie pracowników i usuwa istniejące profile |
| `DESKLY_PROFILING_HISTORY_DAYS` | `90` | z ilu dni rezerwacji powstaje profil i uczy się sieć |
| `DESKLY_PROFILING_MIN_GROUP` | `5` | mniejsze grupy są ukryte w zestawieniach zbiorczych |
| `DESKLY_DATA_CONTROLLER` | puste | administrator danych w klauzuli informacyjnej (np. nazwa firmy) |
| `DESKLY_PRIVACY_CONTACT` | puste | kontakt w sprawie danych osobowych (np. adres IOD) |
| `DESKLY_INSIGHTS_SEED` | `2026` | ziarno losowości treningu – ta sama baza daje ten sam model |
| `DESKLY_INSIGHTS_TRAINING_HOUR` | `3` | godzina nocnego treningu modeli |
| `DESKLY_MAP_GRID_COLUMNS` | `8` | szerokość automatycznej siatki na planie biura (stanowiska bez współrzędnych) |
| `DESKLY_REQUIRE_2FA_FOR_STAFF` | `0` | `1` wymusza logowanie dwuetapowe na administratorach i wszystkich rolach poza pracownikiem |

Żadne dane konkretnej firmy (liczba biurek, nazwy stref, godziny pracy) nie są
wpisane w kod – wszystko, co różni się między biurami, jest ustawieniem albo
danymi w bazie.
