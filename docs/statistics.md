# Statystyki biura

Strona `/reports/statistics/` dla zarządu i zarządcy biura. Dla wybranego okresu
(tylko zamknięte dni robocze):

- podsumowanie: liczba stanowisk, średnio używanych dziennie, dzień szczytowy
  i wolne stanowiska nawet w szczycie – podstawa decyzji, czy biuro jest za duże,
- średnie wykorzystanie w poszczególne dni tygodnia,
- dzień po dniu: zarezerwowane, używane (check-in) i zajętość w procentach.

**Używane** stanowisko to takie, przy którym ktoś potwierdził obecność;
sama rezerwacja nie wystarcza.

## Eksport CSV

`/reports/statistics.csv?start=RRRR-MM-DD&end=RRRR-MM-DD` – kolumny: dzień,
zarezerwowane, używane, zajętość. Separator `;` i znacznik BOM, żeby plik
otwierał się poprawnie w polskim Excelu.
