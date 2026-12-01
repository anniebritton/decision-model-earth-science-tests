"""Find passages that name a labeled town with its state, for each event.

A passage runs from 150 characters before the town name to 1,000 characters after it.
Only articles dated inside the event's window are used. Writes data/passages.csv (contains article text);
`town_at` is the offset of the town name within the passage.
"""
import collections
import hashlib
import json
import re

import pandas as pd

from events import EVENTS, event_rows, labels

STATE = {"SC": r"S\.? ?C\.?|South Carolina", "NC": r"N\.? ?C\.?|North Carolina", "GA": r"Ga\.?|Georgia",
         "TN": r"Tenn\.?|Tennessee", "VA": r"Va\.?|Virginia", "WV": r"W\.? ?Va\.?|West Virginia",
         "AL": r"Ala\.?|Alabama", "KY": r"Ky\.?|Kentucky", "OH": r"O\.|Ohio", "IN": r"Ind\.?|Indiana",
         "IL": r"Ill\.?|Illinois", "MO": r"Mo\.?|Missouri", "PA": r"Pa\.?|Penn\.?|Pennsylvania",
         "NY": r"N\.? ?Y\.?|New York", "MA": r"Mass\.?|Massachusetts", "MD": r"Md\.?|Maryland",
         "FL": r"Fla\.?|Florida", "MS": r"Miss\.?|Mississippi", "LA": r"La\.?|Louisiana", "AR": r"Ark\.?|Arkansas",
         "WI": r"Wis\.?|Wisconsin", "MI": r"Mich\.?|Michigan", "IA": r"Iowa|Ia\.", "DC": r"D\.? ?C\.?",
         "DE": r"Del\.?|Delaware", "NJ": r"N\.? ?J\.?|New Jersey", "CT": r"Conn\.?|Connecticut",
         "RI": r"R\.? ?I\.?|Rhode Island", "VT": r"Vt\.?|Vermont", "NH": r"N\.? ?H\.?|New Hampshire",
         "ME": r"Me\.|Maine", "TX": r"Tex\.?|Texas", "KS": r"Kan\.?|Kans\.|Kansas", "NE": r"Neb\.?|Nebr\.|Nebraska",
         "MN": r"Minn\.?|Minnesota", "CA": r"Cal\.?|Calif\.?|California", "OR": r"Ore\.?|Oreg\.|Oregon",
         "NV": r"Nev\.?|Nevada", "AZ": r"Ariz\.?|Arizona", "UT": r"Utah", "ID": r"Ida\.?|Idaho",
         "WY": r"Wyo\.?|Wyoming", "MT": r"Mont\.?|Montana", "WA": r"Wash\.?|Washington", "CO": r"Colo\.?|Colorado",
         "NM": r"N\.? ?M\.?|New Mexico", "OK": r"Okla\.?|Oklahoma", "SD": r"S\.? ?D\.?", "ND": r"N\.? ?D\.?"}


def town_pattern(city, state):
    name = r"\s+".join(re.escape(w) for w in city.title().split())
    return re.compile(rf"\b{name}\s*,\s*(?:{STATE[state]})(?![a-z])", re.I)


def pid(eid, a, city, state):
    lc = (a.get("lccn") or {}).get("lccn", "")
    return hashlib.sha1(f"{eid}|{lc}|{a['date']}|{a.get('page')}|{a['text'][:300]}|{city}|{state}".encode()).hexdigest()[:12]


lab = labels()
rows, summary = [], []
for eid, key, (w0, w1), when, _, _ in EVENTS:
    e = lab[event_rows(lab, key) & lab.mmi.notna() & (lab.country == "USA") & lab.city.apply(lambda c: isinstance(c, str))]
    e = e.sort_values("mmi").drop_duplicates(["city", "state"], keep="last")
    pats = [(r, town_pattern(r.city, r.state)) for r in e.itertuples() if r.state in STATE]
    arts = [json.loads(line) for line in open(f"data/articles_{w0[:4]}.jsonl")]
    arts = [a for a in arts if w0 <= a["date"][:10] <= w1]
    n = 0
    for a in arts:
        t = a["text"]
        for r, p in pats:
            mt = p.search(t)
            if not mt:
                continue
            lc = a.get("lccn") or {}
            rows.append({"pid": pid(eid, a, r.city, r.state), "event": eid, "event_date": when, "town": r.city.title(),
                         "state": r.state, "mmi": int(r.mmi), "dist_km": r.dist, "clat": r.clat, "clon": r.clon,
                         "date": a["date"], "paper": lc.get("title", ""), "paper_state": lc.get("state", ""),
                         "headline": a.get("headline", ""), "passage": t[max(0, mt.start() - 150): mt.end() + 1000],
                         "town_at": mt.start() - max(0, mt.start() - 150)})
            n += 1
    summary.append({"event": eid, "labeled_towns": len(e), "articles": len(arts), "passages": n,
                    "towns_named": len({(x["town"], x["state"]) for x in rows if x["event"] == eid})})
p = pd.DataFrame(rows).drop_duplicates("pid")
p.to_csv("data/passages.csv", index=False)
print(pd.DataFrame(summary).to_string(index=False))
print(f"{len(p)} passages, {len(p.groupby(['event', 'town', 'state']))} event-towns, "
      f"{len(p.groupby(['town', 'state']))} distinct towns")
