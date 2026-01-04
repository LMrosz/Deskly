"""Token anulowania wysyłany w przypomnieniach (analiza, punkt 4.3).

Ograniczenia z analizy kompromisów: token dotyczy jednej rezerwacji, pozwala
tylko ją anulować i działa tylko do terminu potwierdzenia (sprawdza to serwis
anulowania). Podpis Django uniemożliwia podrobienie tokenu.
"""

from django.core import signing

SALT = "deskly.reservations.cancel"


def make_cancel_token(reservation):
    return signing.dumps({"r": reservation.pk, "u": reservation.user_id}, salt=SALT)


def read_cancel_token(token):
    """Zwraca (id rezerwacji, id użytkownika) albo None dla złego tokenu."""
    try:
        data = signing.loads(token, salt=SALT)
    except signing.BadSignature:
        return None
    return data["r"], data["u"]
