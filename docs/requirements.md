# Wymagania a kod

Mapa wymagań z analizy na moduły i testy akceptacyjne. Testy akceptacyjne
odtwarzają scenariusze z analizy z dokładnymi godzinami.

## WF-01 Rezerwacja stanowiska

| Reguła | Gdzie | Test |
|---|---|---|
| RB-01 jedna rezerwacja na stanowisko i na pracownika dziennie | ograniczenia w `Reservation.Meta`, `services/booking.py` | `test_exception_rb01_second_desk_same_day` |
| RB-02 horyzont rezerwacji | `rules.py`, `DESKLY_BOOKING_HORIZON_DAYS` | `test_boundary_rb02_horizon` |
| równoczesna rezerwacja | obsługa `IntegrityError` w `create_reservation` | `test_concurrent_booking_creates_exactly_one_reservation` |

Plik: `apps/reservations/tests/test_acceptance_wf01.py`.

## WF-02 Potwierdzenie obecności

| Reguła | Gdzie | Test |
|---|---|---|
| RB-03 termin = przyjście + karencja | `Reservation.confirmation_deadline` | `test_boundary_10_29_59_accepted`, `test_boundary_10_30_00_rejected` |
| RB-04 check-in od godziny otwarcia, tylko w dniu rezerwacji | `services/check_in.py` | `test_exception_wrong_day` |
| skan innego stanowiska | `move_and_check_in` | `test_exception_other_desk_b14` |

Plik: `apps/reservations/tests/test_acceptance_wf02.py`.

## WF-03 Automatyczne zwolnienie

| Reguła | Gdzie | Test |
|---|---|---|
| RB-05 zwolnienie do 1 minuty po terminie | `services/release.py`, zadanie Celery co minutę | `test_correct_scenario_release_by_10_01` |
| RB-09 awaria check-in przesuwa termin | `postpone_deadlines_after_outages`, `apps/monitoring` | `test_exception_outage_rb09` |

Plik: `apps/reservations/tests/test_acceptance_wf03.py`.

## WF-04 Anulowanie i przypomnienia

| Reguła | Gdzie | Test |
|---|---|---|
| RB-06 anulowanie w terminie / po terminie | `services/cancellation.py` | `test_exception_cancellation_and_kpi` |
| RB-07 przypomnienie wieczorne i poranne | `services/reminders.py` | `tests/test_reminders.py` |
| link anulowania bez logowania | `tokens.py` | `tests/test_cancel_by_token.py` |

## RB-08 Ewidencja zdarzeń

| Reguła | Gdzie | Test |
|---|---|---|
| każda zmiana statusu zapisana, bez możliwości edycji | `ReservationEvent`, wyzwalacz w migracji | `tests/test_events.py` |
| KPI liczone z ewidencji | `apps/reports/kpi.py` | `apps/reports/tests` |
