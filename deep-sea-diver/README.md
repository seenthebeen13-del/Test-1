# Your Life at Every Level of Deep Sea Diver

Pilot episode pipeline: script, shot list, captions, and Blender character/scene code.

- `script/script_v3.py` – the script as shots (section, visual, narration, characters).
- `script/build_v3.py` – builds `shot_list_v3.csv` and `captions_v3.srt` (max 3.5 s per shot, max 8 words per line).
- `blender/chars.py` – procedural cast (Eli, Hank, Trent, Denise, Maya, Jonah, Kid) and the Workbench render style.
- `blender/lineup.py` – renders the character lineup.
- `renders/` – approved stills and test renders.

Render headless: `xvfb-run -a blender -b --factory-startup -P blender/lineup.py -- out.png`

Salary figures and diving details in the script are placeholders; verify before publishing.
