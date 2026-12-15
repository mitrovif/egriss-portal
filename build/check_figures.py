#!/usr/bin/env python3
"""Do the figures the portal prints agree with the workstream sites?

Run after build_demo.py:

  python3 build/check_figures.py

It reads the built index.html and the three sibling repositories named in
paths.local.json, and compares each shared figure with the place it comes from.
Exit status 1 if a figure disagrees and the difference is not on the list of
differences already known and accepted (KNOWN, below).
"""
import csv, json, os, re, subprocess, sys
from paths import path

HERE = os.path.dirname(os.path.abspath(__file__))
page = open(os.path.join(HERE, "..", "index.html"), encoding="utf-8").read()
Q, _ = json.JSONDecoder().raw_decode(page[page.index("Q = {") + 4:])
C = Q["ctry"]

# Differences that are understood. Each needs a reason; remove the entry when the difference is gone.
KNOWN = {
    "SDG values": "The portal still counts the rows of the two download files, which include Lebanon 2011, "
                  "Somalia 2016 and a second population per indicator in Lebanon. The SDG site counts what "
                  "its pages show. Goes away when the portal reads data/sdg_values.json.",
}

rows = []   # (figure, portal, source, where the source figure comes from)


def add(name, portal, source, where):
    rows.append((name, portal, source, where))


# ---- GAIN ----
story = path("gain_story")
ex = list(csv.DictReader(open(story + "/pipeline/data/gain_examples.csv", encoding="utf-8-sig")))
main = open(story + "/Main.dc.html", encoding="utf-8", errors="ignore").read()
m = re.search(r"group roster \((\d+) examples\)", main)
n_portal = sum(len(v["ex"]) for v in C.values()) + len(Q["reg"])
add("GAIN examples", n_portal, len(ex), "GAIN-story pipeline/data/gain_examples.csv")
add("GAIN examples, as the story prints it", n_portal, int(m.group(1)) if m else None, "GAIN-story Main.dc.html")
add("GAIN examples that use the Recommendations",
    sum(1 for v in C.values() for e in v["ex"] if e[4]) + sum(1 for e in Q["reg"] if e[4]),
    sum(1 for r in ex if r["uses_recommendations"].strip().lower() in ("1", "true", "yes", "y")),
    "GAIN-story pipeline/data/gain_examples.csv")
add("GAIN countries", sum(1 for v in C.values() if v["ex"]),
    len({r["country"] for r in ex if r["country"].strip() and r["country"] in {v["n"] for v in C.values()}}),
    "GAIN-story pipeline/data/gain_examples.csv (countries on the portal map)")

# ---- SDG ----
sdg = path("sdg")
sv = json.load(open(sdg + "/data/sdg_values.json", encoding="utf-8"))["values"]
add("SDG values", sum(len(d["rows"]) for d in Q["sdg"]) + sum(len(v["rep"]) for v in C.values()), len(sv),
    "gain_sdg_workstream data/sdg_values.json")
add("SDG countries", len({r["iso"] for d in Q["sdg"] for r in d["rows"]} | {k for k, v in C.items() if v["rep"]}),
    len({r["country"] for r in sv}), "gain_sdg_workstream data/sdg_values.json")
tool = sdg + "/tools/build_values.py"
sdg_pages_ok = subprocess.run([sys.executable, tool, "--check"], capture_output=True).returncode == 0

# ---- ID Questions ----
idq = path("idq")
bank = list(csv.DictReader(open(idq + "/data/question_bank.csv", encoding="utf-8-sig")))
add("Questionnaires compared", len(Q["surveys"]), len({r["survey_id"] for r in bank}), "idq-map data/question_bank.csv")
add("Questions in the bank", len(Q["bank"]), len(bank), "idq-map data/question_bank.csv")

# ---- report ----
bad = 0
print("%-45s %8s %8s   %s" % ("figure", "portal", "source", "source file"))
for name, a, b, where in rows:
    if a == b:
        mark = "ok"
    elif name in KNOWN:
        mark = "known difference"
    else:
        mark = "DISAGREES"; bad += 1
    print("%-45s %8s %8s   %s   [%s]" % (name, a, b, where, mark))
for name, why in KNOWN.items():
    r = next((x for x in rows if x[0] == name), None)
    if r and r[1] != r[2]:
        print("\nknown difference, %s: %s" % (name, why))
    elif r:
        print("\n%s now agrees: remove it from KNOWN in build/check_figures.py" % name)
if not sdg_pages_ok:
    print("\nDISAGREES: the SDG pages are out of step with data/sdg_values.json; run tools/build_values.py there")
    bad += 1
sys.exit(1 if bad else 0)
