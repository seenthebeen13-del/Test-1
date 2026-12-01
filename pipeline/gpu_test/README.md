# GPU quality test (run on your PC)

Renders one Every Level scene at 5 quality levels and times each, so we can pick the best quality your GPU can produce at 4 Shorts a day.

## Steps (Windows)
1. **Install Blender 4.x** from blender.org (4.0–4.2 recommended), and the latest NVIDIA driver for your GTX 970.
2. **Get the repo**: in the Claude desktop app, start a Claude Code session in `Documents\EveryLevel`, or download the branch
   `claude/gracious-babbage-cbie1w` of `seenthebeen13-del/Test-1` as a ZIP and unzip it into `Documents\EveryLevel`.
3. **Run** (adjust the Blender version in the path):
   ```
   cd Documents\EveryLevel\Test-1
   "C:\Program Files\Blender Foundation\Blender 4.2\blender.exe" -b --factory-startup -P pipeline\gpu_test\gpu_quality_test.py
   ```
4. Send me `pipeline\gpu_test\results\results.txt` and the 5 PNGs from that folder.

| Level | Engine | What it shows |
|---|---|---|
| 1_fast_eevee | EEVEE, 16 samples, 1080p | fastest usable |
| 2_current_eevee | EEVEE, 24 samples, 2× | what the cloud renders now |
| 3_high_eevee | EEVEE, 64 samples, 2× | cleanest real-time look |
| 4_cycles_preview | Cycles (GPU), 64 samples + denoise | real light bounces |
| 5_cycles_quality | Cycles (GPU), 256 samples + denoise | best quality, slowest |

The GTX 970 supports CUDA in Blender 4.x; OptiX may not be offered on that card, and the script falls back automatically.
