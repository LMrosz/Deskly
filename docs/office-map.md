# Plan biura

Plan pokazuje jedną strefę naraz jako rysunek SVG generowany po stronie serwera –
działa bez JavaScriptu, skaluje się do szerokości ekranu i nie wymaga żadnej
biblioteki do rysowania.

## Współrzędne stanowisk

Stanowisko ma pola `map_x`, `map_y` (kratka siatki, liczona od 0) i
`map_rotation` (0° lub 90°). Kratka ma 80 jednostek SVG, blat 64 × 40.

`apps/desks/layout.py` buduje plan strefy (`build_plan`):

- stanowiska ze współrzędnymi stoją tam, gdzie ustawił je zarządca,
- pozostałe są dokładane siatką o szerokości `DESKLY_MAP_GRID_COLUMNS`
  pod ułożonymi (z jednym pustym wierszem odstępu),
- drugie stanowisko w zajętej już kratce też trafia do siatki – plan nigdy nie
  rysuje dwóch blatów jeden na drugim.

Dzięki temu nowe biuro ma czytelny plan od pierwszego dnia, a układ można
dopracować później. Strefa bez stanowisk ze współrzędnymi to po prostu siatka.

## Plan dla pracownika

`/reservations/map/?date=…&zone=…` – zakładka obok listy wolnych stanowisk.
Kolor stanowiska zależy od stanu w wybranym dniu:

| Stan | Znaczenie |
|---|---|
| wolne | sprawne, bez aktywnej ani potwierdzonej rezerwacji – można kliknąć |
| Twoja rezerwacja | oglądający ma tu rezerwację |
| ktoś z Twojego zespołu | podpisane imieniem i inicjałem nazwiska |
| zajęte | zarezerwowane przez kogoś spoza zespołów oglądającego |
| niedostępne | zgłoszona usterka |

Kliknięcie wolnego stanowiska dodaje `desk=KOD` do adresu i pokazuje pod planem
formularz rezerwacji – ten sam, który obsługuje lista (`reservations:create`).

**Prywatność:** nazwiska na planie widzi się tylko dla osób z tych samych
zespołów (członkowie i kierownicy). Pozostałe rezerwacje są anonimowe –
plan nie może służyć do sprawdzania, kto i kiedy bywa w biurze.

## Edytor układu

`/desks/layout/` – tylko zarządca biura i administrator.

- Bez JavaScriptu: tabela z kolumną, wierszem i obrotem każdego stanowiska.
  Puste kolumna i wiersz = „ułóż automatycznie”.
- Z JavaScriptem: przeciąganie blatów po siatce (zdarzenia `pointer*`, działa
  też na ekranie dotykowym), upuszczenie na zajętą kratkę zamienia stanowiska
  miejscami, dwuklik obraca o 90°. Skrypt tylko wypełnia pola tabeli – zapis
  przechodzi przez tę samą walidację co wersja bez JS.
- Niezapisane zmiany: przeglądarka pyta przed opuszczeniem strony (także przy
  zmianie strefy). „Zapisz układ” jest pod planem i pod tabelą.
- Do edytora prowadzą odnośniki z planu biura, listy stanowisk i strony stanowiska.
- Formularz odrzuca dwa stanowiska w jednej kratce i kolumnę bez wiersza.
- „Ułóż automatycznie od nowa” czyści współrzędne całej strefy.

Dane demo (`seed_demo`) układają stanowiska w wyspy po cztery, co drugi rząd
wysp obrócony.
