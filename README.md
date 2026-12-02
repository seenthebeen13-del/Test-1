# Render results: What If Lab batch 1 (2026-12-02)

Backup of files that are gitignored in the code branch (`out/`, `cache/`) and would be lost with the cloud
container. Code, scripts and docs live on `claude/confident-ramanujan-dxnud0`; this branch has no shared history.

| Folder | What |
|---|---|
| `out/what-if-lab/wil-001-black-hole/` | Black hole, draft profile (CPU, 24 spp), QA PASS 16/16 |
| `out/what-if-lab/wil-002-moon-gone/` | Moon gone, draft profile, QA PASS 16/16 |
| `out/what-if-lab/wil-003-awake-72h/` | Awake 72 h, draft profile, QA PASS 16/16 |
| `out/what-if-lab/wil-001-black-hole-final-cpu/` | Black hole at final-profile quality (512 spp, 1.5x oversize, CPU stills), QA PASS 16/16, plus `mix.wav` |
| `out/what-if-lab/compare/` | Covers strip, draft vs final comparison |
| `cache/renders/<key>/` | The 13 final-profile stills of the flagship (4.3 h of CPU) with job/render records |

Each video folder: `video.mp4` (1080x1920, 60 fps, H.264 High, BT.709, CRF 18, AAC 320k, -14 LUFS), `cover.jpg`,
`metadata.json` (titles, descriptions, hashtags, AI label; also used by `factory.ingest_stats` to join analytics),
`qa_report.md/json`, `contact_sheet.jpg`, `timeline.json`, `build_report.json`, `caption_boxes.json`.

## Restore into a checkout of the code branch
```bash
cd /home/user/Test-1                         # repo root (timeline.json stores absolute paths under this root)
git fetch origin renders/2026-12-02-batch1
git archive origin/renders/2026-12-02-batch1 out cache | tar -x
# re-edit the final-quality flagship without re-rendering (e.g. after a caption or label change):
/opt/sv/bin/python -m factory.build content/what-if-lab/wil-001-black-hole/script.yaml --recompose \
    --out out/what-if-lab/wil-001-black-hole-final-cpu
```
The three drafts have no render cache here (each re-renders on CPU in 15-40 min); their `video.mp4` files are final.
