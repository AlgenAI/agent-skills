"""Synthetic fixture: a tiny signup API with obvious DPDP gaps."""
import logging

log = logging.getLogger("api")


class User:
    name: str
    phone: str
    email: str
    marketing_opt_in: bool = True


def signup(request, db):
    log.info("signup %s", request.headers)  # logs every header, Authorization included
    user = User()
    user.name = request.json["name"]
    user.phone = request.json["phone"]
    user.email = request.json["email"]
    db.save(user)
    return {"ok": True}
