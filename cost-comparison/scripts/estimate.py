"""Estimate what each test would cost, and how long it would take, with general LLMs instead of the decision model.

No paid calls are made. Decision-model figures are actual (from each test's results/usage.csv). LLM figures are
estimates, split into input and output cost:
* Gemini input tokens: exact, from the free countTokens endpoint, for the real prompt (context, input, and all
  questions with a JSON answer format) on a sample of items from each test.
* OpenAI and Anthropic input tokens: the text portion from the Gemini count times a tokenizer factor, plus image tokens
  from each provider's published image rule (no credentials for their token-counting endpoints were used).
* Output tokens: the JSON answer (counted exactly with Gemini, scaled by the same factor), plus an assumed allowance
  for thinking tokens (low and high scenarios).
* Time: an assumed fixed overhead plus output tokens divided by an assumed output speed.

Usage (from the repository root): .venv/bin/python cost-comparison/scripts/estimate.py
Writes cost-comparison/results/estimates.csv, actual_spend.csv, and token_counts.csv.
"""
import base64
import importlib
import json
import math
import os
import random
import sys
import time

import pandas as pd
import requests
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
EXP = os.path.join(ROOT, "experiments")
OUT = os.path.join(ROOT, "cost-comparison", "results")
API = "https://generativelanguage.googleapis.com/v1beta/models"
N_SAMPLE = 15
GEMINI_COUNTER = "gemini-3.5-flash-lite"  # token counts are the same for the Gemini models compared here

# Paid-tier list prices per million tokens on 17 November 2026 (rechecked unchanged on 30 November 2026), from each
# provider's pricing page.
# speed: assumed output tokens per second; overhead: assumed seconds to first token; text_factor: tokens per Gemini
# token for text; image: rule used for image tokens.
MODELS = {
    "gemini-decision-1": {"label": "Gemini Decision 1", "provider": "Google", "input": 0.10, "output": 0.0},
    "gemini-3.5-flash-lite": {"label": "Gemini 3.5 Flash-Lite", "provider": "Google", "input": 0.30, "output": 2.50,
                              "speed": 300, "overhead": 0.6, "text_factor": 1.0, "image": "gemini"},
    "gemini-3.8-flash": {"label": "Gemini 3.8 Flash", "provider": "Google", "input": 1.50, "output": 7.50,
                         "speed": 200, "overhead": 1.0, "text_factor": 1.0, "image": "gemini"},
    "gpt-6-luna": {"label": "GPT-6 Luna", "provider": "OpenAI", "input": 0.10, "output": 0.50,
                   "speed": 300, "overhead": 0.6, "text_factor": 1.0, "image": "openai"},
    "gpt-6.1-terra": {"label": "GPT-6.1 Terra", "provider": "OpenAI", "input": 1.00, "output": 5.00,
                      "speed": 200, "overhead": 1.0, "text_factor": 1.0, "image": "openai"},
    "claude-haiku-5-5": {"label": "Claude Haiku 5.5", "provider": "Anthropic", "input": 0.10, "output": 0.50,
                         "speed": 300, "overhead": 0.6, "text_factor": 1.2, "image": "anthropic"},
    "claude-sonnet-5-5": {"label": "Claude Sonnet 5.5", "provider": "Anthropic", "input": 2.00, "output": 10.00,
                          "speed": 150, "overhead": 1.0, "text_factor": 1.2, "image": "anthropic"},
}
THINKING = {"low": 0, "high": 1500}  # thinking tokens per call

TESTS = {
    "ocean-cores": ("U1430A_A_high_a1", "Ocean cores (core photo tiles)"),
    "river-ice": ("high_i1", "River ice (webcam images)"),
    "drought-reports": ("r1", "Drought reports (text)"),
    "newspaper-drought": ("n1", "Newspaper drought (historical text)"),
    "earthquake-intensity": ("q1", "Earthquake intensity (historical text)"),
}


def openai_image_tokens(w, h):
    """OpenAI high detail, GPT-5.4 and later: fit in 2048 px, 32 px patches capped at 2,500, times 1.2."""
    s = min(1.0, 2048 / max(w, h))
    w, h = w * s, h * s
    p = math.ceil(w / 32) * math.ceil(h / 32)
    if p > 2500:
        s = math.sqrt(2500 / p)
        w, h = int(w * s), int(h * s)
        p = math.ceil(w / 32) * math.ceil(h / 32)
    return math.ceil(p * 1.2)


def anthropic_image_tokens(w, h):
    """Anthropic vision rule: long edge at most 1,568 px, then tokens = width x height / 750."""
    s = min(1.0, 1568 / max(w, h))
    return math.ceil(w * s * h * s / 750)


def key():
    if os.environ.get("GEMINI_API_KEY"):
        return os.environ["GEMINI_API_KEY"]
    env = os.path.join(ROOT, ".env")
    for line in open(env) if os.path.exists(env) else []:
        if line.startswith("GEMINI_API_KEY="):
            return line.strip().split("=", 1)[1]
    sys.exit("GEMINI_API_KEY is not set")


def load_module(folder, name):
    sys.path.insert(0, os.path.join(EXP, folder, "scripts"))
    return importlib.import_module(name)


def describe(qname, q):
    """One line telling an LLM what to return for a decision-style question."""
    t, text, crit = q["type"], q["instructions"], q.get("criteria")
    if t == "noul":
        extra = f" Yes means: {crit['true_description']} No means: {crit['false_description']}" if crit else ""
        return f'"{qname}": {text}{extra} Return the probability (0 to 1) that the answer is yes.'
    if t == "score":
        scale = "; ".join(f"{i} = {c}" for i, c in enumerate(crit))
        return f'"{qname}": {text} Return a number from 0 to {len(crit) - 1} on this scale: {scale}.'
    opts = "; ".join(f'"{k}" = {v}' for k, v in crit.items())
    return f'"{qname}": {text} Return an object giving the probability of each option ({opts}), summing to 1.'


def prompt_text(context, questions):
    lines = ["Answer every question below about the input. Respond with one JSON object whose keys are the question "
             "names, and nothing else.", "", "Input:", context, "", "Questions:"]
    return "\n".join(lines + [describe(k, q) for k, q in questions.items()])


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


def count(parts, media_high=False):
    body = {"generateContentRequest": {"model": f"models/{GEMINI_COUNTER}",
                                       "contents": [{"role": "user", "parts": parts}]}}
    if media_high:
        body["generateContentRequest"]["generationConfig"] = {"mediaResolution": "MEDIA_RESOLUTION_HIGH"}
    for attempt in range(5):
        r = requests.post(f"{API}/{GEMINI_COUNTER}:countTokens", json=body, headers={"x-goog-api-key": key()},
                          timeout=60)
        if r.status_code == 200:
            return r.json()["totalTokens"]
        time.sleep(2 ** attempt)
    raise RuntimeError(r.text[:300])


def items(test):
    """Yield (item_id, context_text, image_path or None, questions) for a sample of the test's items."""
    if test == "ocean-cores":
        m = load_module(test, "decide_attributes")
        tiles = pd.read_csv(os.path.join(EXP, test, "data/interim/tiles_U1430A.csv")).tile.sample(N_SAMPLE,
                                                                                                    random_state=0)
        for t in tiles:
            yield t, m.CONTEXT["A"], os.path.join(EXP, test, f"data/interim/tiles/U1430A/A/{t}.jpg"), m.ATTRS
    elif test == "river-ice":
        m = load_module(test, "decide_ice")
        for _, r in pd.read_csv(os.path.join(EXP, test, "data/images.csv")).sample(N_SAMPLE, random_state=0).iterrows():
            yield r.image_id, m.CONTEXT, os.path.join(EXP, test, r.path), m.QUESTIONS
    elif test == "earthquake-intensity":
        m = load_module(test, "decide_passages")
        for _, r in pd.read_csv(os.path.join(EXP, test, "data/passages.csv")).sample(N_SAMPLE, random_state=0).iterrows():
            yield r.pid, m.context(r), None, m.questions(r)
    elif test == "newspaper-drought":
        m = load_module(test, "decide_articles")
        for _, r in pd.read_csv(os.path.join(EXP, test, "data/sample.csv")).sample(N_SAMPLE, random_state=0).iterrows():
            yield r.article_id, m.context(r), None, m.QUESTIONS
    else:
        m = load_module(test, "decide_reports")
        for _, r in pd.read_csv(os.path.join(EXP, test, "data/sample.csv")).sample(N_SAMPLE, random_state=0).iterrows():
            yield r.OBJECTID, m.context(r), None, m.questions(int(r.category_now))


def main():
    os.makedirs(OUT, exist_ok=True)
    spend, est, counts = [], [], []
    for test, (run, label) in TESTS.items():
        u = pd.read_csv(os.path.join(EXP, test, "results/usage.csv"))
        for r, g in u.groupby("run"):
            spend.append({"test": test, "run": r, "calls": len(g), "input_tokens": int(g.input_tokens.sum()),
                          "usd": g.usd_paid_tier.sum(), "median_latency_s": g.latency_s.median()})
        main_run = u[u.run == run]
        n_items = len(main_run)
        dm_in = main_run.input_tokens.median()
        est.append({"test": test, "label": label, "model": "gemini-decision-1", "scenario": "actual", "items": n_items,
                    "input_tokens": dm_in, "output_tokens": 0,
                    "usd_input_per_item": main_run.usd_paid_tier.sum() / n_items, "usd_output_per_item": 0.0,
                    "seconds_per_item": main_run.latency_s.median()})
        rows = []
        for iid, ctx, img, qs in items(test):
            text = prompt_text(ctx, qs)
            row = {"test": test, "item": iid, "n_questions": len(qs), "text_tokens": count([{"text": text}]),
                   "answer_tokens": count([{"text": example_answer(qs)}]), "image_w": 0, "image_h": 0}
            if img:
                w, h = Image.open(img).size
                part = {"inline_data": {"mime_type": "image/jpeg",
                                        "data": base64.b64encode(open(img, "rb").read()).decode()}}
                row.update({"image_w": w, "image_h": h,
                            "gemini_total_tokens": count([{"text": text}, part], media_high=True)})
            else:
                row["gemini_total_tokens"] = row["text_tokens"]
            rows.append(row)
        c = pd.DataFrame(rows)
        counts.append(c)
        for mdl, p in MODELS.items():
            if mdl == "gemini-decision-1":
                continue
            if p["image"] == "gemini":
                tin = c.gemini_total_tokens.median()
            else:
                rule = openai_image_tokens if p["image"] == "openai" else anthropic_image_tokens
                img_tok = c.apply(lambda r: rule(r.image_w, r.image_h) if r.image_w else 0, axis=1)
                tin = (c.text_tokens * p["text_factor"] + img_tok).median()
            ans = c.answer_tokens.median() * p["text_factor"]
            for scen, think in THINKING.items():
                tout = ans + think
                est.append({"test": test, "label": label, "model": mdl, "scenario": scen, "items": n_items,
                            "input_tokens": round(tin), "output_tokens": round(tout),
                            "usd_input_per_item": tin * p["input"] / 1e6, "usd_output_per_item": tout * p["output"] / 1e6,
                            "seconds_per_item": p["overhead"] + tout / p["speed"]})
        print(f"{test}: counted {len(c)} prompts", flush=True)
    e = pd.DataFrame(est)
    e["model_label"] = e.model.map(lambda m: MODELS[m]["label"])
    e["provider"] = e.model.map(lambda m: MODELS[m]["provider"])
    e["usd_per_item"] = e.usd_input_per_item + e.usd_output_per_item
    e["usd_run"] = e.usd_per_item * e["items"]
    e["usd_per_1000"] = e.usd_per_item * 1000
    e["output_share"] = e.usd_output_per_item / e.usd_per_item
    e.to_csv(os.path.join(OUT, "estimates.csv"), index=False)
    pd.DataFrame(spend).to_csv(os.path.join(OUT, "actual_spend.csv"), index=False)
    pd.concat(counts).to_csv(os.path.join(OUT, "token_counts.csv"), index=False)
    print(e[["test", "model", "scenario", "input_tokens", "output_tokens", "usd_per_1000", "output_share",
             "usd_run", "seconds_per_item"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
