"""Scheduled work: cloud schedules and cron expressions, Celery beat, APScheduler, systemd
timers, crontab files, worker loops, storage lifecycle rules and HTTP-triggered job routes
(E2: which of them erase anything, and when?)."""

from __future__ import annotations

import re

from .base import Detector

# Scheduled jobs (E2).
SCHEDULE = re.compile(r"schedule_expression|ScheduleExpression|aws_scheduler_schedule|"
                      r"aws_cloudwatch_event_rule|beat_schedule|crontab\(|\.add_job\(|"
                      r"@scheduled_job|BackgroundScheduler|AsyncIOScheduler|node-cron|"
                      r"cron\.schedule\(|^\s*-\s*cron:\s|@Scheduled\(|@repeat_every|"
                      r"CronJob\b|kind:\s*CronJob|\"schedule\"\s*:\s*\"")
WORKER_LOOP = re.compile(r"^\s*while\s+(True|1|not\s+\w+(\.\w+)*(\.is_set\(\))?)\s*:|"
                         r"\bsetInterval\s*\(")
SLEEP_CALL = re.compile(r"\bsleep\s*\(|\bwait_for\s*\(|\.wait\s*\(")
LIFECYCLE_RULE = re.compile(r"aws_s3_bucket_lifecycle_configuration|LifecycleConfiguration|"
                            r"lifecycle_rule\s*\{|put_bucket_lifecycle|ExpirationInDays|"
                            r"addLifecycleRule|\bexpiration\s*\{|[\"']Expiration[\"']\s*:", re.I)
CRON_LINE = re.compile(r"^\s*(@(reboot|hourly|daily|weekly|monthly|yearly)|[\d*/,-]+\s+[\d*/,-]+"
                       r"\s+[\d*/,-]+\s+[\d*/,-]+\s+[\d*/,a-z-]+)\s+\S", re.I)
ON_CALENDAR = re.compile(r"^\s*(OnCalendar|OnUnitActiveSec|OnBootSec)\s*=\s*(\S[^\n]{0,60})")
# A route that runs a job when called: something must call it on a schedule (E2).
JOB_ROUTE = re.compile(r"/(api/)?(cron|jobs?|tasks?|cleanup|purge|retention|housekeeping|"
                       r"maintenance|scheduled?)(/|$)", re.I)


class Schedules(Detector):
    name = "schedules"

    def file(self, f, r: dict) -> None:
        rel, text, lines = f.rel, f.text, f.lines
        sleeps = bool(SLEEP_CALL.search(text))
        for i, line in enumerate(lines, 1):
            if SCHEDULE.search(line):
                r["scheduled_jobs"].append(f"{rel}:{i}")
            if sleeps and WORKER_LOOP.search(line):
                kind = "setInterval loop" if "setInterval" in line else "worker loop with a sleep"
                r["scheduled_jobs"].append(f"{rel}:{i} ({kind}: what does each pass do?)")
        if f.name.endswith(".timer"):
            cal = next((m.group(2).strip() for m in map(ON_CALENDAR.search, lines) if m), "")
            r["scheduled_jobs"].append(f"{rel} (systemd timer{': ' + cal if cal else ''})")
        if f.name == "crontab" or "/cron.d/" in "/" + rel:
            r["scheduled_jobs"] += [f"{rel}:{i} (crontab entry)" for i, x in enumerate(lines, 1)
                                    if CRON_LINE.search(x) and not x.lstrip().startswith("#")]
        lm = LIFECYCLE_RULE.search(text)
        if lm:
            r["scheduled_jobs"].append(
                f"{rel}:{f.line_of(lm.start())} (storage lifecycle rule: expiry counts from "
                f"upload or last change, not from the decision that ends the purpose)")

    def finish(self, out: dict, repo) -> None:
        out["scheduled_jobs"] += [
            f"{x} (HTTP-triggered job route: what calls it, and how often?)"
            for x in repo.routes if JOB_ROUTE.search(x.split(" ", 2)[-1])]
