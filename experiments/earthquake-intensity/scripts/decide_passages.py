"""Ask Gemini Decision 1 about each (article, town) passage. Same API pattern as experiments/newspaper-drought.

Usage: python scripts/decide_passages.py probe N | run --max-usd X
Cache: results/raw/<QVERSION>/<pid>.json; usage log: results/usage.csv. Reads GEMINI_API_KEY from env or repo .env.
"""
import argparse, concurrent.futures as cf, csv, datetime as dt, json, os, sys, threading, time
import pandas as pd, requests

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
MODEL, URL, PRICE_PER_MTOK, QVERSION, WORKERS = "gemini-decision-1", "https://generativelanguage.googleapis.com/v1beta/decisions", 0.10, "q1", 6


def yn(instr, true=None, false=None):
    q = {"type": "noul", "instructions": instr}
    if true:
        q["criteria"] = {"true_description": true, "false_description": false}
    return q


# Modified Mercalli levels, paraphrased from Wood & Neumann (1931).
MMI = ["I: Not felt, or felt by almost no one.",
       "II: Felt only by a few people at rest, especially on upper floors; hanging objects may swing.",
       "III: Felt indoors by several people, like a passing truck; many did not recognize it as an earthquake.",
       "IV: Felt indoors by many and outdoors by few; windows, dishes and doors rattled; walls creaked; some sleepers woke.",
       "V: Felt by nearly everyone; many sleepers woke; some dishes or windows broke; small objects fell or overturned; clocks stopped.",
       "VI: Felt by all; many were frightened and ran outdoors; plaster fell or cracked; furniture moved; slight damage to chimneys.",
       "VII: Everyone ran outdoors; considerable damage to poorly built structures; many chimneys broken or fallen.",
       "VIII: Considerable damage to ordinary buildings, with partial collapse; chimneys, monuments and walls fell.",
       "IX: Great damage even to well-built buildings; buildings shifted off foundations; ground cracked.",
       "X: Most masonry and frame buildings destroyed; ground badly cracked; rails bent; landslides."]


def questions(r):
    t = f"{r.town}, {r.state}"
    return {
        "here_mainshock": yn(f"Does the passage describe how the earthquake of {r.event_date} was felt or what it did in {t}?",
                             f"The passage reports what people in {t} felt, saw, or suffered during the earthquake of {r.event_date}, including a report that it was not felt there.",
                             f"The passage only mentions {t} in passing, describes another place, another earthquake or a later aftershock, or is about something else."),
        "not_felt": yn(f"Does the passage say the earthquake was not felt in {t}?"),
        "mmi": {"type": "score", "instructions": f"What Modified Mercalli intensity do the effects described in {t} indicate?",
                "criteria": MMI},
        "felt_indoors_only": yn(f"Was the shaking in {t} noticed only by some people indoors or at rest?"),
        "woke_sleepers": yn(f"Did the earthquake wake people in {t}?"),
        "rattled": yn(f"Did windows, dishes, doors or furniture rattle in {t}?"),
        "swung": yn(f"Did hanging objects, lamps or chandeliers swing in {t}?"),
        "objects_fell": yn(f"Did small objects fall or overturn, or did clocks stop, in {t}?"),
        "broke_glass": yn(f"Were dishes, glassware or windows broken in {t}?"),
        "frightened": yn(f"Were people in {t} frightened, alarmed or panicked?"),
        "ran_out": yn(f"Did people in {t} run out of buildings into the street?"),
        "plaster": yn(f"Did plaster crack or fall in {t}?"),
        "walls_cracked": yn(f"Did walls or buildings crack in {t}?"),
        "chimneys": yn(f"Were chimneys damaged, cracked or knocked down in {t}?"),
        "collapse": yn(f"Did any buildings or walls collapse in {t}?"),
        "ground": yn(f"Did the ground crack, or did springs, wells or streams change, in {t}?"),
        "deaths_injuries": yn(f"Were people killed or injured by the earthquake in {t}?"),
        "long_duration": yn(f"Did the shaking in {t} last more than about ten seconds?"),
    }


def context(r):
    paper = str(r.paper).split("[")[0].split("(")[0].strip()
    return (f"This passage is from a newspaper ({paper}, {r.paper_state}) published on {r.date}, after the earthquake of "
            f"{r.event_date}. It is an excerpt cut from a longer page, so it may begin or end mid-sentence, and the text "
            f"comes from optical character recognition and may contain errors. The questions concern the town of "
            f"{r.town}, {r.state}.\n\nHeadline: {r.headline if isinstance(r.headline, str) else ''}\n\nPassage:\n{r.passage}\n")


def key():
    k = os.environ.get("GEMINI_API_KEY")
    if not k and os.path.exists(f"{REPO}/.env"):
        for line in open(f"{REPO}/.env"):
            if line.startswith("GEMINI_API_KEY="):
                k = line.strip().split("=", 1)[1]
    if not k:
        sys.exit("GEMINI_API_KEY is not set")
    return k


def call(r):
    body = {"model": MODEL, "input": [{"type": "text", "text": context(r)}], "questions": questions(r)}
    resp = None
    t0 = time.time()
    for attempt in range(6):
        t0 = time.time()
        try:
            resp = requests.post(URL, json=body, headers={"x-goog-api-key": key()}, timeout=120)
        except requests.RequestException:
            time.sleep(min(60, 5 * 2 ** attempt)); continue
        if resp.status_code == 429 or resp.status_code >= 500:
            time.sleep(min(60, 5 * 2 ** attempt)); continue
        break
    if resp is None or resp.status_code != 200:
        return None, {"status": getattr(resp, "status_code", "network"), "error": getattr(resp, "text", "")[:500]}, time.time() - t0
    return resp.json(), None, time.time() - t0


def log_usage(pid, resp, err, lat):
    u = (resp or {}).get("usage", {})
    row = {"utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "run": QVERSION, "pid": pid,
           "input_tokens": u.get("total_input_tokens", ""),
           "usd_paid_tier": (u.get("total_input_tokens", 0) or 0) * PRICE_PER_MTOK / 1e6,
           "latency_s": round(lat, 3), "status": "ok" if resp else err.get("status")}
    new = not os.path.exists("results/usage.csv")
    with open("results/usage.csv", "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new: w.writeheader()
        w.writerow(row)
    return row


def run(df, max_usd):
    out = f"results/raw/{QVERSION}"
    os.makedirs(out, exist_ok=True)
    todo = [r for r in df.itertuples() if not os.path.exists(f"{out}/{r.pid}.json")]
    st = {"spent": 0.0, "done": 0}; lock = threading.Lock()

    def one(r):
        if st["spent"] > max_usd: return
        resp, err, lat = call(r)
        with lock:
            row = log_usage(r.pid, resp, err, lat)
            if resp:
                json.dump(resp, open(f"{out}/{r.pid}.json", "w"))
                st["spent"] += row["usd_paid_tier"]; st["done"] += 1
                if st["done"] % 500 == 0: print(f"{st['done']} calls, ${st['spent']:.3f}", flush=True)
            else:
                print("error", r.pid, err, flush=True)

    with cf.ThreadPoolExecutor(WORKERS) as ex:
        list(ex.map(one, todo))
    print(f"{QVERSION}: {st['done']} new calls, ${st['spent']:.4f}", "(cap reached)" if st["spent"] > max_usd else "")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("probe").add_argument("n", type=int)
    sub.add_parser("run").add_argument("--max-usd", type=float, default=1.0)
    a = ap.parse_args()
    df = pd.read_csv("data/passages.csv")
    if a.cmd == "probe":
        for r in df.sample(a.n, random_state=3).itertuples():
            resp, err, lat = call(r); row = log_usage(r.pid, resp, err, lat)
            print(f"--- {r.event} {r.town}, {r.state} label MMI {r.mmi}  tokens={row['input_tokens']} {err or ''}")
            print("   ", " ".join(r.passage[150:450].split()))
            if resp:
                A = resp["answers"]
                print(f"    here={A['here_mainshock']['noul']:.2f} not_felt={A['not_felt']['noul']:.2f} mmi={A['mmi']['score'] + 1:.2f}")
    else:
        run(df, a.max_usd)
