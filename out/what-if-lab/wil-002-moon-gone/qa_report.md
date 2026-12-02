# QA report: video.mp4

**PASS**

| check | result | value | limit |
|---|---|---|---|
| video codec h264 | PASS | h264 | h264 |
| profile High | PASS | High | High |
| pix_fmt yuv420p | PASS | yuv420p | yuv420p |
| colour tags bt709 | PASS | bt709/bt709/bt709/tv | bt709 x3, tv |
| resolution | PASS | 1080x1920 | 1080x1920 |
| frame rate 60/1 | PASS | r=60/1 avg=60/1 | 60/1 |
| frame count | PASS | 1483 frames, duration 24.7167s -> 1483.0, timeline 1483 | |n - dur*60| <= 1 |
| audio aac 48 kHz stereo | PASS | aac 48000 Hz 2 ch | aac 48000 2 |
| audio/video length | PASS | a=24.716s v=24.717s | <= 50 ms |
| loudness | PASS | -14.0 LUFS | -14.0 +/- 1 |
| true peak | PASS | -1.5 dBTP | <= -1.0 |
| no black frames | PASS | 0 segment(s) [] | 0 (> 0.1 s) |
| no freeze | PASS | 0 segment(s) [] | none > 1.0 s |
| duplicate frames | PASS | 0.00 % (0 of 1483) | <= 0.5 % (max pixel diff <= 2) |
| caption safe zone | PASS | 77 boxes, 0 outside | y 288-1344, x 86-994 |
| caption words never touch | PASS | 0 overlapping word pairs, tightest gap 6.2 px | 0 overlaps (every frame) |
