#!/usr/bin/env python3
"""Writes the Trent and Denise POV Short specs (narration from deep-sea-diver/shorts/pov_shorts.py).

Head heights (character root at z=0): Eli 1.92, Trent 2.01, Hank 1.86, Denise 1.82, Jonah 1.89, Kid 1.85.
Offshore deck top is z=1.125.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "deep-sea-diver", "shorts"))
from pov_shorts import SHORTS  # noqa: E402

DECK = 1.125
CHECKLIST = [["CHECKLIST", 0.06, "#1B1B1B"], ["[x] umbilical", 0.035, "#333333"], ["[x] bailout", 0.035, "#333333"],
             ["[x] comms", 0.035, "#333333"], ["[x] camera clip", 0.035, "#B5241C"]]
END = {"set": "end_card", "set_args": {"line1": "Full story:", "line2": "Every Level of Deep Sea Diver"}}

def cam(pos, target, lens=40, fstop=2.4):
    return {"pos": pos, "target": target, "lens": lens, "fstop": fstop}

PIPE = {"type": "pipe", "pos": [0, 1.2, -1.55], "length": 10}   # resting on the seabed
CRACK = {"type": "box", "name": "crack", "pos": [0.1, 0.855, -1.45], "size": [0.7, 0.01, 0.018], "color": "#050505", "rot": [0, -12, 0]}

trent = [
    {"set": "offshore_deck", "props": [{"type": "helicopter", "pos": [-2.2, 3.4, DECK], "rot": 20}],
     "camera": cam([4.5, -6.5, 2.4], [-1.6, 3.2, 2.2], 32, 4)},
    {"set": "offshore_deck", "cast": [{"name": "Trent", "pos": [-1, 1.5, DECK], "rot": 12, "expr": "smile", "arms": {"1": [-20]}}],
     "props": [{"type": "box", "name": "duffel", "pos": [-0.35, 1.45, DECK + 0.9], "size": [0.7, 0.35, 0.35], "color": "#7A1F2B", "bevel": 0.12},
               {"type": "box", "name": "sunglasses", "pos": [-0.95, 1.2, DECK + 2.04], "size": [0.46, 0.03, 0.11], "color": "#0E0E0E", "rot": [0, 0, 12]},
               {"type": "helicopter", "pos": [-3.6, 3.6, DECK], "rot": 20}],
     "camera": cam([-0.3, -2.4, 3.0], [-1, 1.5, 2.85], 45, 2.2)},
    {"set": "offshore_deck", "cast": [{"name": "Eli", "pos": [1.6, 0.4, DECK], "rot": -15}],
     "camera": cam([1.0, -1.6, 4.6], [1.6, 0.4, 2.8], 38, 2.4)},
    {"set": "offshore_deck", "cast": [{"name": "Eli", "pos": [0, 0.7, DECK], "arms": {"1": [0, -75], "-1": [0, -75]}},
                                      {"name": "Jonah", "pos": [-1.2, 1.3, DECK], "rot": 30, "expr": "smile", "look": {"shirt": "#E07A2E"}},
                                      {"name": "Kid", "pos": [1.25, 1.4, DECK], "rot": -30, "expr": "smile", "look": {"shirt": "#E07A2E", "cap": "#E0B320"}}],
     "props": [{"type": "paper", "pos": [0, 0.25, DECK + 1.35], "rot": [0, 0, 0], "size": [0.42, 0.56], "lines": CHECKLIST}],
     "camera": cam([0, -3.8, 2.9], [0, 0.9, 2.5], 40, 2.8)},
    {"set": "underwater", "props": [PIPE], "divers": [{"name": "Trent", "pos": [0.5, 0.4, -1.9], "rot": [0, -22, 0], "arms": {"1": [-150], "-1": [150]}}],
     "bubbles": 18, "camera": cam([2.6, -3.6, -0.3], [-0.1, 0.6, -0.9], 30, 3.5)},
    {"set": "offshore_deck", "props": [{"type": "box", "name": "table", "pos": [0, 0.3, DECK + 0.8], "size": [1.3, 0.9, 0.08], "color": "#5A4232"},
                                       {"type": "paper", "pos": [0, 0.25, DECK + 0.85], "size": [0.5, 0.66],
                                        "lines": [["INSPECTION REPORT", 0.045, "#1B1B1B"], ["Section 4 - pipeline", 0.032, "#333333"],
                                                  ["ALL CLEAR", 0.09, "#C8201E"], ["T. Calloway", 0.04, "#1F3A8A"]]},
                                       {"type": "sphere", "name": "Trent_skin", "pos": [0.22, 0.12, DECK + 0.9], "size": [0.075, 0.075, 0.06], "color": "#F2C9A0"}],
     "camera": cam([0.15, -0.55, DECK + 1.75], [0, 0.25, DECK + 0.85], 45, 2.8)},
    {"set": "underwater", "props": [PIPE], "divers": [{"name": "Eli", "pos": [0.9, 0.3, -1.9], "rot": [0, 0, -25], "arms": {"1": [-30, -40]}}],
     "bubbles": 10, "camera": cam([2.6, -3.4, -0.4], [0.4, 0.7, -1.0], 32, 3.5)},
    {"set": "underwater", "props": [PIPE, {"type": "bubble_stream", "pos": [0.12, 0.84, -1.4], "count": 16}],
     "camera": cam([0.55, -0.5, -1.0], [0.12, 0.85, -1.05], 55, 2.0)},
    {"set": "underwater", "props": [PIPE, CRACK, {"type": "bubble_stream", "pos": [0.12, 0.84, -1.45], "count": 8},
                                    {"type": "light", "light": "SPOT", "name": "work_light", "pos": [0.6, 0.2, -1.0], "rot": [70, 0, 50], "energy": 120, "color": "#FFE7C0", "size": 0.1}],
     "camera": cam([0.2, 0.15, -1.35], [0.1, 0.85, -1.45], 60, 2.8)},
    {"set": "underwater", "props": [PIPE, CRACK, {"type": "box", "name": "section_tag", "pos": [-2.2, 0.84, -1.35], "size": [0.4, 0.01, 0.2], "color": "#E0B320"},
                                    {"type": "text", "text": "SEC 4", "pos": [-2.2, 0.83, -1.35], "size": 0.09, "color": "#1B1B1B"}],
     "divers": [{"name": "Eli", "pos": [1.2, 0.3, -1.9], "rot": [0, 0, -50], "arms": {"1": [-60, -50]}}],
     "camera": cam([2.8, -2.8, -0.4], [-0.3, 0.8, -1.2], 28, 4)},
    {"set": "underwater", "props": [PIPE, {"type": "box", "name": "clamp", "pos": [0, 1.2, -1.55], "size": [0.35, 0.9, 0.9], "color": "#E0B320", "bevel": 0.06},
                                    {"type": "box", "name": "clamp_bolt", "pos": [0, 0.73, -1.55], "size": [0.12, 0.06, 0.6], "color": "#3B3B3B"}],
     "divers": [{"name": "Jonah", "pos": [-1.1, 0.4, -1.9], "rot": [0, 0, 25], "arms": {"1": [-60, -50]}},
                {"name": "Kid", "pos": [1.15, 0.45, -1.9], "rot": [0, 0, -25], "arms": {"-1": [60, -50]}}],
     "bubbles": 14, "camera": cam([0.3, -4.6, -0.3], [0, 0.8, -0.9], 30, 3.5)},
    {"set": "offshore_deck", "set_args": {"time": "sunrise"}, "cast": [{"name": "Trent", "pos": [-0.5, -1.4, DECK], "rot": 90, "expr": "frown"}],
     "camera": cam([1.4, -3.4, 2.9], [-0.5, -1.4, 2.8], 50, 2.0)},
    {"set": "offshore_deck", "cast": [{"name": "Eli", "pos": [0.35, 1.1, DECK], "rot": -10, "arms": {"1": [0, -70], "-1": [0, -70]}}],
     "props": [{"type": "box", "name": "gear_bag", "pos": [0.3, 0.45, DECK + 0.95], "size": [0.8, 0.45, 0.42], "color": "#22262B", "bevel": 0.08},
               {"type": "paper", "pos": [0.3, 0.2, DECK + 1.25], "rot": [-20, 0, 0], "size": [0.36, 0.48], "lines": CHECKLIST}],
     "camera": cam([0.2, -1.6, DECK + 2.0], [0.3, 0.4, DECK + 1.3], 45, 2.2)},
    {"set": "offshore_deck", "set_args": {"time": "sunrise"}, "cast": [{"name": "Eli", "pos": [0, 0.8, DECK], "rot": -8}],
     "camera": cam([-0.25, -1.1, DECK + 1.97], [0, 0.8, DECK + 1.92], 60, 1.8)},
    END,
]

OLD = {"hair": "#B9B4AE"}           # Denise, years later
denise = [
    {"set": "kitchen_night", "props": [{"type": "paper", "pos": [-0.25, 0.35, 0.79], "rot": [-90, 0, 12], "size": [0.4, 0.55], "lines": [["FINAL NOTICE", 0.05, "#C8201E"], ["Amount due", 0.035, "#333333"], ["$412.18", 0.07, "#1B1B1B"]]},
                                       {"type": "paper", "pos": [0.3, 0.45, 0.8], "rot": [-90, 0, -8], "size": [0.4, 0.55], "lines": [["ELECTRIC", 0.05, "#1B1B1B"], ["Past due", 0.035, "#C8201E"], ["$186.40", 0.07, "#1B1B1B"]]}],
     "camera": cam([0.3, -0.9, 1.9], [0, 0.4, 0.8], 40, 2.4)},
    {"set": "kitchen_night", "cast": [{"name": "Denise", "pos": [0, 1.25, 0], "expr": "frown", "look": {"shirt": "#3F8F8A"}}],
     "props": [{"type": "paper", "pos": [0, 0.4, 0.79], "rot": [-90, 0, 0], "size": [0.4, 0.55], "lines": [["FINAL NOTICE", 0.05, "#C8201E"]]}],
     "camera": cam([0.4, -1.6, 1.75], [0, 1.25, 1.65], 50, 2.0)},
    {"set": "kitchen_night", "props": [{"type": "paper", "pos": [0.05, 0.35, 0.79], "rot": [-90, 0, -6], "size": [0.5, 0.66],
                                        "lines": [["COMMERCIAL", 0.06, "#0E2A47"], ["DIVING SCHOOL", 0.06, "#0E2A47"], ["Enroll now", 0.04, "#B5241C"], ["8-month program", 0.035, "#333333"]]},
                                       {"type": "sphere", "name": "Eli_skin", "pos": [0.38, 0.2, 0.82], "size": [0.075, 0.075, 0.06], "color": "#A9714B"}],
     "camera": cam([0.25, -0.6, 1.75], [0.05, 0.35, 0.8], 45, 2.0)},
    {"set": "kitchen_night", "cast": [{"name": "Denise", "pos": [0, 1.1, 0], "expr": "frown", "look": {"shirt": "#3F8F8A"}, "arms": {"1": [35, -80], "-1": [-35, -80]}}],
     "camera": cam([0.3, -1.8, 1.7], [0, 1.1, 1.5], 45, 2.2)},
    {"set": "kitchen_night", "cast": [{"name": "Eli", "pos": [0, 1.0, 0], "rot": -6}],
     "camera": cam([-0.3, -1.2, 1.97], [0, 1.0, 1.92], 55, 1.8)},
    {"set": "pool", "cast": [{"name": "Eli", "pos": [0, 2.2, -1.05], "expr": "shock"},
                             {"name": "Hank", "pos": [1.8, 0.2, 0], "rot": -35, "expr": "frown", "arms": {"1": [35, -80], "-1": [-35, -80]}}],
     "camera": cam([-0.6, -4.2, 1.8], [0.9, 1.3, 0.9], 30, 4)},
    {"set": "bedroom_night", "cast": [{"name": "Eli", "pos": [0.6, 1.3, 0], "rot": -15, "arms": {"1": [0, -60], "-1": [0, -60]}}],
     "props": [{"type": "box", "name": "desk", "pos": [0.6, 0.7, 0.75], "size": [1.4, 0.7, 0.06], "color": "#5A4232"},
               {"type": "box", "name": "book", "pos": [0.55, 0.65, 0.81], "size": [0.5, 0.35, 0.05], "color": "#2F5D7C"},
               {"type": "light", "light": "POINT", "name": "desk_lamp", "pos": [1.0, 0.6, 1.3], "energy": 60, "color": "#FFD8A0", "size": 0.2}],
     "camera": cam([0.2, -1.6, 1.8], [0.6, 1.0, 1.4], 40, 2.2)},
    {"set": "kitchen_night", "props": [{"type": "paper", "pos": [0, 0.35, 0.79], "rot": [-90, 0, 4], "size": [0.5, 0.7],
                                        "lines": [["LOAN AGREEMENT", 0.05, "#1B1B1B"], ["Principal", 0.035, "#333333"], ["$9,000.00", 0.08, "#1B1B1B"], ["Signature: E. Walker", 0.035, "#1F3A8A"]]}],
     "camera": cam([0.1, -0.45, 1.7], [0, 0.35, 0.8], 45, 2.8)},
    {"set": "bedroom_night", "props": [{"type": "phone", "pos": [0, 0, 1.5], "scale": 1.25,
                                        "lines": [["DIRECT DEPOSIT", 0.055, "#9FD3F0"], ["", 0.03, "#FFFFFF"], ["$1,612.40", 0.12, "#7CFFB0"], ["received", 0.05, "#C8D2E0"]]}],
     "camera": cam([0, -3.0, 1.5], [0, 0, 1.5], 50, 4)},
    {"set": "offshore_deck", "set_args": {"time": "sunrise"}, "props": [{"type": "helicopter", "pos": [-2.2, 3.4, DECK], "rot": 20}],
     "camera": cam([9, -12, 3.5], [0, 2, 1.8], 35, 8)},
    {"set": "bedroom_night", "props": [{"type": "phone", "pos": [0, 0, 1.5], "scale": 1.25,
                                        "lines": [["BALANCE", 0.055, "#C8D2E0"], ["$24,380", 0.12, "#7CFFB0"], ["+ $3,200 today", 0.05, "#9FD3F0"]]}],
     "camera": cam([0, -3.0, 1.5], [0, 0, 1.5], 50, 4)},
    {"set": "porch_sunset", "camera": cam([3.5, -7.5, 1.6], [0, 2.5, 1.6], 32, 8)},
    {"set": "porch_sunset", "cast": [{"name": "Denise", "pos": [0.4, 1.6, 0.4], "rot": -10, "expr": "smile", "look": {"shirt": "#7A4FA0", **OLD}}],
     "props": [{"type": "chair", "pos": [-0.5, 1.8, 0.4], "rot": 20}],
     "camera": cam([1.0, -2.4, 1.9], [0.1, 1.6, 1.5], 40, 2.4)},
    {"set": "porch_sunset", "cast": [{"name": "Denise", "pos": [0, 1.6, 0.4], "expr": "smile", "look": {"shirt": "#7A4FA0", **OLD}}],
     "camera": cam([0.05, 0.6, 2.25], [0, 1.6, 2.2], 60, 1.8)},
    END,
]

def write(key, scenes, desc, tags):
    s = SHORTS[key]
    narr = [x[1] for x in s["shots"]]
    assert len(narr) == len(scenes), (key, len(narr), len(scenes))
    spec = {"id": key, "channel": "every-level-stories", "title": s["title"], "description": desc, "tags": tags,
            "shots": [{"narration": n, "scene": sc} for n, sc in zip(narr, scenes)]}
    json.dump(spec, open(os.path.join(HERE, key + ".json"), "w"), indent=1)
    print("wrote", key, len(scenes), "shots")

write("trent_got_the_job", trent,
      "He got the job because of money. Six months later, a crack in the weld said otherwise.\n\nFrom Every Level of Deep Sea Diver. Animated fiction; characters and events are made up.\n\n#shorts #animation #storytime",
      ["animated story", "rich kid", "deep sea diver", "every level stories", "karma"])
write("denise_is_this_going_to_pay", denise,
      "Before he borrowed $9,000 he didn't have, his mom asked one question.\n\nFrom Every Level of Deep Sea Diver. Animated fiction; characters and events are made up.\n\n#shorts #animation #storytime",
      ["animated story", "mom", "deep sea diver", "every level stories", "it paid off"])
