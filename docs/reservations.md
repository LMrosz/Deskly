# Rezerwacje

Rezerwacja dotyczy jednego stanowiska na jeden dzień i ma deklarowaną
**godzinę przyjścia** (wybieraną co `DESKLY_ARRIVAL_TIME_STEP_MINUTES` minut
między `DESKLY_ARRIVAL_TIME_EARLIEST` a `DESKLY_ARRIVAL_TIME_LATEST`).

## Statusy

```
            check-in
aktywna ───────────────▶ potwierdzona
   │
   ├── anulowanie przed godziną przyjścia ─▶ anulowana w terminie
   ├── anulowanie po godzinie przyjścia ───▶ anulowana po terminie
   ├── brak check-in do terminu ───────────▶ zwolniona automatycznie
   └── usterka stanowiska ─────────────────▶ anulowana – usterka
```

Stanowisko zajmują tylko rezerwacje **aktywne** i **potwierdzone**
(`Reservation.HOLDING_STATUSES`). Pozostałe statusy są końcowe.

## Termin potwierdzenia

Termin potwierdzenia = godzina przyjścia + karencja
(`DESKLY_GRACE_PERIOD_MINUTES`, domyślnie 60 minut, RB-03).
Przykład: przyjście 9:30 → potwierdzić trzeba przed 10:30.

## Dwie osoby, jedno biurko

Reguły „jedno stanowisko – jedna rezerwacja dziennie” i „pracownik – jedna
rezerwacja dziennie” (RB-01) pilnuje baza danych, a nie tylko kod widoku:
częściowe ograniczenia unikalności obejmują wyłącznie statusy zajmujące
stanowisko. Gdy dwie osoby klikną „Zarezerwuj” w tej samej chwili, jedna
transakcja się powiedzie, a druga dostanie czytelny komunikat, że stanowisko
jest już zajęte. Uzasadnienie: [ADR 0001](adr/0001-database-constraints-against-double-booking.md).
