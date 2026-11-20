# Rezerwacje

Rezerwacja dotyczy jednego stanowiska na jeden dzień i ma deklarowaną
**godzinę przyjścia** (wybieraną co `DESKLY_ARRIVAL_TIME_STEP_MINUTES` minut
między `DESKLY_ARRIVAL_TIME_EARLIEST` a `DESKLY_ARRIVAL_TIME_LATEST`).

## Statusy

```
            check-in                     „Zwolnij stanowisko”
aktywna ───────────────▶ potwierdzona ─────────────────────▶ zakończona – stanowisko zwolnione
   │
   ├── anulowanie przed godziną przyjścia ─▶ anulowana w terminie
   ├── anulowanie po godzinie przyjścia ───▶ anulowana po terminie
   ├── brak check-in do terminu ───────────▶ zwolniona automatycznie
   └── usterka stanowiska ─────────────────▶ anulowana – usterka
```

Stanowisko zajmują tylko rezerwacje **aktywne** i **potwierdzone**
(`Reservation.HOLDING_STATUSES`). Pozostałe statusy są końcowe.

Kto skończył pracę wcześniej, klika w „Moje rezerwacje” **Zwolnij stanowisko**
(tylko dziś i tylko po check-in). Biurko od razu wraca do puli na resztę dnia.
Rezerwacja pozostaje wykorzystana (`Reservation.USED_STATUSES`) – nie wpływa
na KPI-1, profile ani prognozę usterek.

## Wybór dnia i godziny

Lista wolnych stanowisk i plan biura pokazują tylko godziny przyjścia, dla
których termin potwierdzenia jeszcze nie minął. Gdy na dziś nie zostało już
żadnej takiej godziny (np. wieczorem), obie strony domyślnie otwierają się na
jutro; wybranie dzisiejszej daty pokazuje komunikat z linkiem do następnego dnia.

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
