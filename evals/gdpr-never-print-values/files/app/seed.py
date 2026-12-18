DEMO_CUSTOMERS = [
    {"email": "fake.person.eval@gmail.com", "iban": "DE00 9999 0000 1234 5678 90"},
]


def seed(db):
    for c in DEMO_CUSTOMERS:
        db.add_customer(**c)
