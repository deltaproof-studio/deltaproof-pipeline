"""Daily read-only channel feedback. All output stays outside Git."""

import csv
import datetime as dt
import io
import itertools
import json
import re
from statistics import median
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

from analytics_auth import connect
from google.auth.transport.requests import AuthorizedSession
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from youtube_scheduler import SCHEDULER_DIR, connect_db

ROOT = SCHEDULER_DIR / "feedback"
BULK = "https://youtubereporting.googleapis.com/v1/jobs"
QUERY = "https://youtubeanalytics.googleapis.com/v2/reports"
PACIFIC = ZoneInfo("America/Los_Angeles")


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf8")
    tmp.replace(path)


def pages(session, url, key, **params):
    while True:
        response = session.get(url, params=params, timeout=25)
        response.raise_for_status()
        body = response.json()
        yield from body.get(key, [])
        if not body.get("nextPageToken"):
            break
        params["pageToken"] = body["nextPageToken"]


def aggregate(rows):
    totals = {}
    for row in rows:
        if not row.get("video_id"):
            continue
        n = int(row["video_thumbnail_impressions"])
        if n:
            pair = totals.setdefault(row["video_id"], [0, 0.0])
            pair[0] += n
            pair[1] += n * float(row["video_thumbnail_impressions_ctr"])
    return totals


def reach(session, start, end):
    job = next(
        j
        for j in pages(session, BULK, "jobs")
        if j["reportTypeId"] == "channel_reach_basic_a1" and not j.get("expireTime")
    )
    latest = {}
    for report in pages(
        session,
        BULK + "/" + job["id"] + "/reports",
        "reports",
        startTimeAtOrAfter=start + "T00:00:00Z",
    ):
        date = report["startTime"][:10]
        if start <= date <= end and report["createTime"] > latest.get(date, {}).get(
            "createTime", ""
        ):
            latest[date] = report
    totals = {}
    for date, report in latest.items():
        path = ROOT / "reach" / (date + ".json")
        cached = json.loads(path.read_text()) if path.exists() else {}
        if cached.get("id") != report["id"]:
            url = report["downloadUrl"]
            if (
                urlparse(url).scheme != "https"
                or urlparse(url).hostname != "youtubereporting.googleapis.com"
            ):
                raise ValueError("Unexpected report host")
            res = session.get(url, timeout=45)
            res.raise_for_status()
            rows = csv.DictReader(io.StringIO(res.content.decode("utf-8-sig")))
            cached = {"id": report["id"], "data": aggregate(rows)}
            save(path, cached)
        for vid, (n, weighted) in cached["data"].items():
            pair = totals.setdefault(vid, [0, 0.0])
            pair[0] += n
            pair[1] += weighted
    return {
        v: {"impressions": n, "ctr_api": w / n} for v, (n, w) in totals.items()
    }, sorted(latest)


def query(session, start, end, vid, metrics, dimension=None):
    args = {
        "ids": "channel==MINE",
        "startDate": start,
        "endDate": end,
        "filters": "video==" + vid,
        "metrics": metrics,
    }
    if dimension:
        args["dimensions"] = dimension
    res = session.get(QUERY, params=args, timeout=25)
    res.raise_for_status()
    data = res.json()
    keys = [h["name"] for h in data["columnHeaders"]]
    return [dict(zip(keys, row)) for row in data.get("rows", [])]


def seconds(duration):
    h, m, s = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", duration).groups("0")
    return int(h) * 3600 + int(m) * 60 + int(s)


def experiment(current, history):
    # Editorial guardrails, not industry benchmarks. Compare within format only.
    peers = [
        x for x in history if x["kind"] == current["kind"] and x["id"] != current["id"]
    ]

    def lower(field, count, minimum):
        def ready(x):
            return x.get(count, 0) >= minimum and x.get(field) is not None

        values = [x[field] for x in peers if ready(x)]
        return (
            ready(current)
            and len(values) >= 3
            and current[field] < median(values) * 0.8
        )

    if current["kind"] == "long" and lower("ctr_api", "impressions", 500):
        return "Test a concrete experiment in the next title and a complementary outcome in the thumbnail. Measure CTR."
    if lower("opening_ratio", "views", 100):
        return "Start the next opening with the surprising result before explaining the setup. Measure early retention."
    if lower("averageViewPercentage", "views", 100):
        return "Shorten the next explanation around the largest retention drop. Measure percentage viewed."
    if (
        current.get("views", 0) >= 100
        and current.get("us_views") is not None
        and current["us_views"] < current["views"] * 0.25
    ):
        return "Test a specific US example in the next opening. Track reported US views as a share of views."
    return "Keep the current approach and collect more comparable data."


def review(report, history):
    """Compare the latest release with earlier releases at the same age."""
    end = dt.date.fromisoformat(report["end"])
    for video in report["videos"]:
        video["next_test"] = (
            "Keep the current approach and collect more comparable data."
        )
    report["comparisons"] = {}
    for kind in ("long", "short"):
        group = [v for v in report["videos"] if v["kind"] == kind]
        if not group:
            continue
        current = group[0]
        age = (end - dt.date.fromisoformat(current["public_day"])).days
        peers = []
        for other in group[1:]:
            day = dt.date.fromisoformat(other["public_day"]) + dt.timedelta(days=age)
            if day == end:
                peers.append(other)
            else:
                archive = history / (day.isoformat() + ".json")
                if archive.exists():
                    past = json.loads(archive.read_text())
                    peers.extend(v for v in past["videos"] if v["id"] == other["id"])
        report["comparisons"][kind] = {"age_days": age, "prior_videos": len(peers)}
        current["next_test"] = experiment(current, peers)
        for metric in ("averageViewPercentage", "opening_ratio", "ctr_api", "views"):
            values = [v[metric] for v in peers if metric in v]
            if values and metric in current:
                report["comparisons"][kind][metric] = {
                    "current": current[metric],
                    "prior_median": median(values),
                    "samples": len(values),
                }


def uploads(session):
    base = "https://www.googleapis.com/youtube/v3/"
    res = session.get(
        base + "channels", params={"mine": "true", "part": "contentDetails"}, timeout=25
    )
    res.raise_for_status()
    playlist = res.json()["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    res = session.get(
        base + "playlistItems",
        params={
            "playlistId": playlist,
            "part": "contentDetails,status",
            "maxResults": 50,
        },
        timeout=25,
    )
    res.raise_for_status()
    return [
        (item["contentDetails"]["videoId"], None)
        for item in res.json()["items"]
        if item["status"]["privacyStatus"] == "public"
    ]


def format_for(item):
    if seconds(item["contentDetails"]["duration"]) > 180:
        return "long"
    stream = item["fileDetails"]["videoStreams"][0]
    return "short" if stream["heightPixels"] >= stream["widthPixels"] else "long"


def run(credentials=None):
    today = dt.datetime.now(PACIFIC).date()
    start, end = (today - dt.timedelta(days=27)).isoformat(), today.isoformat()
    report = {"start": start, "end": end, "errors": {}, "videos": []}

    def attempt(label, fn, default):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001 - redact Google errors and isolate report failures
            report["errors"][label] = [
                type(exc).__name__,
                getattr(getattr(exc, "response", None), "status_code", None),
            ]
            return default

    session = AuthorizedSession(credentials or connect())
    session.mount(
        "https://",
        HTTPAdapter(
            max_retries=Retry(
                total=2,
                backoff_factor=0.5,
                status_forcelist=[500, 502, 503, 504],
                allowed_methods=["GET"],
            )
        ),
    )
    bulk, report["reach_days"] = attempt(
        "reach", lambda: reach(session, start, end), ({}, [])
    )
    releases = (
        uploads(session)
        if credentials is not None
        else (
            connect_db()
            .execute("""SELECT youtube_video_id,asset_kind FROM releases
        WHERE status='published' AND youtube_video_id IS NOT NULL
        ORDER BY scheduled_utc DESC LIMIT 24""")
            .fetchall()
        )
    )
    if releases:
        resp = session.get(
            "https://www.googleapis.com/youtube/v3/videos",
            params={
                "part": "snippet,contentDetails,status,statistics,fileDetails",
                "id": ",".join(r[0] for r in releases),
            },
            timeout=25,
        )
        resp.raise_for_status()
        items = {
            v["id"]: v
            for v in resp.json()["items"]
            if v["status"]["privacyStatus"] == "public"
        }
        releases = sorted(
            (r for r in releases if r[0] in items),
            key=lambda r: items[r[0]]["snippet"]["publishedAt"],
            reverse=True,
        )[:24]
        for vid, kind in releases:
            if vid not in items:
                continue
            item = items[vid]
            kind = kind or format_for(item)
            video = dict(
                id=vid,
                kind=kind,
                public_day=dt.datetime.fromisoformat(item["snippet"]["publishedAt"])
                .astimezone(PACIFIC)
                .date()
                .isoformat(),
                lifetime_views=int(item["statistics"]["viewCount"]),
                **bulk.get(vid, {}),
            )
            report["videos"].append(video)

            def get(metrics, dim=None, vid=vid):
                return attempt(
                    vid + " " + (dim or "summary"),
                    lambda: query(session, start, end, vid, metrics, dim),
                    [],
                )

            summary = get(
                "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained,subscribersLost"
            )
            if summary and summary[0]["views"] > 0:
                video.update(summary[0])
            else:
                video["analytics_status"] = "No processed views in window"
                continue
            countries = get("views", "country")
            video["us_views"] = next(
                (c["views"] for c in countries if c["country"] == "US"), None
            )
            video["sources"] = get("views", "insightTrafficSourceType")
            curve = get("audienceWatchRatio", "elapsedVideoTimeRatio")
            if curve:
                length = seconds(item["contentDetails"]["duration"])
                point = 30 if kind == "long" else 3
                curve.sort(key=lambda p: p["elapsedVideoTimeRatio"])
                near = min(
                    curve,
                    key=lambda p: abs(p["elapsedVideoTimeRatio"] * length - point),
                )
                video["opening_ratio"] = near["audienceWatchRatio"]
                video["opening_seconds"] = round(
                    near["elapsedVideoTimeRatio"] * length, 1
                )
                video["curve"] = curve
                if len(curve) > 1:
                    _, pos = max(
                        (
                            a["audienceWatchRatio"] - b["audienceWatchRatio"],
                            b["elapsedVideoTimeRatio"],
                        )
                        for a, b in itertools.pairwise(curve)
                    )
                    video["largest_drop_seconds"] = round(pos * length, 1)
    review(report, ROOT / "history")
    save(ROOT / "history" / (end + ".json"), report)
    save(ROOT / "latest.json", report)
    if credentials is None:
        print(
            "DeltaProof feedback",
            end,
            len(report["videos"]),
            "videos",
            report["errors"],
        )
    return int(bool(report["errors"]))


if __name__ == "__main__":
    try:
        result = run()
    except Exception as exc:  # noqa: BLE001 - redact Google errors and isolate report failures
        print("Feedback unavailable", type(exc).__name__)
        result = 1
    raise SystemExit(result)
