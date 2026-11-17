"""Estimate what each test would cost, and how long it would take, with a general LLM instead of the decision model.

No paid calls are made. Decision-model figures are actual (from each test's results/usage.csv). LLM figures are
estimates:
* Input tokens: exact, from the free countTokens endpoint, for the real prompt (context, input, and all questions
  with a JSON answer format) on a sample of items from each test.
* Output tokens: the JSON answer, counted exactly the same way, plus an assumed allowance for thinking tokens
  (low and high scenarios below).
* Time: an assumed fixed overhead plus output tokens divided by an assumed output speed.

Usage (from the repository root): .venv/bin/python cost-comparison/scripts/estimate.py
Writes cost-comparison/results/estimates.csv, actual_spend.csv, and token_counts.csv.
"""
import base64
import importlib
import json
import os
import random
import sys
import time

import pandas as pd
import requests

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "cost-comparison", "results")
API = "https://generativelanguage.googleapis.com/v1beta/models"
N_SAMPLE = 15

# Paid-tier prices per million tokens, from https://ai.google.dev/gemini-api/docs/pricing (17 November 2026).
MODELS = {
    "gemini-decision-1": {"label": "Gemini Decision 1", "input": 0.10, "output": 0.0},
    "gemini-3.5-flash-lite": {"label": "Gemini 3.5 Flash-Lite", "input": 0.30, "output": 2.50},
    "gemini-3.8-flash": {"label": "Gemini 3.8 Flash", "input": 1.50, "output": 7.50,
                         "note": "list price from 1 January 2027; $0.75 / $3.75 until then"},
}
# Assumptions for the LLM estimates (edit to test sensitivity).
THINKING = {"low": 0, "high": 1500}            # thinking tokens per call
SPEED = {"gemini-3.5-flash-lite": 300, "gemini-3.8-flash": 200}   # output tokens per second
OVERHEAD_S = {"gemini-3.5-flash-lite": 0.6, "gemini-3.8-flash": 1.0}  # time to first token, seconds

# Main run of each test: (folder, usage-log run name, items in that run, label)
TESTS = {
    "ocean-cores": ("U1430A_A_high_a1", "Ocean cores (core photo tiles)"),
    "river-ice": ("high_i1", "River ice (webcam images)"),
    "drought-reports": ("r1", "Drought reports (text)"),
}


def key():
    for line in open(os.path.join(ROOT, ".env")):
        if line.startswith("GEMINI_API_KEY="):
            return line.strip().split("=", 1)[1]
    sys.exit("GEMINI_API_KEY is not set")


def load_module(folder, name):
    sys.path.insert(0, os.path.join(ROOT, folder, "scripts"))
    return importlib.import_module(name)


def describe(qname, q):
    """One line telling an LLM what to return for a decision-style question."""
    t = q["type"]
    text = q["instructions"]
    crit = q.get("criteria")
    if t == "noul":
        extra = ""
        if crit:
            extra = f" Yes means: {crit['true_description']} No means: {crit['false_description']}"
        return f'"{qname}": {text}{extra} Return the probability (0 to 1) that the answer is yes.'
    if t == "score":
        scale = "; ".join(f"{i} = {c}" for i, c in enumerate(crit))
        return f'"{qname}": {text} Return a number from 0 to {len(crit) - 1} on this scale: {scale}.'
    opts = "; ".join(f'"{k}" = {v}' for k, v in crit.items())
    return f'"{qname}": {text} Return an object giving the probability of each option ({opts}), summing to 1.'


def prompt_text(context, questions):
    lines = ["Answer every question below about the input. Respond with one JSON object whose keys are the question "
             "names, and nothing else.", "", "Input:", context, "", "Questions:"]
    lines += [describe(k, q) for k, q in questions.items()]
    return "\n".join(lines)


def example_answer(questions):
    rng = random.Random(0)
    out = {}
    for k, q in questions.items():
        if q["type"] == "noul":
            out[k] = round(rng.random(), 2)
        elif q["type"] == "score":
            out[k] = round(rng.uniform(0, len(q["criteria"]) - 1), 1)
        else:
            out[k] = {o: round(1 / len(q["criteria"]), 2) for o in q["criteria"]}
    return json.dumps(out, indent=1)


def count(model, parts, media_high):
    body = {"generateContentRequest": {"model": f"models/{model}", "contents": [{"role": "user", "parts": parts}]}}
    if media_high:
        body["generateContentRequest"]["generationConfig"] = {"mediaResolution": "MEDIA_RESOLUTION_HIGH"}
    for attempt in range(5):
        r = requests.post(f"{API}/{model}:countTokens", json=body, headers={"x-goog-api-key": key()}, timeout=60)
        if r.status_code == 200:
            return r.json()["totalTokens"]
        time.sleep(2 ** attempt)
    raise RuntimeError(r.text[:300])


def items(test):
    """Yield (item_id, context_text, image_path or None, questions) for a sample of the test's items."""
    if test == "ocean-cores":
        m = load_module(test, "decide_attributes")
        tiles = pd.read_csv(os.path.join(ROOT, test, "data/interim/tiles_U1430A.csv")).tile.sample(N_SAMPLE,
                                                                                                    random_state=0)
        ctx = m.CONTEXT["A"]
        for t in tiles:
            yield t, ctx, os.path.join(ROOT, test, f"data/interim/tiles/U1430A/A/{t}.jpg"), m.ATTRS
    elif test == "river-ice":
        m = load_module(test, "decide_ice")
        imgs = pd.read_csv(os.path.join(ROOT, test, "data/images.csv")).sample(N_SAMPLE, random_state=0)
        for _, r in imgs.iterrows():
            yield r.image_id, m.CONTEXT, os.path.join(ROOT, test, r.path), m.QUESTIONS
    else:
        m = load_module(test, "decide_reports")
        s = pd.read_csv(os.path.join(ROOT, test, "data/sample.csv")).sample(N_SAMPLE, random_state=0)
        for _, r in s.iterrows():
            yield r.OBJECTID, m.context(r), None, m.questions(int(r.category_now))


def main():
    os.makedirs(OUT, exist_ok=True)
    spend, est, counts = [], [], []
    for test, (run, label) in TESTS.items():
        u = pd.read_csv(os.path.join(ROOT, test, "results/usage.csv"))
        for r, g in u.groupby("run"):
            spend.append({"test": test, "run": r, "calls": len(g), "input_tokens": int(g.input_tokens.sum()),
                          "usd": g.usd_paid_tier.sum(), "median_latency_s": g.latency_s.median()})
        main_run = u[u.run == run]
        n_items = len(main_run)
        dm_tokens = main_run.input_tokens.median()
        dm_usd = main_run.usd_paid_tier.sum() / n_items
        est.append({"test": test, "label": label, "model": "gemini-decision-1", "scenario": "actual",
                    "items": n_items, "input_tokens": dm_tokens, "output_tokens": 0,
                    "usd_per_item": dm_usd, "seconds_per_item": main_run.latency_s.median()})
        rows = []
        for iid, ctx, img, qs in items(test):
            parts = [{"text": prompt_text(ctx, qs)}]
            if img:
                parts.append({"inline_data": {"mime_type": "image/jpeg",
                                              "data": base64.b64encode(open(img, "rb").read()).decode()}})
            ans = example_answer(qs)
            for mdl in ("gemini-3.5-flash-lite", "gemini-3.8-flash"):
                rows.append({"test": test, "item": iid, "model": mdl, "n_questions": len(qs),
                             "input_tokens": count(mdl, parts, img is not None),
                             "answer_tokens": count(mdl, [{"text": ans}], False)})
        c = pd.DataFrame(rows)
        counts.append(c)
        for mdl, g in c.groupby("model"):
            p = MODELS[mdl]
            for scen, think in THINKING.items():
                out_tok = g.answer_tokens.median() + think
                usd = (g.input_tokens.median() * p["input"] + out_tok * p["output"]) / 1e6
                est.append({"test": test, "label": label, "model": mdl, "scenario": scen, "items": n_items,
                            "input_tokens": g.input_tokens.median(), "output_tokens": out_tok,
                            "usd_per_item": usd, "seconds_per_item": OVERHEAD_S[mdl] + out_tok / SPEED[mdl]})
        print(f"{test}: counted {len(c)} prompts", flush=True)
    e = pd.DataFrame(est)
    e["usd_run"] = e.usd_per_item * e["items"]
    e["usd_per_1000"] = e.usd_per_item * 1000
    e.to_csv(os.path.join(OUT, "estimates.csv"), index=False)
    pd.DataFrame(spend).to_csv(os.path.join(OUT, "actual_spend.csv"), index=False)
    pd.concat(counts).to_csv(os.path.join(OUT, "token_counts.csv"), index=False)
    print(e.round(5).to_string(index=False))


if __name__ == "__main__":
    main()
