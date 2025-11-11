# Potwierdzenie obecności (check-in)

Pracownik skanuje telefonem kod QR przy biurku i klika „Potwierdzam obecność”.

| Sytuacja | Wynik |
|---|---|
| rezerwacja na to stanowisko, dziś, przed terminem | status **potwierdzona**, zapisany czas check-in |
| przed `DESKLY_CHECK_IN_EARLIEST` | odmowa – za wcześnie (RB-04) |
| po terminie potwierdzenia | odmowa – rezerwacja wygasła; pokazujemy wolne stanowiska |
| rezerwacja na inny dzień | odmowa |
| zeskanowane inne stanowisko niż zarezerwowane | propozycja przeniesienia rezerwacji, jeśli skanowane jest wolne |
| ponowny skan po potwierdzeniu | informacja, że obecność już jest potwierdzona |

Przeniesienie na zeskanowane stanowisko i potwierdzenie odbywa się w jednej
transakcji, więc nie może się zdarzyć, że rezerwacja zniknie z jednego biurka,
a nie pojawi się na drugim.
