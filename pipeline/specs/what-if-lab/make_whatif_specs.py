#!/usr/bin/env python3
"""What If Lab Shorts, using the breakout "for 5 seconds" format (see business/NICHE_RESEARCH.md).

Facts used (well established; still worth a glance before posting):
  * Earth's centripetal acceleration toward the Sun is ~0.006 m/s^2, so 5 s without it shifts Earth only ~7 cm.
  * Sunlight takes about 8 min 20 s to reach Earth.
  * Changes in gravity also travel at the speed of light (confirmed by gravitational-wave observations).
  * Earth's surface at the equator moves about 1,000 mph (~1,670 km/h).
"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))

def cam(pos, target, lens=35, fstop=None):
    c = {"pos": pos, "target": target, "lens": lens}
    if fstop: c["fstop"] = fstop
    return c

YOU = lambda expr="neutral", pos=(0, 0, 0.02), rot=0, arms=None: {"name": "You", "as": "Jonah", "look": {"shirt": "#F2B233"}, "expr": expr,
                                                                  "pos": list(pos), "rot": rot, **({"arms": arms} if arms else {})}
SUN = {"type": "planet", "name": "sun", "pos": [-3.5, 22, 4], "radius": 3.2, "color": "#FFB43A", "glow": "#FFC24D"}
SUN_OFF = {"type": "planet", "name": "sun_off", "pos": [-3.5, 22, 4], "radius": 3.2, "color": "#151515"}
EARTH = {"type": "planet", "name": "earth", "pos": [1.6, 9, -1.4], "radius": 1.3, "color": "#1F5FA8", "land": "#3C8A44"}
SPACE_CAM = cam([0, -5, 0.4], [-0.6, 14, 0.8], 26)
END = {"set": "end_card", "set_args": {"channel_name": "WHAT IF", "sub": "LAB", "line1": "Follow for", "line2": "Part 2"}}

def text(t, pos, size, color="#FFFFFF", emit=2.0):
    return {"type": "text", "text": t, "pos": pos, "size": size, "color": color, "emit": emit}

SHORTS = {
 "sun_disappeared_5_seconds": {
  "title": "What If the Sun Disappeared for 5 Seconds? #shorts",
  "description": "The Sun vanishes for 5 seconds. Here's why you wouldn't even notice for 8 minutes.\n\nAnimated science explainer. #shorts #science #whatif",
  "tags": ["what if", "sun", "space", "science", "physics", "animation"],
  "shots": [
   ("The Sun vanishes for 5 seconds.", {"set": "space", "props": [SUN, EARTH], "camera": SPACE_CAM}),
   ("You wouldn't notice for 8 minutes.", {"set": "beach", "cast": [YOU("smile", rot=-15)], "camera": cam([0.6, -3.6, 1.7], [0, 0, 1.5], 40, 2.8)}),
   ("Sunlight takes about 8 minutes to reach us.", {"set": "space", "props": [SUN, EARTH, {"type": "beam", "a": [-2.2, 20.2, 3.2], "b": [1.0, 9.8, -0.9]},
                                                                             text("8 min 20 s", [0.6, 6, -2.9], 0.8, "#FFE27A")], "camera": SPACE_CAM}),
   ("So the sky stays bright.", {"set": "beach", "cast": [YOU("neutral", pos=(1.2, 0.5, 0.02), rot=-25)], "camera": cam([-1.5, -6, 1.3], [0.5, 2, 1.6], 30, 6)}),
   ("Gravity is the same story.", {"set": "space", "props": [SUN, EARTH, text("GRAVITY", [0.6, 6, -2.9], 0.8, "#9FD3F0")], "camera": SPACE_CAM}),
   ("Its pull also travels at light speed.", {"set": "space", "props": [SUN, EARTH, {"type": "beam", "a": [-2.2, 20.2, 3.2], "b": [1.0, 9.8, -0.9], "color": "#9FD3F0", "width": 0.04},
                                                                         text("SPEED OF LIGHT", [0.6, 6, -2.9], 0.55, "#9FD3F0")], "camera": SPACE_CAM}),
   ("Eight minutes later, everything goes dark.", {"set": "beach", "set_args": {"time": "dark"}, "cast": [YOU("shock", rot=-10)],
                                                  "props": [{"type": "light", "light": "AREA", "name": "dim_fill", "pos": [0.5, -2.5, 2.2], "rot": [70, 0, 0], "energy": 60, "color": "#8FA8FF", "size": 1}],
                                                  "camera": cam([0.4, -3.2, 1.8], [0, 0, 1.6], 45, 2.4)}),
   ("For five seconds, no sunlight anywhere.", {"set": "space", "props": [SUN_OFF, EARTH, text("NO SUNLIGHT", [0.6, 6, -2.9], 0.75, "#FF6B6B")], "camera": SPACE_CAM}),
   ("Then it switches back on.", {"set": "space", "props": [SUN, EARTH], "camera": cam([0, -3, 0.5], [-6, 20, 1.8], 40)}),
   ("Earth barely leaves its orbit.", {"set": "space", "props": [SUN, EARTH, {"type": "beam", "a": [1.6, 9, -1.4], "b": [3.4, 9.6, -1.0], "color": "#7CFFB0", "width": 0.05},
                                                                text("~7 cm off course", [0.6, 6, -2.9], 0.6, "#7CFFB0")], "camera": SPACE_CAM}),
   ("Five seconds is too short to matter.", {"set": "beach", "cast": [YOU("smile", rot=-15)], "camera": cam([0.6, -3.6, 1.7], [0, 0, 1.5], 40, 2.8)}),
   ("But what if it never came back?", {"set": "space", "props": [SUN_OFF, EARTH, text("PART 2?", [0.6, 6, -2.9], 0.9, "#FFE27A")], "camera": SPACE_CAM}),
   ("Follow for part two.", END),
  ],
 },
 "earth_stopped_spinning_5_seconds": {
  "title": "What If Earth Stopped Spinning for 5 Seconds? #shorts",
  "description": "Earth stops for 5 seconds. You don't. Here's what 1,000 mph does to everything.\n\nAnimated science explainer. #shorts #science #whatif",
  "tags": ["what if", "earth", "rotation", "science", "physics", "animation"],
  "shots": [
   ("Earth stops spinning for 5 seconds.", {"set": "space", "props": [{**EARTH, "pos": [0, 6, 0.4], "radius": 2.4}, text("STOP", [0, 3, 3.2], 0.9, "#FF4A3D")],
                                            "camera": cam([0, -4, 0.8], [0, 6, 0.8], 32)}),
   ("But you don't stop with it.", {"set": "beach", "cast": [YOU("shock", rot=-15)], "camera": cam([0.6, -3.4, 1.8], [0, 0, 1.6], 45, 2.4)}),
   ("At the equator, you're moving about 1,000 mph.", {"set": "space", "props": [{**EARTH, "pos": [0, 6, 0.4], "radius": 2.4},
                                                                                 {"type": "beam", "a": [-2.6, 4.2, 0.4], "b": [2.6, 4.2, 0.4], "color": "#FFE27A", "width": 0.05},
                                                                                 text("1,000 mph", [0, 3, 3.2], 0.8, "#FFE27A")], "camera": cam([0, -4, 0.8], [0, 6, 0.8], 32)}),
   ("The ground stops. You keep going.", {"set": "beach", "cast": [YOU("shock", pos=(0.6, 0.5, 0.9), rot=-60, arms={"1": [-140], "-1": [140]})],
                                          "camera": cam([-0.5, -4.5, 1.8], [0.3, 0.5, 1.8], 35, 4)}),
   ("Everything not bolted down flies east.", {"set": "beach", "props": [
        {"type": "box", "name": "cooler", "pos": [0.6, 0.5, 1.6], "size": [0.6, 0.4, 0.4], "color": "#D23A2C", "rot": [20, 35, 10]},
        {"type": "cylinder", "name": "umbrella_pole", "pos": [-0.5, 1.2, 2.2], "size": [0.03, 0.03, 0.9], "color": "#EEEEEE", "rot": [0, 70, 0]},
        {"type": "sphere", "name": "beach_ball", "pos": [1.4, -0.2, 2.6], "size": [0.25, 0.25, 0.25], "color": "#F2B233"},
        {"type": "box", "name": "towel", "pos": [-1.2, 0.3, 1.2], "size": [0.9, 0.5, 0.02], "color": "#2F77AA", "rot": [30, 10, 40]}],
                                               "camera": cam([0, -5, 1.6], [0.2, 0.5, 1.7], 32, 5)}),
   ("Oceans slam into the coastlines.", {"set": "beach", "props": [{"type": "cylinder", "name": "wave", "pos": [0, 4.2, 1.8], "size": [2.6, 2.6, 12], "color": "#1E7FB0", "rot": [0, 90, 0]},
                                                                  {"type": "cylinder", "name": "foam", "pos": [0, 2.7, 4.0], "size": [0.45, 0.45, 12], "color": "#EAF6FF", "rot": [0, 90, 0]}] +
                                                                 [{"type": "sphere", "name": f"spray{i}", "pos": [-3 + i * 0.75, 2.4, 4.3 + (i % 3) * 0.25], "size": [0.35, 0.35, 0.3], "color": "#F4FBFF"} for i in range(9)] + [
                                                                  {"name": "dummy"} if False else {"type": "box", "name": "towel2", "pos": [-1.2, -0.8, 0.04], "size": [0.8, 0.45, 0.02], "color": "#E05A5A"},
                                                                  {"type": "box", "name": "towel", "pos": [0.4, -0.4, 0.04], "size": [0.9, 0.5, 0.02], "color": "#2F77AA"}],
                                        "cast": [YOU("shock", pos=(0.3, -0.6, 0.02), rot=170, arms={"1": [-140], "-1": [140]})],
                                        "camera": cam([0, -5.5, 0.6], [0, 2.0, 2.2], 26, 6)}),
   ("The air keeps moving too.", {"set": "beach", "props": [{"type": "beam", "a": [-6, 0 + i * 0.6, 1 + i * 0.35], "b": [6, 0 + i * 0.6, 1 + i * 0.35], "color": "#EAF6FF", "width": 0.025} for i in range(6)],
                                  "camera": cam([0, -6, 1.8], [0, 1, 1.8], 32, 6)}),
   ("Winds faster than any hurricane.", {"set": "beach", "cast": [YOU("shock", pos=(0, 0.4, 0.02), rot=-20, arms={"1": [-120], "-1": [120]})],
                                        "props": [{"type": "beam", "a": [-5, -0.4 + i * 0.5, 0.6 + i * 0.4], "b": [5, -0.4 + i * 0.5, 0.6 + i * 0.4], "color": "#EAF6FF", "width": 0.02} for i in range(5)],
                                        "camera": cam([0.4, -4, 1.7], [0, 0.4, 1.6], 38, 3)}),
   ("Five seconds later, it spins again.", {"set": "space", "props": [{**EARTH, "pos": [0, 6, 0.4], "radius": 2.4}, text("SPINNING", [0, 3, 3.2], 0.8, "#7CFFB0")],
                                           "camera": cam([0, -4, 0.8], [0, 6, 0.8], 32)}),
   ("Too late for most of the planet.", {"set": "space", "props": [{**EARTH, "pos": [0, 6, 0.4], "radius": 2.4}] +
                                         [{"type": "sphere", "name": f"storm{i}", "pos": [-1.6 + i * 0.8, 3.9, 0.2 + (i % 2) * 0.9], "size": [0.6, 0.3, 0.4], "color": "#9AA3AD"} for i in range(5)],
                                         "camera": cam([0, -4, 0.8], [0, 6, 0.8], 32)}),
   ("Luckily, nothing can stop Earth like that.", {"set": "beach", "cast": [YOU("smile", rot=-15)], "camera": cam([0.6, -3.6, 1.7], [0, 0, 1.5], 40, 2.8)}),
   ("Should we turn off gravity next?", {"set": "space", "props": [{**EARTH, "pos": [0, 6, 0.4], "radius": 2.4}, text("GRAVITY OFF?", [0, 3, 3.2], 0.75, "#FFE27A")],
                                        "camera": cam([0, -4, 0.8], [0, 6, 0.8], 32)}),
   ("Follow for part two.", END),
  ],
 },
}

for key, s in SHORTS.items():
    for narr, _ in s["shots"]:
        assert len(narr.split()) <= 8, narr
    spec = {"id": key, "channel": "what-if-lab", "title": s["title"], "description": s["description"], "tags": s["tags"],
            "shots": [{"narration": n, "scene": sc} for n, sc in s["shots"]]}
    json.dump(spec, open(os.path.join(HERE, key + ".json"), "w"), indent=1)
    print("wrote", key, len(s["shots"]), "shots")
