"""Billing for the sample app."""


def charge_card(card, amount):
    """Charge a payment card and return a receipt."""
    return {"card": card[-4:], "amount": amount, "status": "paid"}


def refund(receipt):
    """Refund a previous charge."""
    return {"refund_of": receipt["amount"]}
