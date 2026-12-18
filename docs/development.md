# Praca z kodem

## Testy

Testy są pisane w `pytest` z wtyczką `pytest-django`. Konfiguracja jest w
`pytest.ini` (moduł ustawień i wzorce nazw plików).

Najprościej w kontenerze (obraz `python:3.14-slim`, ten sam co na produkcji):

```
docker compose exec web python -m pytest
```

Lokalnie wystarczy Python 3.11 lub nowszy (tego wymaga numpy 2.3; samo
Django 5.2 LTS działa od 3.10):

```
python -m venv .venv
pip install -r requirements/dev.txt
pytest
```

Zasady:

- jeden plik testów na moduł lub widok, nazwy funkcji opisują zachowanie
  (`test_desk_list_shows_message_when_empty`), a nie implementację,
- test, który potrzebuje bazy, ma znacznik `@pytest.mark.django_db`
  albo korzysta z fikstury, która go ma,
- nowa funkcja trafia do repozytorium razem z testami – commit bez zielonych testów
  nie powinien powstać.

## Czas w testach

Reguły rezerwacji zależą od bieżącej godziny, dlatego kod nie woła bezpośrednio
`timezone.now()`, tylko `apps.core.clock.now()` / `clock.today()`.
W testach fikstura `set_now` podmienia zegar:

```python
def test_check_in_before_deadline(set_now):
    set_now(2026, 11, 17, 9, 47)   # wtorek 9:47 czasu warszawskiego
    ...
```

Dzięki temu scenariusze z analizy (np. skan o 10:29:59 i 10:30:00) da się
odtworzyć co do sekundy, a testy nie zależą od dnia, w którym są uruchamiane.

## Wiadomości e-mail lokalnie

W `docker compose` działa Mailpit – serwer SMTP, który niczego nie wysyła dalej,
tylko pokazuje przechwycone wiadomości w przeglądarce:

- SMTP dla aplikacji: `mailpit:1025` (ustawione w `.env.example`),
- podgląd skrzynki: <http://localhost:8025>.

Testy nie korzystają z Mailpita – Django podmienia wtedy backend poczty na
`locmem`, a treść sprawdza się w `django.core.mail.outbox`.
