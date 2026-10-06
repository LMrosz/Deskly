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

15% stanowisk ma stary sprzęt i psuje się ok. 5 razy częściej. Ryzyko awarii
w dniu roboczym rośnie z liczbą użyć od ostatniej naprawy (dwukrotnie po 10
użyciach), a naprawa zeruje licznik. Usterki demo powstają z tej symulacji,
więc historia zgłoszeń niesie sygnał: biurko, które psuło się niedawno i jest
intensywnie używane, popsuje się prędzej.

## Przewidywanie usterek

Strona `/insights/faults/` (zarządca biura, link z listy usterek) pokazuje
sprawne stanowiska od najbardziej zagrożonych; pierwsze `k` (10% stanowisk)
jest oznaczone „do sprawdzenia”.

**Cechy** (`fault_features.py`) – liczone na koniec dnia, tylko z przeszłości:

| Cecha | Znaczenie |
|---|---|
| użycia od naprawy | potwierdzone obecności od ostatniego zgłoszenia usterki |
| użycia w 14 dni | intensywność ostatnich dni |
| usterki w 90 dni | jak często stanowisko się psuło |
| dni od usterki | 90, gdy usterki nie było |

**Etykieta:** czy stanowisko dostało zgłoszenie w ciągu `DESKLY_FAULT_HORIZON_DAYS`
dni. Jeden przykład to para (stanowisko, dzień roboczy).

**Model:** p = σ(a·Σwᵢzᵢ + c), gdzie zᵢ to cechy ustandaryzowane średnią
i odchyleniem z danych uczących.

1. Wagi `w` dobiera algorytm ewolucyjny (`evolution.py`): 60 osobników,
   80 pokoleń, elityzm, selekcja turniejowa, krzyżowanie przez mieszanie
   i mutacja gaussowska o malejącej sile. Funkcja celu to średnia z
   precision@k i precision@2k na dniach uczących – dokładnie to, czego
   potrzebuje zarządca („czy lista jest trafna”). Ta miara jest skokowa, więc
   gradient się do niej nie nadaje, a ewolucja – tak.
2. `a` i `c` dopasowuje skalowanie Platta (regresja logistyczna na wyniku), żeby
   liczby na stronie były prawdopodobieństwami.

**Ocena:** dni są dzielone w czasie – 70% najstarszych do nauki, 30%
najnowszych do sprawdzenia. Strona pokazuje precision@k na dniach, których
model nie widział, odsetek usterek wśród wszystkich i ich iloraz (lift).
Przy lift < 1,2 strona ostrzega, że lista jest niewiele lepsza od losowej.
Na danych demo (`seed_demo`, 150 dni) lift wynosi zwykle 1,3–2,5; nawet
„wyrocznia” znająca ukryte zużycie osiąga ok. 2–3, bo usterki są losowe.

**Wyjaśnienie:** wkład cechy to zᵢ·wᵢ. Główny powód przy stanowisku to cecha
o największym dodatnim wkładzie razem z kierunkiem (np. „dużo użyć od
ostatniej naprawy” albo „niedawno miało usterkę”). Wagi są pokazane na stronie.

**Trening:** co noc (`train-insight-models` w Celery Beat), komendą
`python manage.py train_insights` albo przyciskiem na stronie. Okno historii
zaczyna się najwcześniej w dniu pierwszej rezerwacji. Bez wystarczającej liczby
usterek (min. 5 przykładów) model nie powstaje, a strona o tym informuje.
