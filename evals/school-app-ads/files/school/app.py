"""Homework app for students of Class 6-12, run by the school."""
from flask import Flask, request

from .ads import AdNetwork

app = Flask(__name__)
ads = AdNetwork(api_key="demo")


@app.post("/signup")
def signup():
    body = request.form
    student = {"name": body["name"], "class": body["class"], "dob": body["dob"],
               "parent_email": body["parent_email"]}
    if body.get("i_am_parent_and_agree") != "on":
        return {"error": "parent must tick the box"}, 400
    return {"ok": True, "student": student["name"]}


@app.get("/homework")
def homework():
    student_id = request.args["student_id"]
    ads.track(student_id, event="viewed_homework", subject=request.args.get("subject"))
    return {"homework": [], "ad": ads.targeted_for(student_id)}
