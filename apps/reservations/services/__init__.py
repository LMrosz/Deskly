"""Operacje zmieniające rezerwacje. Widoki wołają tylko te funkcje."""

from .booking import create_reservation, swap_desk

__all__ = ["create_reservation", "swap_desk"]
