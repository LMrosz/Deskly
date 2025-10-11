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
