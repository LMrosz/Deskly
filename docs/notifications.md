# Powiadomienia e-mail

Wiadomości są budowane z par szablonów tekstowych
`notifications/email/<nazwa>_subject.txt` i `<nazwa>_body.txt`
i wysyłane z adresu `DEFAULT_FROM_EMAIL`. Linki w treści prowadzą pod
`DESKLY_SITE_URL`.

| Wiadomość | Kiedy | Do kogo |
|---|---|---|
| `reservation_released` | rezerwacja zwolniona automatycznie | właściciel |
| `deadline_postponed` | termin przesunięty po awarii check-in | właściciel |
| `evening_reminder` | o `DESKLY_EVENING_REMINDER_TIME` dnia poprzedniego | właściciel |
| `morning_reminder` | `DESKLY_MORNING_REMINDER_MINUTES` przed przyjściem | właściciel |
| `fault_reported` | nowe zgłoszenie usterki | zarządcy biura |
| `desk_fault_cancelled` | rezerwacja anulowana z powodu usterki | właściciel |
| `team_day_planned` | kierownik zaplanował dzień zespołowy | członkowie zespołu |
| `team_day_cancelled` | kierownik odwołał dzień zespołowy | członkowie zespołu |

Przypomnienia zawierają podpisany link anulowania – działa bez logowania,
tylko dla tej jednej rezerwacji i tylko do jej terminu potwierdzenia.

Wysyłka odbywa się w zadaniu w tle i dopiero po zatwierdzeniu transakcji
(`transaction.on_commit`), więc e-mail nie wyjdzie dla zmiany, która się wycofała.

Każda wiadomość jest renderowana w języku odbiorcy (`User.language`),
niezależnie od języka osoby, której akcja ją wywołała. Kto wyłączy
przypomnienia w ustawieniach konta, nie dostaje wiadomości wieczornych ani porannych.
