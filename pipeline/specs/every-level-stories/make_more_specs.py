#!/usr/bin/env python3
"""More Every Level Stories POV Shorts (Deep Sea Diver universe).

hank_what_did_you_skip  hook 70: "You lose a $4,000 camera on your first dive. Why does your mentor only ask one question?"
Head heights at z=0: Eli 1.92, Trent 2.01, Hank 1.86, Denise 1.82. Offshore deck top z=1.125.
"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
DECK = 1.125
END = {"set": "end_card", "set_args": {"line1": "Full story:", "line2": "Every Level of Deep Sea Diver"}}
CHECKLIST = [["CHECKLIST", 0.06, "#1B1B1B"], ["[ ] umbilical", 0.035, "#333333"], ["[ ] bailout", 0.035, "#333333"],
             ["[ ] comms", 0.035, "#333333"], ["[ ] camera clip", 0.035, "#B5241C"]]
CHECKLIST_DONE = [["CHECKLIST", 0.06, "#1B1B1B"], ["[x] umbilical", 0.035, "#333333"], ["[x] bailout", 0.035, "#333333"],
                  ["[x] comms", 0.035, "#333333"], ["[x] camera clip", 0.035, "#1F7A3A"]]

def cam(pos, target, lens=40, fstop=2.4):
    return {"pos": pos, "target": target, "lens": lens, "fstop": fstop}

def phone_call(name, color="#7CFFB0"):
    return [["INCOMING CALL", 0.045, "#C8D2E0"], ["", 0.03, "#FFFFFF"], [name, 0.11, color], ["", 0.05, "#FFFFFF"], ["slide to answer", 0.035, "#9FD3F0"]]

SAND_CAMERA = [{"type": "box", "name": "insp_camera", "pos": [0.1, 0.6, -1.78], "size": [0.36, 0.26, 0.24], "color": "#2A2A2A", "rot": [10, 25, -15]},
               {"type": "cylinder", "name": "insp_glass", "pos": [0.02, 0.45, -1.73], "size": [0.09, 0.09, 0.08], "color": "#1A2A3A", "rot": [80, 0, -15]}]

SHORTS = {
 "hank_what_did_you_skip": {
  "title": "My Mentor Asked 1 Question After I Lost $4,000 #shorts",
  "description": "Day one. A $4,000 camera in the mud. One question from Hank changed every dive after.\n\nFrom Every Level of Deep Sea Diver. Animated fiction; characters and events are made up.\n\n#shorts #animation #storytime",
  "tags": ["animated story", "mentor", "deep sea diver", "every level stories", "first job"],
  "shots": [
   ("You lose $4,000 on your first dive.", {"set": "underwater", "set_args": {"density": 0.07}, "props": SAND_CAMERA + [
      {"type": "light", "light": "SPOT", "name": "work_light", "pos": [0.6, -0.2, -0.9], "rot": [55, 0, 30], "energy": 160, "color": "#FFE7C0", "size": 0.15}], "bubbles": 12, "seed": 4,
      "camera": cam([0.3, -1.4, -1.2], [0.05, 0.6, -1.75], 40, 2.0)}),
   ("Why does your mentor only ask", {"set": "kitchen_night", "cast": [{"name": "Hank", "pos": [0, 1.0, 0], "expr": "frown", "arms": {"1": [-150, -20]}}],
      "props": [{"type": "phone", "pos": [0.33, 0.85, 1.78], "rot": [0, 0, -20], "scale": 0.35, "lines": [["ELI", 0.12, "#FFFFFF"]]}],
      "camera": cam([0.3, -1.5, 1.85], [0, 1.0, 1.7], 50, 2.0)}),
   ("one question?", {"set": "bedroom_night", "cast": [{"name": "Eli", "pos": [-0.9, 1.2, 0.25], "rot": -10, "expr": "frown", "arms": {"1": [-60, -50]}}],
      "props": [{"type": "phone", "pos": [-0.55, 0.62, 1.95], "rot": [-15, 0, -15], "scale": 0.5, "lines": [["HANK", 0.1, "#7CFFB0"]]},
                {"type": "light", "light": "AREA", "name": "screen_glow", "pos": [-0.62, 0.25, 2.1], "rot": [90, 0, 0], "energy": 45, "color": "#7FB2FF", "size": 0.4}],
      "camera": cam([-0.75, -0.6, 2.25], [-0.88, 1.2, 2.2], 55, 2.2)}),
   ("Trent rushed you onto the boat.", {"set": "offshore_deck", "cast": [{"name": "Trent", "pos": [0.6, 1.2, DECK], "rot": -15, "expr": "smile", "arms": {"1": [-25, -70]}},
                                                                         {"name": "Eli", "pos": [-0.8, 1.0, DECK], "rot": 20}],
      "camera": cam([0, -3.4, 2.9], [-0.1, 1.1, 2.6], 40, 2.8)}),
   ("You skipped the checklist. Just once.", {"set": "offshore_deck", "props": [{"type": "box", "name": "table", "pos": [0, 0.3, DECK + 0.8], "size": [1.3, 0.9, 0.08], "color": "#5A4232"},
                                                                                  {"type": "paper", "pos": [0, 0.25, DECK + 0.85], "size": [0.45, 0.6], "lines": CHECKLIST}],
      "camera": cam([0.15, -0.55, DECK + 1.75], [0, 0.25, DECK + 0.85], 45, 2.8)}),
   ("The clip wasn't locked.", {"set": "underwater", "set_args": {"density": 0.05}, "props": [
      {"type": "box", "name": "harness_strap", "pos": [0, 0.6, -1.0], "size": [0.12, 0.04, 1.2], "color": "#2B2B2B", "rot": [0, 12, 0]},
      {"type": "box", "name": "clip_body", "pos": [0.05, 0.56, -1.05], "size": [0.12, 0.05, 0.2], "color": "#E0B320", "bevel": 0.02, "rot": [0, 12, 0]},
      {"type": "box", "name": "clip_gate_open", "pos": [0.13, 0.55, -0.98], "size": [0.03, 0.03, 0.14], "color": "#C99A18", "rot": [0, 50, 0]},
      {"type": "text", "text": "UNLOCKED", "pos": [0.05, 0.3, -0.6], "size": 0.08, "color": "#FF4A3D", "emit": 2.0},
      {"type": "light", "light": "SPOT", "name": "work_light", "pos": [0.4, 0.0, -0.6], "rot": [60, 0, 35], "energy": 120, "color": "#FFE7C0", "size": 0.1}],
      "bubbles": 6, "seed": 3, "camera": cam([0.25, 0.05, -0.85], [0.05, 0.56, -1.0], 50, 2.0)}),
   ("Forty minutes searching blind in the mud.", {"set": "underwater", "set_args": {"density": 0.12}, "divers": [{"name": "Eli", "pos": [0.2, 0.6, -1.9], "rot": [0, 28, 0], "arms": {"1": [-10, -90], "-1": [10, -90]}}],
      "bubbles": 16, "seed": 9, "camera": cam([2.4, -3.0, -0.6], [0.1, 0.6, -1.1], 32, 3.0)}),
   ("They docked a full day's pay.", {"set": "kitchen_night", "props": [{"type": "paper", "pos": [0, 0.35, 0.79], "rot": [-90, 0, 5], "size": [0.5, 0.66],
      "lines": [["PAY STATEMENT", 0.05, "#1B1B1B"], ["Hours: 72", 0.035, "#333333"], ["Deduction", 0.035, "#C8201E"], ["- $200.00", 0.08, "#C8201E"]]}],
      "camera": cam([0.1, -0.45, 1.7], [0, 0.35, 0.8], 45, 2.8)}),
   ("That night, Hank calls.", {"set": "bedroom_night", "props": [{"type": "phone", "pos": [0, 0, 1.5], "scale": 1.25, "lines": phone_call("HANK")}],
      "camera": cam([0, -3.0, 1.5], [0, 0, 1.5], 50, 4)}),
   ("What did you skip?", {"set": "kitchen_night", "cast": [{"name": "Hank", "pos": [0, 1.0, 0], "expr": "frown"}],
      "camera": cam([0.05, -0.5, 1.9], [0, 1.0, 1.86], 55, 1.8)}),
   ("The checklist.", {"set": "bedroom_night", "cast": [{"name": "Eli", "pos": [0, 1.0, 0], "expr": "frown"}],
      "props": [{"type": "light", "light": "AREA", "name": "screen_glow", "pos": [0.1, 0.2, 2.0], "rot": [90, 0, 0], "energy": 18, "color": "#7FB2FF", "size": 0.5},
                {"type": "light", "light": "AREA", "name": "warm_fill", "pos": [-0.8, 0.3, 2.3], "rot": [80, 0, -40], "energy": 40, "color": "#FFD8A8", "size": 0.8}],
      "camera": cam([-0.2, -0.4, 1.96], [0, 1.0, 1.92], 55, 1.8)}),
   ("Then you know what to fix.", {"set": "kitchen_night", "cast": [{"name": "Hank", "pos": [0, 1.0, 0], "expr": "smile"}],
      "camera": cam([0.25, -0.6, 1.88], [0, 1.0, 1.84], 50, 1.8)}),
   ("He tapes it inside his gear bag.", {"set": "offshore_deck", "cast": [{"name": "Eli", "pos": [0.35, 1.1, DECK], "rot": -10, "arms": {"1": [0, -70], "-1": [0, -70]}}],
      "props": [{"type": "box", "name": "gear_bag", "pos": [0.3, 0.45, DECK + 0.95], "size": [0.8, 0.45, 0.42], "color": "#22262B", "bevel": 0.08},
                {"type": "paper", "pos": [0.3, 0.2, DECK + 1.25], "rot": [-20, 0, 0], "size": [0.36, 0.48], "lines": CHECKLIST_DONE}],
      "camera": cam([0.2, -1.6, DECK + 2.0], [0.3, 0.4, DECK + 1.3], 45, 2.2)}),
   ("He never skips it again.", {"set": "offshore_deck", "set_args": {"time": "sunrise"}, "cast": [{"name": "Eli", "pos": [0, 0.8, DECK], "rot": -8, "expr": "smile"}],
      "camera": cam([-0.25, -1.1, DECK + 1.97], [0, 0.8, DECK + 1.92], 60, 1.8)}),
   ("Full story on the channel.", END),
  ],
 },
}

for key, s in SHORTS.items():
    for narr, _ in s["shots"]:
        assert len(narr.split()) <= 8, narr
    spec = {"id": key, "channel": "every-level-stories", "title": s["title"], "description": s["description"], "tags": s["tags"],
            "shots": [{"narration": n, "scene": sc} for n, sc in s["shots"]]}
    json.dump(spec, open(os.path.join(HERE, key + ".json"), "w"), indent=1)
    print("wrote", key, len(s["shots"]), "shots")
