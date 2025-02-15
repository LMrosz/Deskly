# Konfiguracja

Ustawienia czytane są ze zmiennych środowiskowych. W Dockerze trafiają do
kontenera z pliku `.env` (wzór: `.env.example`), lokalnie można je ustawić w powłoce.

## Podstawowe

| Zmienna | Domyślnie | Znaczenie |
|---|---|---|
| `DJANGO_SECRET_KEY` | wartość tylko do developmentu | klucz podpisów sesji i tokenów – w produkcji **musi** być ustawiony |
| `DJANGO_DEBUG` | `1` | `0` wyłącza tryb debugowania |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | dozwolone nazwy hosta, oddzielone przecinkami |
