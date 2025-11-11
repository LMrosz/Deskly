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
