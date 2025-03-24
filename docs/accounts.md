# Konta i role

Projekt używa własnego modelu użytkownika `accounts.User` (rozszerzenie
`AbstractUser`) od pierwszej migracji – późniejsza zamiana modelu w Django
jest bardzo kłopotliwa, a pola specyficzne dla biura i tak były potrzebne.

## Role

Pole `role` przyjmuje jedną z wartości:

| Rola | Kod |
|---|---|
| pracownik | `employee` (domyślna) |
| zarządca biura | `office_manager` |

Kod sprawdza uprawnienia przez właściwości `user.is_employee`,
`user.is_office_manager` zamiast porównywać napisy w wielu miejscach.

## Logowanie

Logowanie i wylogowanie to standardowe widoki Django (`/accounts/login/`,
`/accounts/logout/` – tylko POST). Strony z danymi biura wymagają zalogowania;
gość jest przekierowywany na formularz logowania.
