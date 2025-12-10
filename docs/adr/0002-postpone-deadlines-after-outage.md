# ADR 0002: Przesuwanie terminów po awarii check-in

**Status:** przyjęta

## Kontekst

RB-09: pracownik nie może stracić rezerwacji, jeśli nie mógł jej potwierdzić,
bo usługa nie działała. Nie wiemy z góry, ile potrwa awaria.

## Decyzja

- awarie są ewidencjonowane jako przedziały czasu (`ServiceOutage`), otwierane
  i zamykane przez monitoring co minutę albo ręcznie,
- w czasie trwającej awarii zwalnianie jest wstrzymane,
- po zakończeniu awarii terminy, które w nią wpadły, są przesuwane na
  koniec awarii + N minut i zapisywane w ewidencji jako `deadline_postponed`.

## Konsekwencje

- pracownik dostaje e-mail z nowym terminem,
- dni z przesunięciem są raportowane w KPI osobno,
- fałszywy alarm monitoringu najwyżej opóźni zwolnienie o kilka minut – to
  bezpieczniejszy błąd niż odebranie komuś biurka.
