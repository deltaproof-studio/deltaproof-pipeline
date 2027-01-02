"""Free project routing. Ledger lives only in the encrypted single-writer queue."""

import datetime as dt
import time
from zoneinfo import ZoneInfo

import requests

HELIUM = "gemini-helium"
HYDROGEN = "gemini-4-hydrogen"
FLASH = "gemini-3.8-flash"
MEDIUM = "gemini-3.6-flash"
LITE = "gemini-3.5-flash-lite"
FAST = "gemini-3.1-flash-lite"
PREVIEW = "gemini-3-flash-preview"
BACKUP = "gemini-2.5-flash-lite"
# Measured availability on the free key matters more than model numbering.
WRITERS = (FAST, LITE, FAST, HELIUM, PREVIEW, FLASH, HYDROGEN, MEDIUM, BACKUP)
REVIEWERS = (FAST, PREVIEW, LITE, HELIUM, HYDROGEN, FLASH, MEDIUM, BACKUP)
# DeltaProof takes a fraction of each observed free-tier limit.
CAP = {
    PREVIEW: 4,
    HELIUM: 4,
    HYDROGEN: 4,
    FLASH: 4,
    MEDIUM: 4,
    LITE: 6,
    FAST: 8,
    BACKUP: 4,
}
PACIFIC = ZoneInfo("America/Los_Angeles")


class Router:
    def __init__(self, queue, call):
        self.queue = queue
        self.call = call
        self.offline = set()
        self.events = []
        queue.data["editor_events"] = self.events

    def reserve(self, model):
        if model not in CAP or model in self.offline:
            return False
        day = dt.datetime.now(PACIFIC).date().isoformat()
        usage = self.queue.data.setdefault("usage", {})
        if usage.get("day") != day:
            usage.clear()
            usage.update(day=day, counts={}, last={})
        counts = usage["counts"]
        if counts.get(model, 0) >= CAP[model] or sum(counts.values()) >= 18:
            return False
        wait = usage["last"].get(model, 0) + 16 - time.time()
        if wait > 0:
            time.sleep(min(wait, 16))
        counts[model] = counts.get(model, 0) + 1
        usage["last"][model] = time.time()
        self.queue.save()
        return True

    def request(self, model, prompt, role):
        if len(prompt.encode()) > 44000 or not self.reserve(model):
            return None
        event = {"model": model, "role": role}
        self.events.append(event)
        try:
            result = self.call(prompt, model)
            if not isinstance(result, dict):
                raise TypeError("Expected JSON object")
            event["status"] = "received"
            return result
        except requests.HTTPError as exc:
            event["status"] = exc.response.status_code
        except (
            ValueError,
            KeyError,
            TypeError,
            IndexError,
            requests.RequestException,
        ) as exc:
            event["status"] = type(exc).__name__
        finally:
            self.queue.save()
        self.offline.add(model)
        return None

    def check(self, writer, prompt):
        # Never waive editorial review due to an unavailable reviewer.
        for reviewer in REVIEWERS:
            if reviewer == writer:
                continue
            result = self.request(reviewer, prompt, "review")
            if result is not None and isinstance(result.get("pass"), bool):
                return result
        return None
