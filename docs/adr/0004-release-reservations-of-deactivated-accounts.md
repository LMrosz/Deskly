# ADR 0004: Zwalnianie rezerwacji wyłączonych kont

**Status:** przyjęta

## Kontekst

Wyłączone konto nie może się zalogować, więc jego przyszłe rezerwacje i tak nie
zostałyby potwierdzone – zajmowałyby biurka do automatycznego zwolnienia
i psuły KPI-1.

## Decyzja

Wyłączenie konta przez administratora od razu anuluje jego aktywne rezerwacje
od dziś. Status: „anulowana w terminie” (nie liczy się jako niewykorzystana),
przyczyna w ewidencji: `account_deactivated`. Potwierdzone rezerwacje zostają.

## Konsekwencje

- stanowiska od razu wracają do puli,
- KPI-1 mierzy zachowanie pracowników, a nie decyzje administracyjne,
- przywrócenie konta nie przywraca rezerwacji – trzeba zarezerwować ponownie.
