#!/usr/bin/env python3
"""Summarize locally reported outcomes; use --card for an aggregate Markdown export."""
import argparse
import datetime as dt
import json
from collections import defaultdict
from statistics import median

if __package__:
    from . import build
else:
    import build


DEFINITIONS = {
    "Screened": "Distinct companies screened and saved in the local workspace.",
    "Skipped": "Distinct companies with a reported SKIP.",
    "Sent": "Reported first notes sent, including first notes to replacement contacts; excludes follow-ups.",
    "Human replies": "First-note threads with a confirmed human reply, excluding automatic replies and bounces.",
    "Calls": "Distinct contacted companies with a reported call that took place.",
    "Interviews/OAs": "Distinct contacted companies with a reported interview or online assessment (counted once if both).",
    "Offers": "Distinct contacted companies with a reported offer received.",
}


def outreach(companies):
    threads = []
    for index, company in enumerate(companies):
        thread = None
        by_send = {}
        for event_index, event in enumerate(events(company)):
            kind = event["kind"]
            if kind == "SENT":
                person = None
                if event.get("person") and not build.is_team_address(event.get("address")):
                    person = (index, event["person"])
                thread = {"first": event, "emails": 1, "person": person, "auto": False}
                by_send[event_index] = thread
                threads.append(thread)
            elif thread is not None:
                if kind == "FOLLOWUP":
                    thread["emails"] += 1
                elif kind in build.REPLIES:
                    target = by_send.get(event["send_index"]) if "send_index" in event else thread
                    if target is not None:
                        if kind == "REPLIED":
                            target.setdefault("reply_date", event.get("date"))
                        else:
                            target["auto"] = True
    return threads


def events(company):
    return company["ledger_events"] if "ledger_events" in company else build.legacy_events(company)


def elapsed(first, reply):
    try:
        days = (dt.date.fromisoformat(reply) - dt.date.fromisoformat(first)).days
    except (TypeError, ValueError):
        return None
    return days if days >= 0 else None


def rate(numerator, denominator):
    return numerator / denominator if denominator else None


def metrics(threads):
    people = {t["person"] for t in threads if t["person"] is not None}
    human = [t for t in threads if "reply_date" in t]
    replied = {t["person"] for t in human if t["person"] is not None}
    messages = sum(t["emails"] for t in threads)
    times = [days for t in human if (days := elapsed(t["first"].get("date"), t["reply_date"])) is not None]
    return {
        "emails_sent": messages,
        "people_contacted": len(people),
        "first_notes_without_person": sum(t["person"] is None for t in threads),
        "human_replies": len(human),
        "automatic_replies": sum(t["auto"] for t in threads),
        "people_who_replied": len(replied),
        "reply_rate_per_email": rate(len(human), messages),
        "reply_rate_per_person": rate(len(replied), len(people)),
        "time_to_human_reply_days": {"samples": len(times), "median": median(times) if times else None},
    }


def summarize(companies):
    threads = outreach(companies)
    groups = {}
    for key in ("signal", "proof_rung"):
        grouped = defaultdict(list)
        for thread in threads:
            grouped[str(thread["first"].get(key) or "unlabeled")].append(thread)
        groups[f"by_{key}"] = {label: metrics(group) for label, group in sorted(grouped.items())}
    kinds = [{event["kind"] for event in events(company)} for company in companies]
    funnel = dict(zip(DEFINITIONS, (
        len(companies),
        sum("SKIP" in recorded for recorded in kinds),
        len(threads),
        sum("reply_date" in t for t in threads),
        sum("CALL" in recorded for recorded in kinds),
        sum(bool({"INTERVIEW", "OA"} & recorded) for recorded in kinds),
        sum("OFFER" in recorded for recorded in kinds),
    )))
    return {"overall": metrics(threads), **groups, "funnel": funnel}


def funnel_card(funnel):
    return "\n".join([
        "# Internzero funnel",
        "",
        f"All retained local records as of {dt.date.today().isoformat()}. Counts reflect reported outcomes.",
        "Team inboxes count per email, not per person.",
        "",
        "| Term | Count | Definition |",
        "| --- | ---: | --- |",
        *(f"| {term} | {funnel[term]} | {definition} |" for term, definition in DEFINITIONS.items()),
    ])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--card", action="store_true", help="print the aggregate funnel card as Markdown")
    args = parser.parse_args()
    result = summarize(build.load())
    print(funnel_card(result["funnel"]) if args.card else json.dumps(result, indent=2))


if __name__ == "__main__":
    build.run(main)
