"""Ask Gemini Decision 1 questions about each drought condition report's text.

Three groups of questions per report, in one call:
* Impacts named in the text (scored against the reporter's own checkboxes)
* Observable descriptors of the situation (rain, heat, trend, comparisons with past droughts)
* Direct questions: severity on the reporter's 7-step scale, and whether the text describes conditions worse than
  the county's current U.S. Drought Monitor category (given in that question's instructions)

Reads GEMINI_API_KEY from the environment or a .env file (this folder or the repository root). Never prints it.

Usage:
  python scripts/decide_reports.py probe OBJECTID [OBJECTID ...]
  python scripts/decide_reports.py run [--limit N] [--max-usd 2.0]

Responses are cached at results/raw/<run>/<OBJECTID>.json; every call is logged to results/usage.csv.
"""
import argparse
import concurrent.futures as cf
import csv
import datetime as dt
import json
import os
import sys
import threading
import time

import pandas as pd
import requests

MODEL = "gemini-decision-1"
URL = "https://generativelanguage.googleapis.com/v1beta/decisions"
PRICE_PER_MTOK = 0.10
QVERSION = "r1"
WORKERS = 6
CATEGORY = {-1: "no drought", 0: "D0 (Abnormally Dry)", 1: "D1 (Moderate Drought)", 2: "D2 (Severe Drought)",
            3: "D3 (Extreme Drought)", 4: "D4 (Exceptional Drought)"}


def yn(instr, true=None, false=None):
    q = {"type": "noul", "instructions": instr}
    if true:
        q["criteria"] = {"true_description": true, "false_description": false}
    return q


IMPACT_QUESTIONS = {
    "sold_livestock": yn("Does the report say livestock were sold, culled, or the herd was reduced?"),
    "feeding_hay": yn("Does the report say livestock are being fed hay or supplemental feed early, or that hay had to "
                      "be bought?"),
    "hauling_water": yn("Does the report say water is being hauled or trucked, for livestock or people?"),
    "low_ponds_creeks": yn("Does the report say ponds, creeks, springs, rivers, or stock tanks are low or dry?"),
    "dry_well": yn("Does the report say a well is low or has gone dry?"),
    "reduced_yield": yn("Does the report say crop or hay yields are reduced or crops have failed?"),
    "burn_ban": yn("Does the report mention a burn ban or fireworks ban?"),
    "more_fires": yn("Does the report mention wildfires, grass fires, or fire damage that has occurred?"),
    "dead_trees": yn("Does the report say trees are dying or dead?"),
    "livestock_deaths": yn("Does the report say livestock or animals have died?"),
}

DESCRIPTOR_QUESTIONS = {
    "pasture_poor": yn("Does the report describe pasture or range grass that is brown, dormant, short, or gone?"),
    "crops_stressed": yn("Does the report describe crops that are wilting, stunted, curling, or stressed?"),
    "soil_cracked": yn("Does the report describe dry, hard, dusty, or cracked soil?"),
    "extreme_heat": yn("Does the report mention extreme or unusual heat?"),
    "no_rain_long": yn("Does the report say there has been little or no rain for weeks or months?"),
    "recent_rain": yn("Does the report mention recent rain, snow, or improving moisture?"),
    "worsening": yn("Does the report say conditions are getting worse or deteriorating quickly?"),
    "worst_ever": yn("Does the report say conditions are the worst the writer has seen, or compare them with a "
                     "historic drought year?"),
    "financial_stress": yn("Does the report describe financial losses, rising costs, or economic hardship?"),
    "wet_conditions": yn("Does the report describe wet, flooded, or excess-moisture conditions?"),
    "garden_lawn_only": yn("Is the report mainly about a home lawn, garden, or yard rather than farms, ranches, "
                           "forests, or water supplies?"),
}


def severity_q():
    return {"type": "score",
            "instructions": "How dry or wet are conditions according to this report?",
            "criteria": ["Severely wet", "Moderately wet", "Mildly wet", "Near normal", "Mildly dry",
                         "Moderately dry", "Severely dry"]}


def map_behind_q(category):
    return yn(f"The U.S. Drought Monitor rated this county as {CATEGORY[category]} for the week of this report. "
              "Does the report describe conditions more severe than that rating suggests?",
              "The impacts or conditions described point to a more severe drought than the stated rating.",
              "The conditions described are consistent with, or milder than, the stated rating.")


def questions(category):
    return {**IMPACT_QUESTIONS, **DESCRIPTOR_QUESTIONS, "severity": severity_q(), "map_behind": map_behind_q(category)}


def context(r):
    when = pd.Timestamp(r.date).strftime("%B %Y")
    return (f"This is a drought condition report submitted by a member of the public or an extension agent in "
            f"{r.county_label} County, {r.state}, in {when}.\n\nReport:\n{r.text}\n")


def key():
    k = os.environ.get("GEMINI_API_KEY")
    for env in (".env", "../../.env"):  # this experiment's folder, then the repository root
        if not k and os.path.exists(env):
            for line in open(env):
                if line.startswith("GEMINI_API_KEY="):
                    k = line.strip().split("=", 1)[1]
    if not k:
        sys.exit("GEMINI_API_KEY is not set")
    return k


def call(r):
    body = {"model": MODEL, "input": [{"type": "text", "text": context(r)}],
            "questions": questions(int(r.category_now))}
    r_ = None
    for attempt in range(6):
        t0 = time.time()
        try:
            r_ = requests.post(URL, json=body, headers={"x-goog-api-key": key()}, timeout=120)
        except requests.RequestException:
            time.sleep(min(60, 5 * 2 ** attempt))
            continue
        if r_.status_code == 429 or r_.status_code >= 500:
            time.sleep(min(60, 5 * 2 ** attempt))
            continue
        break
    lat = time.time() - t0
    if r_ is None or r_.status_code != 200:
        return None, {"status": getattr(r_, "status_code", "network"), "error": getattr(r_, "text", "")[:500]}, lat
    return r_.json(), None, lat


def log_usage(run, rid, resp, err, latency):
    os.makedirs("results", exist_ok=True)
    u = (resp or {}).get("usage", {})
    row = {"utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "run": run, "report": rid,
           "n_questions": len(IMPACT_QUESTIONS) + len(DESCRIPTOR_QUESTIONS) + 2,
           "input_tokens": u.get("total_input_tokens", ""),
           "usd_paid_tier": (u.get("total_input_tokens", 0) or 0) * PRICE_PER_MTOK / 1e6,
           "latency_s": round(latency, 3), "status": "ok" if resp else err.get("status")}
    new = not os.path.exists("results/usage.csv")
    with open("results/usage.csv", "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)
    return row


def run(reports, max_usd):
    name = QVERSION
    out = f"results/raw/{name}"
    os.makedirs(out, exist_ok=True)
    json.dump({"model": MODEL, "context_template": context.__doc__ or "see context()",
               "questions_example": questions(2)}, open(f"{out}/_protocol.json", "w"), indent=2)
    todo = [r for _, r in reports.iterrows() if not os.path.exists(f"{out}/{r.OBJECTID}.json")]
    state = {"spent": 0.0, "done": 0}
    lock = threading.Lock()

    def one(r):
        if state["spent"] > max_usd:
            return
        resp, err, lat = call(r)
        with lock:
            row = log_usage(name, r.OBJECTID, resp, err, lat)
            if resp:
                json.dump(resp, open(f"{out}/{r.OBJECTID}.json", "w"))
                state["spent"] += row["usd_paid_tier"]
                state["done"] += 1
                if state["done"] % 250 == 0:
                    print(f"{state['done']} calls, ${state['spent']:.3f}", flush=True)
            else:
                print("error", r.OBJECTID, err, flush=True)

    with cf.ThreadPoolExecutor(WORKERS) as ex:
        list(ex.map(one, todo))
    if state["spent"] > max_usd:
        print(f"stopped: spend cap ${max_usd} reached")
    print(f"{name}: {state['done']} new calls, ${state['spent']:.4f} at paid-tier prices")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    pp = sub.add_parser("probe")
    pp.add_argument("ids", nargs="+", type=int)
    pr = sub.add_parser("run")
    pr.add_argument("--limit", type=int, default=0)
    pr.add_argument("--max-usd", type=float, default=2.0)
    a = p.parse_args()
    s = pd.read_csv("data/sample.csv")
    if a.cmd == "probe":
        for i in a.ids:
            r = s[s.OBJECTID == i].iloc[0]
            resp, err, lat = call(r)
            row = log_usage("probe", i, resp, err, lat)
            print(f"--- {i} {r.dry_wet} {CATEGORY[int(r.category_now)]} worsened={r.y_worsened} "
                  f"tokens={row['input_tokens']} ${row['usd_paid_tier']:.5f} {err or ''}\n{r.text[:300]}")
            if resp:
                for k, v in resp["answers"].items():
                    print(f"  {k:20s} {v.get('noul', v.get('score', v.get('choice'))):.2f}")
    else:
        if a.limit:
            s = s.sample(a.limit, random_state=0)
        run(s, a.max_usd)
