import json
import urllib.request

from . import config
from .tracing import span


def suggest_reply(ticket, customer) -> str:
    prompt = (f"Customer {customer.name} <{customer.email}> wrote:\n{ticket.body}\n\n"
              "Suggest a polite reply.")
    with span("suggest_reply", capture=config.TRACE_CAPTURE_CONTENT, prompt=prompt):
        req = urllib.request.Request(
            f"{config.LLM_BASE_URL}/chat",
            data=json.dumps({"model": config.LLM_MODEL, "input": prompt}).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req) as resp:
            return json.load(resp)["output"]
