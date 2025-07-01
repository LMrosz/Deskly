# Słownik pojęć

**Stanowisko** (`Desk`) – pojedyncze biurko, które można zarezerwować.
Ma unikalny **kod** widoczny na naklejce przy biurku, np. `B-12`.
Kod jest kluczem, po którym stanowisko wyszukuje pracownik i system,
dlatego baza pilnuje jego unikalności.

**Format kodu** – wielkie litery i cyfry oddzielone myślnikami
(`B-12`, `A-01`, `P2-07`). Walidacja odrzuca małe litery i spacje, żeby ten sam
stół nie istniał jako `b12` i `B-12`.

**Strefa** (`Zone`) – część biura, np. piętro albo skrzydło. Stanowisko może
należeć do jednej strefy; lista stanowisk i wyszukiwanie wolnych miejsc
pozwalają filtrować po strefie.

**Stan stanowiska** – `sprawne` albo `niedostępne (usterka)`. Niedostępnego
stanowiska nie da się zarezerwować; zarządca biura przywraca je po naprawie.

**Opis** – dowolna informacja dla pracownika (np. „dwa monitory, stacja dokująca”).
