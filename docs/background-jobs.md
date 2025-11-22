# Zadania w tle

Zadania cykliczne wykonuje Celery z brokerem Redis. W `docker compose` działają
osobne kontenery `worker` (wykonuje zadania) i `beat` (planuje je).

| Zadanie | Co ile | Co robi |
|---|---|---|
| `release_overdue_reservations_task` | 1 min | zwalnia aktywne rezerwacje po terminie potwierdzenia (RB-05) |

To samo można uruchomić ręcznie: `python manage.py release_overdue_reservations`.
Zwolnione stanowisko od razu jest widoczne jako wolne, a właściciel rezerwacji
dostaje e-mail.

Zadania są bezpieczne przy równoległym uruchomieniu: wiersze do zmiany są
blokowane (`select_for_update(skip_locked=True)`), więc dwa procesy nie zwolnią
tej samej rezerwacji dwa razy.
