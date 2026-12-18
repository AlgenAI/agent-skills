from dataclasses import dataclass


@dataclass
class Order:
    customer_name: str
    email: str
    phone: str
    shipping_address: str
    country: str
    currency: str


def price_for(country: str, inr_price: int) -> tuple[str, float]:
    if country in {"DE", "FR", "AT", "BE"}:
        return "EUR", round(inr_price / 90, 2)
    return "INR", float(inr_price)


def save(db, order: Order) -> None:
    db.insert("orders", order.__dict__)
