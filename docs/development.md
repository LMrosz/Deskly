# Praca z kodem

## Testy

Testy są pisane w `pytest` z wtyczką `pytest-django`. Konfiguracja jest w
`pytest.ini` (moduł ustawień i wzorce nazw plików).

```
pip install -r requirements.txt
pytest
```

Zasady:

- jeden plik testów na moduł lub widok, nazwy funkcji opisują zachowanie
  (`test_desk_list_shows_message_when_empty`), a nie implementację,
- test, który potrzebuje bazy, ma znacznik `@pytest.mark.django_db`
  albo korzysta z fikstury, która go ma,
- nowa funkcja trafia do repozytorium razem z testami – commit bez zielonych testów
  nie powinien powstać.
