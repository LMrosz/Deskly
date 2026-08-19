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

## Panel użytkownika

Kliknięcie własnego imienia w menu otwiera `/accounts/profile/` z zakładkami:

| Zakładka | Adres | Co robi |
|---|---|---|
| Przegląd | `profile/` | najbliższa rezerwacja, liczba zaplanowanych, odsetek potwierdzonych obecności z 30 dni |
| Dane | `profile/edit/` | imię, nazwisko, e-mail (wymagany – na niego idą powiadomienia) |
| Ustawienia | `profile/settings/` | język, motyw, przypomnienia e-mail, zwykła godzina przyjścia |
| Hasło | `profile/password/` | zmiana hasła; sesja zostaje zachowana |

Ustawienia zapisują się na koncie (`language`, `email_reminders`,
`preferred_arrival_time`), a język i motyw dodatkowo w ciasteczkach, żeby od razu
obowiązywały w przeglądarce. Zwykła godzina przyjścia musi być jedną z godzin
dozwolonych przy rezerwacji – inaczej formularz rezerwacji podpowiada wartość domyślną.

## Zarządzanie użytkownikami

Konta zakłada i zmienia administrator, czyli osoba z flagą `is_staff`
(dekorator `admin_required`). Zarządca biura nie ma tego uprawnienia – rola
w biurze i uprawnienia administracyjne to osobne rzeczy.

| Adres | Działanie |
|---|---|
| `users/` | lista ze stronicowaniem (`DESKLY_USERS_PAGE_SIZE`), wyszukiwanie po imieniu, nazwisku, loginie i e-mailu, filtr roli i statusu |
| `users/new/` | nowe konto z hasłem początkowym, rolą i językiem |
| `users/<id>/` | zmiana danych i roli |
| `users/<id>/password/` | ustawienie nowego hasła |
| `users/<id>/active/` | wyłączenie lub przywrócenie konta (POST) |

Wyłączone konto nie może się zalogować, a jego przyszłe aktywne rezerwacje są
zwalniane – szczegóły w [ADR 0004](adr/0004-release-reservations-of-deactivated-accounts.md).
Administrator nie może wyłączyć własnego konta, żeby nie odciąć się od systemu.
