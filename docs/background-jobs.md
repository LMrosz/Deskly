# Zadania w tle

Zadania cykliczne wykonuje Celery z brokerem Redis. W `docker compose` działają
osobne kontenery `worker` (wykonuje zadania) i `beat` (planuje je).

| Zadanie | Co ile | Co robi |
|---|---|---|
| `release_overdue_reservations_task` | 1 min | zwalnia aktywne rezerwacje po terminie potwierdzenia (RB-05) |
| `probe_check_in_availability` | 1 min | sprawdza dostępność check-in i ewidencjonuje awarie (RB-09) |
| `send_due_reminders_task` | 1 min | wysyła przypomnienia wieczorne i poranne (RB-07) |

To samo można uruchomić ręcznie: `python manage.py release_overdue_reservations`.
Zwolnione stanowisko od razu jest widoczne jako wolne, a właściciel rezerwacji
dostaje e-mail.

Zadania są bezpieczne przy równoległym uruchomieniu: wiersze do zmiany są
blokowane (`select_for_update(skip_locked=True)`), więc dwa procesy nie zwolnią
tej samej rezerwacji dwa razy.

## Awaria check-in (RB-09)

Jeśli pracownik nie mógł potwierdzić obecności, bo usługa nie działała,
nie wolno mu odebrać stanowiska.

1. Zadanie `probe_check_in_availability` co minutę odpytuje adres
   `DESKLY_CHECK_IN_HEALTH_URL`. Pierwsza nieudana próba otwiera wpis awarii
   (`ServiceOutage`), pierwsza udana – zamyka go. Awarie można też wpisać ręcznie
   w panelu administracyjnym.
2. Dopóki awaria trwa, zwalnianie jest wstrzymane.
3. Po przywróceniu rezerwacje, których termin wypadł w czasie awarii lub do
   `DESKLY_OUTAGE_GRACE_MINUTES` po niej, dostają nowy termin: koniec awarii +
   `DESKLY_OUTAGE_GRACE_MINUTES`. Właściciele dostają e-mail z nowym terminem.

Szczegóły decyzji: [ADR 0002](adr/0002-postpone-deadlines-after-outage.md).

## Przypomnienia

Przypomnienie jest oznaczane jako wysłane w tej samej transakcji, w której
zostaje wybrane, dlatego każda rezerwacja dostaje najwyżej jedno przypomnienie
każdego rodzaju, nawet gdy zadanie uruchomi się dwa razy.
