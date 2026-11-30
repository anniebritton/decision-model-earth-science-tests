"""Ask Gemini Decision 1 questions about each sampled newspaper article.

Reads GEMINI_API_KEY from the environment or a .env file (this folder or the repository root). Never prints it.

Usage:
  python scripts/decide_articles.py probe ARTICLE_ID [ARTICLE_ID ...]
  python scripts/decide_articles.py run [--limit N] [--max-usd 1.0]

Responses are cached at results/raw/<run>/<article_id>.json; every call is logged to results/usage.csv.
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
QVERSION = "n1"
WORKERS = 6


def yn(instr, true=None, false=None):
    q = {"type": "noul", "instructions": instr}
    if true:
        q["criteria"] = {"true_description": true, "false_description": false}
    return q


QUESTIONS = {
    "local_dry": yn("Does the article describe dry or drought conditions in the newspaper's own state or local area "
                    "at the time of publication?",
                    "The article reports that the local area or state is currently dry, short of rain, or in drought.",
                    "The article does not report current local dryness; it is about other places, other times, wet "
                    "or normal conditions, or another subject."),
    "local_wet": yn("Does the article describe wet conditions, heavy rain, or flooding in the local area at the time?"),
    "recent_rain": yn("Does the article report recent rain or snow in the local area?"),
    "crop_damage": yn("Does the article say local crops are damaged, failing, or below normal because of dry weather "
                      "or heat?"),
    "crops_good": yn("Does the article say local crops or pastures are in good or excellent condition?"),
    "dust": yn("Does the article mention dust storms or blowing soil?"),
    "heat": yn("Does the article mention extreme or unusual heat?"),
    "feed_shortage": yn("Does the article mention a shortage of feed, hay, water, or pasture for livestock?"),
    "relief": yn("Does the article mention drought relief, government aid, or emergency programs for farmers?"),
    "insects": yn("Does the article mention grasshoppers, chinch bugs, or other insect outbreaks damaging crops?"),
    "water_low": yn("Does the article mention low rivers, lakes, sloughs, or wells?"),
    "elsewhere": yn("Is the drought or weather described mainly in another state or region rather than locally?"),
    "not_weather": yn("Is the article mainly about something other than weather, crops, or farm conditions, such as "
                      "markets, politics, or advertising?"),
    "severity": {"type": "score",
                 "instructions": "How dry are local conditions according to this article?",
                 "criteria": ["Severely wet", "Moderately wet", "Mildly wet", "Near normal or not stated",
                              "Mildly dry", "Moderately dry", "Severely dry"]},
}


def context(r):
    when = pd.Timestamp(r.date).strftime("%d %B %Y").lstrip("0")
    paper = str(r.newspaper).split("[")[0].split("(")[0].strip()
    return (f"This is an article from a {r.state} newspaper ({paper}) published on {when}. The text comes from optical "
            f"character recognition of a scanned page and may contain errors.\n\nHeadline: {r.headline or ''}\n\n"
            f"Article:\n{r.text}\n")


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
    body = {"model": MODEL, "input": [{"type": "text", "text": context(r)}], "questions": QUESTIONS}
    resp = None
    for attempt in range(6):
        t0 = time.time()
        try:
            resp = requests.post(URL, json=body, headers={"x-goog-api-key": key()}, timeout=120)
        except requests.RequestException:
            time.sleep(min(60, 5 * 2 ** attempt))
            continue
        if resp.status_code == 429 or resp.status_code >= 500:
            time.sleep(min(60, 5 * 2 ** attempt))
            continue
        break
    lat = time.time() - t0
    if resp is None or resp.status_code != 200:
        return None, {"status": getattr(resp, "status_code", "network"), "error": getattr(resp, "text", "")[:500]}, lat
    return resp.json(), None, lat


def log_usage(run, aid, resp, err, latency):
    os.makedirs("results", exist_ok=True)
    u = (resp or {}).get("usage", {})
    row = {"utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "run": run, "article": aid,
           "n_questions": len(QUESTIONS), "input_tokens": u.get("total_input_tokens", ""),
           "usd_paid_tier": (u.get("total_input_tokens", 0) or 0) * PRICE_PER_MTOK / 1e6,
           "latency_s": round(latency, 3), "status": "ok" if resp else err.get("status")}
    new = not os.path.exists("results/usage.csv")
    with open("results/usage.csv", "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)
    return row


def run(articles, max_usd):
    out = f"results/raw/{QVERSION}"
    os.makedirs(out, exist_ok=True)
    json.dump({"model": MODEL, "questions": QUESTIONS}, open(f"{out}/_protocol.json", "w"), indent=2)
    todo = [r for _, r in articles.iterrows() if not os.path.exists(f"{out}/{r.article_id}.json")]
    state = {"spent": 0.0, "done": 0}
    lock = threading.Lock()

    def one(r):
        if state["spent"] > max_usd:
            return
        resp, err, lat = call(r)
        with lock:
            row = log_usage(QVERSION, r.article_id, resp, err, lat)
            if resp:
                json.dump(resp, open(f"{out}/{r.article_id}.json", "w"))
                state["spent"] += row["usd_paid_tier"]
                state["done"] += 1
                if state["done"] % 500 == 0:
                    print(f"{state['done']} calls, ${state['spent']:.3f}", flush=True)
            else:
                print("error", r.article_id, err, flush=True)

    with cf.ThreadPoolExecutor(WORKERS) as ex:
        list(ex.map(one, todo))
    if state["spent"] > max_usd:
        print(f"stopped: spend cap ${max_usd} reached")
    print(f"{QVERSION}: {state['done']} new calls, ${state['spent']:.4f} at paid-tier prices")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    pp = sub.add_parser("probe")
    pp.add_argument("ids", nargs="+")
    pr = sub.add_parser("run")
    pr.add_argument("--limit", type=int, default=0)
    pr.add_argument("--max-usd", type=float, default=1.0)
    a = p.parse_args()
    s = pd.read_csv("data/sample.csv")
    if a.cmd == "probe":
        for i in a.ids:
            r = s[s.article_id == i].iloc[0]
            resp, err, lat = call(r)
            row = log_usage("probe", i, resp, err, lat)
            print(f"--- {i} PDSI {r.pdsi} tokens={row['input_tokens']} ${row['usd_paid_tier']:.5f} {err or ''}\n"
                  f"{r.text[:300]}")
            if resp:
                for k, v in resp["answers"].items():
                    print(f"  {k:15s} {v.get('noul', v.get('score')):.2f}")
    else:
        if a.limit:
            s = s.sample(a.limit, random_state=0)
        run(s, a.max_usd)
