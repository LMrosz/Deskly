# ADR 0005: Profilowanie pracowników zgodnie z RODO

## Kontekst

Chcemy grupować pracowników według nawyków rezerwacyjnych i przewidywać, które
rezerwacje przepadną, żeby lepiej planować miejsca w biurze. To profilowanie
w rozumieniu art. 4 pkt 4 RODO: automatyczna ocena zachowania osoby na
podstawie jej danych.

## Decyzja

- **Podstawa prawna:** prawnie uzasadniony interes pracodawcy (art. 6 ust. 1
  lit. f RODO) – planowanie powierzchni biurowej. Zgoda (lit. a) odpada, bo
  w relacji pracowniczej trudno ją uznać za dobrowolną.
- **Bez decyzji wobec osoby (art. 22):** profil nie wpływa na prawo do
  rezerwacji, kolejność, ocenę pracownika ani żadne inne rozstrzygnięcie.
  Służy do zestawień zbiorczych i do informacji dla samej osoby.
- **Kto co widzi:** pracownik – tylko własny profil, z wyjaśnieniem.
  Zarządca biura i zarząd – wyłącznie zestawienia zbiorcze; grupy mniejsze
  niż `DESKLY_PROFILING_MIN_GROUP` osób są ukryte, żeby nie dało się
  wskazać konkretnej osoby. Nazwiska nigdy nie trafiają do tych widoków.
- **Prawo sprzeciwu (art. 21):** jeden przycisk na stronie profilu. Po
  sprzeciwie profil jest natychmiast usuwany, a dane osoby nie są używane
  ani do nauki modeli, ani do prognoz. Sprzeciw można wycofać.
- **Minimalizacja i retencja:** profil liczony jest tylko z historii
  rezerwacji z ostatnich `DESKLY_PROFILING_HISTORY_DAYS` dni, przeliczany
  co noc (stary jest nadpisywany) i usuwany po wyłączeniu konta.
- **Przejrzystość (art. 13):** klauzula informacyjna na stronie profilu;
  administratora i kontakt w sprawie danych ustawia się zmiennymi
  `DESKLY_DATA_CONTROLLER` i `DESKLY_PRIVACY_CONTACT`.
- **Wyłącznik:** `DESKLY_PROFILING_ENABLED=0` wyłącza profilowanie w całej
  instalacji i usuwa istniejące profile przy najbliższym treningu.

## Konsekwencje

Wdrażająca organizacja nadal musi przeprowadzić test równowagi interesów
i uzupełnić rejestr czynności przetwarzania – aplikacja dostarcza narzędzia,
ale nie zastępuje tych dokumentów. Prognozy zbiorcze są mniej dokładne,
gdy wiele osób wniesie sprzeciw – to akceptowalna cena.
