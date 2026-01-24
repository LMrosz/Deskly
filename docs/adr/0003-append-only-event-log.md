# ADR 0003: Ewidencja zdarzeń tylko do dopisywania

**Status:** przyjęta

## Kontekst

KPI muszą dać się odtworzyć dla dowolnego okresu w przeszłości (RB-08),
a bieżący status rezerwacji mówi tylko, jak skończyła, nie kiedy i dlaczego.

## Decyzja

Każda zmiana statusu zapisuje wiersz `ReservationEvent`. Wyzwalacz w PostgreSQL
odrzuca `UPDATE` i `DELETE` na tej tabeli, a panel administracyjny nie pozwala jej
edytować. Wszystkie KPI liczone są z ewidencji.

## Konsekwencje

- raport za zamknięty okres zawsze daje ten sam wynik,
- błędu w danych nie poprawia się edycją, tylko nowym zdarzeniem,
- zmiany zbiorcze (np. zwolnienie wielu rezerwacji) dopisują zdarzenia zbiorczo
  (`record_events`), żeby nie spowalniać zadań w tle.
