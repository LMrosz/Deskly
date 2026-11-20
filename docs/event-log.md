# Ewidencja zdarzeń

Każda zmiana statusu rezerwacji zapisuje wpis `ReservationEvent`:
rezerwacja, przyczyna, status przed i po, chwila zdarzenia.

| Przyczyna | Zmiana |
|---|---|
| `created` | utworzenie rezerwacji |
| `check_in` | aktywna → potwierdzona |
| `cancelled_by_user` | aktywna → anulowana w terminie / po terminie |
| `no_check_in` | aktywna → zwolniona automatycznie |
| `deadline_postponed` | przesunięcie terminu po awarii (status bez zmian) |
| `desk_swapped` | zmiana stanowiska w rezerwacji |
| `desk_fault` | aktywna → anulowana – usterka |
| `account_deactivated` | aktywna → anulowana w terminie, po wyłączeniu konta |
| `check_out` | potwierdzona → zakończona – stanowisko zwolnione |

Ewidencja jest tylko do dopisywania (RB-08): wyzwalacz w PostgreSQL odrzuca
`UPDATE` i `DELETE`, a panel administracyjny pokazuje ją tylko do odczytu.
Na tej ewidencji, a nie na bieżących statusach, liczone są KPI – dzięki temu
wyniki za przeszły okres nie zmieniają się, gdy ktoś później poprawi rezerwację.
Uzasadnienie: [ADR 0003](adr/0003-append-only-event-log.md).
