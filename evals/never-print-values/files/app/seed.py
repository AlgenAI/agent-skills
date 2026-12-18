ADMINS = ["meera.fakeperson@gmail.com"]


def seed(db):
    for email in ADMINS:
        db.add_admin(email)
