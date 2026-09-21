# Analizy AI

Aplikacja `apps/insights` zawiera małe modele uczone na historii z bazy:
przewidywanie usterek stanowisk i ryzyko nieobecności (profilowanie
pracowników). Modele to kilkadziesiąt liczb policzonych w numpy – bez
zewnętrznych usług, bez GPU i bez wysyłania danych poza serwer.

## Przechowywanie modeli

`TrainedModel` trzyma ostatnią wersję każdego modelu: parametry (JSON), miary
jakości, liczbę przykładów i datę treningu. Jeden wiersz na rodzaj modelu –
ponowny trening nadpisuje poprzedni, więc web i worker Celery zawsze widzą tę
samą wersję. Brak wiersza oznacza „model jeszcze nie wytrenowany”, a widoki
muszą wtedy działać bez prognoz.

## Wzorce w danych demo

Jednorodnie losowe dane nie mają czego nauczyć, dlatego `seed_demo` ukrywa
w historii wzorce (`apps/core/demo_patterns.py`). Aplikacja ich nie zna –
modele muszą je odkryć same, a testy sprawdzają, czy to się udaje.

**Nawyki pracowników**

| Typ | Udział | Nieprzyjście bez odwołania | Chęć przychodzenia |
|---|---|---|---|
| solidni | 60% | ~3% | pełna |
| okazjonalni | 25% | ~12% | ~połowa |
| niesolidni | 15% | ~35% | prawie pełna |

Ryzyko nieobecności rośnie w poniedziałki (×1,3) i piątki (×1,6) oraz z każdym
dniem rezerwacji z wyprzedzeniem ponad dwa dni (+8%). Do tego część osób to
„ranne ptaszki” (przyjście do 8:30), a 70% trzyma się swojej strefy.

**Zużycie stanowisk**

15% stanowisk ma stary sprzęt i psuje się ok. 4 razy częściej. Ryzyko awarii
w dniu roboczym rośnie z liczbą użyć od ostatniej naprawy (dwukrotnie po 20
użyciach), a naprawa zeruje licznik. Usterki demo powstają z tej symulacji,
więc historia zgłoszeń niesie sygnał: biurko, które psuło się niedawno i jest
intensywnie używane, popsuje się prędzej.
