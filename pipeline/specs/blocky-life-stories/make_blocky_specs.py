#!/usr/bin/env python3
"""Blocky Life Stories Shorts: original toy-block characters (no Roblox assets, names or logos).

lie_shrinks_you  hook 82 STRONG: "You shrink one inch every time you lie. Why does Max lose 9 inches before Friday?"
Blocky head height = 1.86 * scale. Town sidewalk top z = 0.06, grass z = 0.
"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))

def cam(pos, target, lens=35, fstop=None):
    c = {"pos": pos, "target": target, "lens": lens}
    if fstop: c["fstop"] = fstop
    return c

def B(name, look, **k):
    return {"name": name, "style": "blocky", "look": look, **k}

MAX = {"skin": "tan", "shirt": "#E0533D", "pants": "#2E3A4F", "hair": "#3A2A1E"}
MOM = {"skin": "tan", "shirt": "#5B8FD6", "pants": "#3A2F45", "hair": "#5A3A24"}
LILY = {"skin": "tan", "shirt": "#F2B233", "pants": "#7A4FA0", "hair": "#3A2A1E"}
KID2 = {"skin": "light", "shirt": "#3FA37A", "pants": "#2E3A4F", "hair": "#D8A64A"}
KID3 = {"skin": "dark", "shirt": "#7A4FA0", "pants": "#2E3A4F", "hair": "#1E1A17"}
END = {"set": "end_card", "set_args": {"channel_name": "BLOCKY LIFE", "sub": "STORIES", "line1": "Follow for", "line2": "more stories"}}

def kitchen_shot(max_scale, expr="neutral", mom_expr="frown", extra=None, camz=None, max_pos=(0.55, 1.0, 0)):
    hz = 1.86 * max_scale
    props = extra or []
    return {"set": "kitchen_dawn",
            "cast": [B("Max", MAX, pos=list(max_pos), rot=-25, scale=max_scale, expr=expr),
                     B("Mom", MOM, pos=[-0.75, 1.2, 0], rot=25, expr=mom_expr, arms={"1": [35, -80], "-1": [-35, -80]})],
            "props": props,
            "camera": cam([0.2, -3.2, camz or 1.6], [0, 1.0, 1.35], 38, 2.6)}

SHORTS = {
 "lie_shrinks_you": {
  "title": "In This Town, Every Lie Shrinks You 1 Inch #shorts",
  "description": "Every lie costs you an inch. Max loses 9 before Friday. Then his little sister lies for him.\n\nAnimated story. Characters and events are made up. #shorts #animation #story",
  "tags": ["animated story", "what if", "town rules", "blocky life stories", "lying"],
  "shots": [
   ("You shrink one inch every time you lie.", {"set": "town", "cast": [B("Max", MAX, pos=[0, 1.6, 0.06], rot=-10, expr="smile"),
                                                                       B("Ava", KID2, pos=[-1.3, 1.9, 0.06], rot=15), B("Leo", KID3, pos=[1.3, 1.9, 0.06], rot=-20, scale=0.8)],
                                               "camera": cam([0.3, -3.5, 1.5], [0, 2.0, 1.4], 30, 4)}),
   ("Why does Max lose 9 inches", kitchen_shot(1.0, "smile")),
   ("before Friday?", {"set": "kitchen_dawn", "cast": [B("Max", MAX, pos=[0.3, -0.5, 0], scale=0.35, expr="shock")],
                       "camera": cam([0.4, -1.9, 0.6], [0.3, -0.5, 0.45], 40, 2.0)}),
   ("Monday: he says he did his homework.", kitchen_shot(1.0, "smile")),
   ("One inch gone.", kitchen_shot(0.95, "neutral")),
   ("Tuesday: the dog ate it.", kitchen_shot(0.9, "smile", extra=[{"type": "dog", "pos": [0.9, -0.5, 0], "rot": -35}])),
   ("Wednesday: he was sick.", kitchen_shot(0.82, "frown")),
   ("By Friday, he's the size of a cat.", kitchen_shot(0.4, "shock", mom_expr="shock", camz=1.1, max_pos=(0.45, -0.45, 0))),
   ("Then his little sister lies to cover him.", {"set": "kitchen_dawn", "cast": [B("Lily", LILY, pos=[-0.2, -0.4, 0], rot=10, scale=0.62, expr="smile"),
                                                                                  B("Max", MAX, pos=[0.55, -0.5, 0], rot=-20, scale=0.4, expr="shock")],
                                                 "camera": cam([0.2, -3.0, 1.0], [0.15, -0.45, 0.75], 38, 2.4)}),
   ("Lily shrinks too.", {"set": "kitchen_dawn", "cast": [B("Lily", LILY, pos=[-0.2, -0.4, 0], rot=10, scale=0.5, expr="shock"),
                                                          B("Max", MAX, pos=[0.55, -0.5, 0], rot=-20, scale=0.4, expr="frown")],
                          "camera": cam([0.2, -2.8, 0.9], [0.15, -0.45, 0.65], 38, 2.4)}),
   ("Max can't let her pay for him.", {"set": "kitchen_dawn", "cast": [B("Max", MAX, pos=[0.3, -0.5, 0], scale=0.4, expr="frown")],
                                      "camera": cam([0.35, -1.7, 0.75], [0.3, -0.5, 0.7], 45, 2.0)}),
   ("He tells Mom everything. Every lie.", kitchen_shot(0.4, "frown", mom_expr="neutral", camz=1.1, max_pos=(0.45, -0.45, 0))),
   ("And they both grow back. Every inch.", {"set": "kitchen_dawn", "cast": [B("Max", MAX, pos=[0.45, 1.0, 0], rot=-20, expr="smile"),
                                                                            B("Lily", LILY, pos=[-0.35, 1.1, 0], rot=15, scale=0.72, expr="smile"),
                                                                            B("Mom", MOM, pos=[-1.1, 1.4, 0], rot=25, expr="smile")],
                                             "camera": cam([0.1, -3.4, 1.6], [-0.2, 1.1, 1.3], 34, 3)}),
   ("Would you last one day here?", {"set": "town", "set_args": {"time": "evening"},
                                     "cast": [B("Max", MAX, pos=[0, 1.6, 0.06], rot=-10, expr="smile")],
                                     "camera": cam([0.4, -3.0, 1.9], [0, 1.6, 1.7], 40, 2.8)}),
   ("Follow for more stories.", END),
  ],
 },
}

AVA = {"skin": "light", "shirt": "#3FA37A", "pants": "#2E3A4F", "hair": "#D8A64A"}
AVA_OLD = {**AVA, "hair": "#C9C9C9"}
GRANDMA = {"skin": "light", "shirt": "#B56A8E", "pants": "#4A3A4A", "hair": "#E6E6E6"}
GLASSES = lambda x, y, z: [{"type": "box", "name": "glasses_l", "pos": [x - 0.13, y - 0.33, z], "size": [0.17, 0.02, 0.12], "color": "#1B1B1B", "bevel": 0.02},
                           {"type": "box", "name": "glasses_r", "pos": [x + 0.13, y - 0.33, z], "size": [0.17, 0.02, 0.12], "color": "#1B1B1B", "bevel": 0.02}]
SHORTS["temper_ages_you"] = {
  "title": "In This Town, Losing Your Temper Costs a Year #shorts",
  "description": "Every tantrum ages you a year. Ava is 12 and looks 90. Grandma knows the way back.\n\nAnimated story. Characters and events are made up. #shorts #animation #story",
  "tags": ["animated story", "town rules", "anger", "blocky life stories", "what if"],
  "shots": [
   ("In your town, every tantrum costs a year.", {"set": "town", "cast": [B("Ava", AVA, pos=[0, 1.6, 0.06], rot=-10, expr="frown"), B("Leo", KID3, pos=[1.3, 1.9, 0.06], rot=-20, scale=0.8, expr="smile")],
                                                 "camera": cam([0.3, -3.5, 1.5], [0.3, 2.0, 1.4], 30, 4)}),
   ("Why is Ava 90", {"set": "town", "cast": [B("Ava", AVA_OLD, pos=[0, 1.6, 0.06], rot=-10, expr="frown")], "props": GLASSES(0, 1.6, 1.98),
                      "camera": cam([0.1, -0.9, 1.97], [0, 1.6, 1.9], 45, 2.2)}),
   ("when she's only 12?", {"set": "town", "cast": [B("Ava", AVA_OLD, pos=[0, 1.6, 0.06], rot=-10, expr="shock")], "props": GLASSES(0, 1.6, 1.98) + [
                            {"type": "text", "text": "AGE 12", "pos": [0.9, 1.2, 2.5], "size": 0.22, "color": "#FFE27A", "emit": 2.0}],
                            "camera": cam([0.3, -1.6, 2.0], [0.2, 1.6, 2.0], 40, 2.4)}),
   ("Monday: her brother eats her cereal.", {"set": "kitchen_dawn", "cast": [B("Ava", AVA, pos=[-0.6, 1.1, 0], rot=25, expr="frown"), B("Leo", KID3, pos=[0.6, 1.0, 0], rot=-25, scale=0.85, expr="smile")],
                                            "props": [{"type": "box", "name": "cereal", "pos": [0.35, 0.45, 1.03], "size": [0.32, 0.12, 0.5], "color": "#E8A13A"}],
                                            "camera": cam([0.1, -3.0, 1.6], [0, 1.0, 1.35], 38, 2.6)}),
   ("She explodes. One year gone.", {"set": "kitchen_dawn", "cast": [B("Ava", AVA, pos=[0, 1.0, 0], expr="shock", arms={"1": [-150], "-1": [150]})],
                                    "props": [{"type": "text", "text": "+1 YEAR", "pos": [0, 0.6, 2.55], "size": 0.22, "color": "#FF6B6B", "emit": 2.0}],
                                    "camera": cam([0.1, -2.6, 1.7], [0, 1.0, 1.6], 38, 2.4)}),
   ("Tuesday: she loses a video game.", {"set": "bedroom_night", "cast": [B("Ava", AVA, pos=[0, 1.0, 0], rot=-10, expr="frown", arms={"1": [0, -70], "-1": [0, -70]})],
                                        "props": [{"type": "box", "name": "controller", "pos": [0, 0.55, 1.15], "size": [0.3, 0.12, 0.08], "color": "#1B1B1B", "bevel": 0.03},
                                                  {"type": "light", "light": "AREA", "name": "screen_glow", "pos": [0, -0.6, 1.8], "rot": [90, 0, 0], "energy": 80, "color": "#7FB2FF", "size": 0.8}],
                                        "camera": cam([0.2, -2.2, 1.7], [0, 1.0, 1.5], 40, 2.4)}),
   ("Five more years.", {"set": "bedroom_night", "cast": [B("Ava", {**AVA, "hair": "#BFAF8E"}, pos=[0, 1.0, 0], rot=-10, expr="shock")],
                         "props": [{"type": "text", "text": "+5 YEARS", "pos": [0, 0.6, 2.55], "size": 0.22, "color": "#FF6B6B", "emit": 2.0},
                                   {"type": "light", "light": "AREA", "name": "screen_glow", "pos": [0, -0.6, 1.8], "rot": [90, 0, 0], "energy": 80, "color": "#7FB2FF", "size": 0.8}],
                         "camera": cam([0.1, -1.0, 1.95], [0, 1.0, 1.9], 45, 2.2)}),
   ("By Friday, her hair is gray.", {"set": "bedroom_night", "cast": [B("Ava", AVA_OLD, pos=[0, 1.0, 0], rot=-10, expr="frown")], "props": GLASSES(0, 1.0, 1.98),
                                    "camera": cam([0.1, -1.0, 1.97], [0, 1.0, 1.9], 45, 2.2)}),
   ("Her friends don't recognize her.", {"set": "town", "cast": [B("Ava", AVA_OLD, pos=[-0.7, 1.6, 0.06], rot=30, expr="frown"),
                                                                B("Max", MAX, pos=[0.6, 1.7, 0.06], rot=-30, expr="shock"), B("Leo", KID3, pos=[1.4, 1.9, 0.06], rot=-30, scale=0.8, expr="shock")],
                                        "props": GLASSES(-0.7, 1.6, 1.98), "camera": cam([0.2, -3.3, 1.6], [0.2, 1.8, 1.4], 32, 3.5)}),
   ("Then Grandma tells her the secret.", {"set": "kitchen_dawn", "cast": [B("Grandma", GRANDMA, pos=[-0.5, 1.1, 0], rot=25, expr="smile"),
                                                                          B("Ava", AVA_OLD, pos=[0.55, 1.0, 0], rot=-25, expr="neutral")],
                                          "props": GLASSES(0.55, 1.0, 1.98), "camera": cam([0.1, -2.8, 1.7], [0, 1.0, 1.5], 38, 2.6)}),
   ("Every calm breath gives a day back.", {"set": "kitchen_dawn", "cast": [B("Grandma", GRANDMA, pos=[0, 1.0, 0], expr="smile")],
                                           "camera": cam([0.05, -0.9, 1.95], [0, 1.0, 1.88], 45, 2.0)}),
   ("Breathe in. Breathe out. Every single day.", {"set": "town", "set_args": {"time": "evening"}, "cast": [B("Ava", {**AVA, "hair": "#D9C9A0"}, pos=[0, 1.6, 0.06], rot=-10, expr="smile")],
                                                  "camera": cam([0.3, -2.4, 1.9], [0, 1.6, 1.8], 40, 2.6)}),
   ("By summer, she's twelve again.", {"set": "town", "cast": [B("Ava", AVA, pos=[0, 1.6, 0.06], rot=-10, expr="smile"),
                                                              B("Max", MAX, pos=[1.1, 1.8, 0.06], rot=-25, expr="smile"), B("Leo", KID3, pos=[-1.1, 1.9, 0.06], rot=20, scale=0.8, expr="smile")],
                                      "camera": cam([0.3, -3.5, 1.5], [0, 2.0, 1.4], 30, 4)}),
   ("How old would you be right now?", {"set": "town", "set_args": {"time": "evening"}, "props": [{"type": "text", "text": "HOW OLD WOULD YOU BE?", "pos": [0, 0, 2.2], "size": 0.3, "color": "#FFFFFF", "emit": 2.0}],
                                       "camera": cam([0, -4, 2.0], [0, 1.5, 2.0], 35, 6)}),
   ("Follow for more stories.", END),
  ],
}

for key, s in SHORTS.items():
    for narr, _ in s["shots"]:
        assert len(narr.split()) <= 8, narr
    spec = {"id": key, "channel": "blocky-life-stories", "title": s["title"], "description": s["description"], "tags": s["tags"],
            "shots": [{"narration": n, "scene": sc} for n, sc in s["shots"]]}
    json.dump(spec, open(os.path.join(HERE, key + ".json"), "w"), indent=1)
    print("wrote", key, len(s["shots"]), "shots")
