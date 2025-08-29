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
