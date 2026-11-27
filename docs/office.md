# Obsługa biura

## Usterki

Pracownik zgłasza usterkę ze strony stanowiska albo ze strony po zeskanowaniu
kodu QR (`/maintenance/report/<kod>/`). Zarządcy biura dostają e-mail.

```
nowe ──zleć naprawę──▶ zlecono naprawę ──naprawione──▶ naprawione
```

Na liście otwartych zgłoszeń (`/maintenance/`) zarządca może:

- **oznaczyć naprawę jako zleconą** – zapisuje czas zlecenia (KPI napraw na
  czas); samo zlecenie wykonawcy odbywa się poza systemem,
- **wyłączyć stanowisko** – stanowisko staje się niedostępne, a jego aktywne
  rezerwacje od dziś są anulowane ze statusem „anulowana – usterka”
  (nie liczą się do KPI-1); właściciele dostają e-mail,
- **oznaczyć jako naprawione** (z potwierdzeniem) – stanowisko wraca do puli,
  gdy nie ma już innych otwartych zgłoszeń; komunikat mówi, czy stanowisko
  znów można rezerwować, czy zostały inne otwarte zgłoszenia,
- **przywrócić stanowisko** – stanowisko wraca do rezerwacji bez zamykania
  zgłoszeń (np. po pomyłce albo gdy usterka nie przeszkadza w pracy).

Przy zgłoszeniach wyłączonego stanowiska widać znacznik „stanowisko wyłączone”,
a pod listą – wszystkie wyłączone stanowiska z przyciskiem „Przywróć
stanowisko”. Ten sam przycisk ma zarządca na stronie stanowiska.

Potwierdzone dzisiejsze rezerwacje nie są anulowane – ta osoba już siedzi przy biurku.

## Lista do sprzątania

`/maintenance/cleaning/` pokazuje stanowiska, przy których danego dnia ktoś
potwierdził obecność – tylko te trzeba sprzątać i dezynfekować. Domyślnie dzień
bieżący; listę można wydrukować albo odhaczać na telefonie (stan odhaczenia
zostaje tylko w tej przeglądarce, osobno dla każdego dnia; „Wyczyść odhaczenia”
zaczyna od nowa).
