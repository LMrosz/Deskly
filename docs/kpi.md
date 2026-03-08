# Wskaźniki KPI

Strona `/reports/kpi/` dla zarządcy biura. Okres wybiera się w formularzu;
koniec okresu jest przycinany do wczoraj, bo dzisiejszy dzień jeszcze trwa.
Wszystkie liczby pochodzą z ewidencji zdarzeń.

**KPI-1 – niewykorzystane rezerwacje** (cel: najwyżej
`DESKLY_KPI_UNUSED_TARGET_PERCENT`, domyślnie 10%)

```
(zwolnione automatycznie + anulowane po godzinie przyjścia)
/ rezerwacje aktywne o godzinie przyjścia
```

Anulowanie w terminie nie jest niewykorzystaniem – stanowisko wróciło do puli.

**KPI-3 – odzyskana pojemność** (cel: co najmniej
`DESKLY_KPI_RECOVERED_TARGET_PERCENT`, domyślnie 40%)

```
zwolnione stanowiska, na których tego samego dnia ktoś inny zrobił check-in
/ wszystkie zwolnione stanowiska
```

Raport pokazuje trzy wiersze: wszystkie dni robocze, dni szczytowe
(`DESKLY_KPI_PEAK_WEEKDAYS`, 0 = poniedziałek) oraz osobno dni, w których
obowiązywało przesunięcie terminów po awarii – żeby awaria nie zafałszowała wyniku.

## Zarządca biura

- **Naprawy zlecone na czas** – zgłoszenia, dla których naprawę zlecono najpóźniej
  w następnym dniu roboczym po zgłoszeniu.
- **Rezerwacje na sprawnych stanowiskach** (cel: `DESKLY_KPI_OPERATIONAL_DESK_TARGET_PERCENT`,
  domyślnie 95%) – rezerwacje z potwierdzoną obecnością, przy których tego dnia nikt
  nie zgłosił usterki stanowiska.

## Kierownicy zespołów

**Dni zespołowe z obecnością** – odsetek dni zespołowych, w których obecność
potwierdziło co najmniej `DESKLY_KPI_TEAM_PRESENCE_THRESHOLD_PERCENT` (75%)
członków zespołu. Cel: `DESKLY_KPI_TEAM_DAYS_TARGET_PERCENT` (80%).
