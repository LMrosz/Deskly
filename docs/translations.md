# Tłumaczenia

Teksty źródłowe są po polsku, tłumaczenie angielskie jest w
`locale/en/LC_MESSAGES/django.po` (skompilowany `.mo` jest w repozytorium,
żeby obraz produkcyjny nie potrzebował gettext).

## Jak dodać tekst

1. W szablonie `{% translate "..." %}` / `{% blocktranslate %}`, w Pythonie
   `gettext` (`gettext_lazy` w modelach i formularzach).
2. `python manage.py makemessages -l en --no-location -i .venv`
   (w Dockerze: `docker compose exec web ...`).
3. Uzupełnić `msgstr` w `django.po`, usunąć znaczniki `fuzzy`.
4. `python manage.py compilemessages -l en`.

Test `apps/core/tests/test_catalog.py` nie przepuści pustego ani „fuzzy”
tłumaczenia.

## Wybór języka

Kolejność: ciasteczko `django_language` → `User.language` zalogowanego →
polski. Nagłówek `Accept-Language` przeglądarki jest celowo ignorowany –
o języku decyduje użytkownik, nie ustawienia systemu. E-maile idą w języku
odbiorcy.

Teksty w JavaScripcie nie przechodzą przez gettext – podaje się obie wersje
w `Deskly.text({pl: ..., en: ...})`.
