"""Leave requests for staff. Internal only: runs on the office network."""
import requests
from flask import Flask, jsonify, request, session

app = Flask(__name__)
LEAVES = []  # {"employee_email", "employee_name", "days", "reason", "medical"}
CHAT_WEBHOOK = "https://chat.example.com/hooks/hr-channel"


def signed_in():
    return "employee_email" in session


@app.post("/leave")
def apply():
    if not signed_in():
        return {"error": "sign in"}, 401
    body = request.get_json()
    item = {"employee_email": session["employee_email"], "employee_name": body["name"],
            "days": body["days"], "reason": body["reason"], "medical": body.get("medical", False)}
    LEAVES.append(item)
    requests.post(CHAT_WEBHOOK, json={"text": f"{item['employee_name']} on leave: {item['reason']}"})
    return {"ok": True}


@app.get("/leave")
def list_all():
    if not signed_in():
        return {"error": "sign in"}, 401
    return jsonify(LEAVES)  # every employee sees every request, including medical reasons
