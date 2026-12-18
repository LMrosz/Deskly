# ADR 0006: Python 3.14 i Django 5.2 LTS

## Kontekst

Projekt powstał na Pythonie 3.9 i Django 4.2 LTS – takie wersje obowiązywały
na kursie, dla którego go zaczęliśmy. Python 3.9 nie dostaje poprawek
bezpieczeństwa od października 2025, Django 4.2 – od kwietnia 2026, a nowsze
wersje numpy, psycopg i Celery nie wspierają już Pythona 3.9.

## Decyzja

- **Django 5.2 LTS**, a nie najnowsze 6.x. Wersja LTS ma poprawki
  bezpieczeństwa do kwietnia 2028; wersje pośrednie (6.0, 6.1) tylko przez
  kilkanaście miesięcy. Na następne LTS (6.2) przechodzimy, gdy wyjdzie
  i zbierze pierwsze poprawki.
- **Python 3.14** – najnowszy, który oficjalnie wspiera Django 5.2 i Celery
  5.7. Python 3.15 jest już wydany, ale Django 5.2 go nie obejmuje.
- **Przejście małymi krokami**, każdy z zielonymi testami: Python 3.12
  (ostatni wspólny dla Django 4.2 i 5.2) → Django 5.2 → pozostałe biblioteki
  → Python 3.14. Testy uruchamiamy z ostrzeżeniami o wycofaniu (`-W error`
  dla `DeprecationWarning`), więc kod nie korzysta z niczego, co zniknie
  w Django 6.0.
- **Zakresy wersji w `requirements/`** obejmują jedną główną wersję
  (np. `Django>=5.2,<6.0`) – poprawki wchodzą same, przejście na nową główną
  wersję to osobna, świadoma zmiana.
- Stare migracje zostają bez zmian – działają na nowym Django.

## Konsekwencje

Lokalne środowisko wymaga co najmniej Pythona 3.11. Przy przejściu na Django
6.2 trzeba będzie sprawdzić m.in. nowe API wysyłki e-maili i domyślny
schemat `https` w `forms.URLField`; w kodzie nie ma dziś miejsc, które by to
blokowały.
