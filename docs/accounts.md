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
`/accounts/logout/` – tylko POST, więc obca strona nie wyloguje nikogo samym
linkiem). Strony z danymi biura wymagają zalogowania; gość jest przekierowywany
na formularz logowania, a zalogowany, który otworzy formularz logowania, od razu
trafia na stronę startową.

## Panel użytkownika

Kliknięcie własnego imienia w menu otwiera `/accounts/profile/` z zakładkami:

| Zakładka | Adres | Co robi |
|---|---|---|
| Przegląd | `profile/` | najbliższa rezerwacja, liczba zaplanowanych, odsetek potwierdzonych obecności z 30 dni |
| Dane | `profile/edit/` | imię, nazwisko, e-mail (wymagany – na niego idą powiadomienia) |
| Ustawienia | `profile/settings/` | język, motyw, przypomnienia e-mail, zwykła godzina przyjścia |
| Hasło | `profile/password/` | zmiana hasła; sesja zostaje zachowana |
| Bezpieczeństwo | `profile/security/` | logowanie dwuetapowe i kody zapasowe |
| Profil AI | `/insights/me/` | własny profil nawyków, klauzula RODO, sprzeciw – zob. [Analizy AI](insights.md) |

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
| `users/<id>/password/` | ustawienie nowego hasła innej osobie (własne konto przekierowuje do zmiany hasła w profilu, bez wylogowania) |
| `users/<id>/active/` | wyłączenie lub przywrócenie konta (POST) |
| `users/<id>/two-factor/reset/` | wyłączenie logowania dwuetapowego, gdy ktoś zgubił telefon i kody (POST) |

Wyłączone konto nie może się zalogować, a jego przyszłe aktywne rezerwacje są
zwalniane – szczegóły w [ADR 0004](adr/0004-release-reservations-of-deactivated-accounts.md).
Administrator nie może wyłączyć własnego konta, żeby nie odciąć się od systemu.

## Logowanie dwuetapowe

Drugi krok to 6-cyfrowy kod TOTP (RFC 6238) z dowolnej aplikacji
uwierzytelniającej – Google Authenticator, Microsoft Authenticator, Aegis itd.
Logika jest w `apps/accounts/two_factor.py` (biblioteka `pyotp`).

**Włączenie** (`profile/security/`): system losuje klucz, trzyma go w sesji do
czasu potwierdzenia i pokazuje go jako kod QR (`otpauth://`, wystawca =
`DESKLY_SITE_NAME`). Dopiero poprawny kod z aplikacji zapisuje `TwoFactorDevice`
i generuje 10 kodów zapasowych, pokazywanych tylko raz.

**Logowanie**: po poprawnym haśle użytkownik z włączonym 2FA *nie* jest jeszcze
zalogowany – w sesji zostaje tylko informacja, kto czeka na kod
(`login/verify/`). Kod jest akceptowany z tolerancją ±30 s na różnicę zegarów,
ale każdy krok czasowy działa tylko raz (`last_used_step`), więc podejrzanego
kodu nie da się użyć ponownie. Po 5 błędnych kodach trzeba znowu podać hasło.

**Kody zapasowe** mają postać `xxxx-xxxx`, w bazie leży tylko ich skrót SHA-256,
a każdy działa raz. Nowa lista (wymaga kodu z aplikacji) unieważnia poprzednią.

**Wyłączenie** wymaga hasła i kodu – sama otwarta sesja w cudzej przeglądarce nie
wystarczy. Gdy ktoś straci telefon i kody, administrator wyłącza mu 2FA na
stronie konta.

Domyślnie 2FA jest dobrowolne. `DESKLY_REQUIRE_2FA_FOR_STAFF=1` sprawia, że
administratorzy i role inne niż pracownik bez skonfigurowanej aplikacji trafiają
na stronę bezpieczeństwa (`RequireTwoFactorMiddleware`) i nie przejdą dalej,
dopóki jej nie włączą.
