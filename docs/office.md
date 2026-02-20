# Obsługa biura

## Usterki

Pracownik zgłasza usterkę ze strony stanowiska albo ze strony po zeskanowaniu
kodu QR (`/maintenance/report/<kod>/`). Zarządcy biura dostają e-mail.

```
nowe ──zleć naprawę──▶ zlecono naprawę ──naprawione──▶ naprawione
```

Na liście otwartych zgłoszeń (`/maintenance/`) zarządca może:

- **zlecić naprawę** – zapisuje czas zlecenia (KPI napraw na czas),
- **wyłączyć stanowisko** – stanowisko staje się niedostępne, a jego aktywne
  rezerwacje od dziś są anulowane ze statusem „anulowana – usterka”
  (nie liczą się do KPI-1); właściciele dostają e-mail,
- **oznaczyć jako naprawione** – stanowisko wraca do puli, gdy nie ma już
  innych otwartych zgłoszeń.

Potwierdzone dzisiejsze rezerwacje nie są anulowane – ta osoba już siedzi przy biurku.

## Lista do sprzątania

`/maintenance/cleaning/` pokazuje stanowiska, przy których danego dnia ktoś
potwierdził obecność – tylko te trzeba sprzątać i dezynfekować. Domyślnie dzień
bieżący; listę można wydrukować albo odhaczać na telefonie (stan odhaczenia
zostaje tylko w tej przeglądarce).
