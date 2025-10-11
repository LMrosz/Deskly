# ADR 0001: Ograniczenia w bazie przeciw podwójnej rezerwacji

**Status:** przyjęta

## Kontekst

Reguła RB-01 mówi, że stanowisko może mieć jedną rezerwację dziennie, a pracownik
jedną rezerwację dziennie. Sprawdzenie „czy jest wolne” w kodzie widoku nie
wystarcza: dwa równoczesne żądania mogą oba zobaczyć wolne stanowisko.

## Decyzja

Regułę wymusza baza – dwa częściowe ograniczenia unikalności `(desk, date)` i
`(user, date)` z warunkiem `status IN ('active', 'confirmed')`. Kod usługi łapie
`IntegrityError` i zamienia go na zrozumiały komunikat.

## Konsekwencje

- poprawność nie zależy od tego, ile procesów obsługuje żądania,
- anulowane i zwolnione rezerwacje nie blokują stanowiska, bo nie spełniają warunku,
- warunek ograniczenia trzeba aktualizować, gdyby doszedł nowy status zajmujący stanowisko.
