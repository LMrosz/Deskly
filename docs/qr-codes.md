# Kody QR stanowisk

Każde stanowisko ma losowy token (`qr_token`, UUID). Kod QR przy biurku zawiera
adres `/desks/scan/<token>/` – nie kod stanowiska, więc nie da się „zgadnąć”
adresu sąsiedniego biurka i potwierdzić obecności zdalnie.

## Wymiana kodu

Gdy naklejka zostanie skopiowana albo zniszczona, zarządca klika „Wygeneruj
nowy kod” na stronie kodu QR stanowiska (z potwierdzeniem) albo używa akcji
„wygeneruj nowy kod QR” w panelu administracyjnym (wiele stanowisk naraz).
Stary kod przestaje działać od razu.

## Druk

- `/desks/<kod>/qr/` – jeden kod do wydruku,
- `/desks/qr/` – arkusz wielu kodów, z filtrem strefy i stronicowaniem
  (`DESKLY_QR_PRINT_PAGE_SIZE` kodów na arkusz). „Pokaż do druku wszystkie”
  (`?all=1`) wyświetla całą wybraną strefę naraz – do jednego wydruku
  (najwyżej `DESKLY_QR_PRINT_MAX` kodów; dalsze trafiają na kolejne strony).
  Nad kodami widać, której strefy dotyczy wydruk.

Obie strony są dostępne dla zarządcy biura. Kod jest generowany jako SVG,
dzięki czemu wydruk jest ostry w każdym rozmiarze.
