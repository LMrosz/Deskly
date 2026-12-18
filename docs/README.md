# Dokumentacja

Opis działania i budowy aplikacji. Instrukcja uruchomienia jest w [README](../README.md).

- [Architektura](architecture.md)
- [Słownik pojęć](domain.md)
- [Wymagania a kod](requirements.md)
- [Konfiguracja](configuration.md)
- [Praca z kodem](development.md)
- [Konta i role](accounts.md)
- [Rezerwacje](reservations.md)
- [Plan biura](office-map.md)
- [Potwierdzenie obecności (check-in)](check-in.md)
- [Kody QR stanowisk](qr-codes.md)
- [Zadania w tle](background-jobs.md)
- [Powiadomienia e-mail](notifications.md)
- [Ewidencja zdarzeń](event-log.md)
- [Wskaźniki KPI](kpi.md)
- [Obsługa biura](office.md)
- [Zespoły i dni zespołowe](teams.md)
- [Statystyki biura](statistics.md)
- [Analizy AI](insights.md)
- [Interfejs](frontend.md)
- [Tłumaczenia](translations.md)

## Decyzje architektoniczne (ADR)

- [ADR 0001: Ograniczenia w bazie przeciw podwójnej rezerwacji](adr/0001-database-constraints-against-double-booking.md)
- [ADR 0002: Przesuwanie terminów po awarii check-in](adr/0002-postpone-deadlines-after-outage.md)
- [ADR 0003: Ewidencja zdarzeń tylko do dopisywania](adr/0003-append-only-event-log.md)
- [ADR 0004: Zwalnianie rezerwacji wyłączonych kont](adr/0004-release-reservations-of-deactivated-accounts.md)
- [ADR 0005: Profilowanie pracowników zgodnie z RODO](adr/0005-employee-profiling-under-gdpr.md)
- [ADR 0006: Python 3.14 i Django 5.2 LTS](adr/0006-python-3-14-and-django-5-2-lts.md)
