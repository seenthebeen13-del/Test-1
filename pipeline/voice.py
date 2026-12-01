#!/usr/bin/env python3
"""Make one narration clip per shot and record their lengths.

  python3 voice.py <spec.json> <out_dir> [--provider elevenlabs|files|espeak] [--files-dir DIR]

Providers
  elevenlabs  ElevenLabs text-to-speech API. The key is injected by the session's network proxy for
              api.elevenlabs.io (saved once through Claude's secure credential form), so this script
              sends a placeholder key. Voice id comes from the channel config.
  files       Use existing per-line MP3s named line_01.mp3, line_02.mp3, ... (e.g. made with vidIQ).
  espeak      Free robotic placeholder for testing timing only. Never publish it.

Writes <out_dir>/line_XX.wav and <out_dir>/timings.json  ([{"shot": 1, "seconds": 2.41}, ...]).
"""
import json, os, subprocess, sys, urllib.request

def dur(path):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).strip())

def to_wav(src, dst):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-ar", "44100", "-ac", "2", dst], check=True)

def elevenlabs(text, voice_id, out_mp3, model="eleven_multilingual_v2"):
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128",
        data=json.dumps({"text": text, "model_id": model,
                         "voice_settings": {"stability": 0.45, "similarity_boost": 0.8, "style": 0.25}}).encode(),
        headers={"xi-api-key": "placeholder-injected-by-proxy", "Content-Type": "application/json", "Accept": "audio/mpeg"})
    with urllib.request.urlopen(req, timeout=120) as r, open(out_mp3, "wb") as f:
        f.write(r.read())

def main():
    a = sys.argv[1:]
    spec_path, out = a[0], a[1]
    provider = a[a.index("--provider") + 1] if "--provider" in a else None
    files_dir = a[a.index("--files-dir") + 1] if "--files-dir" in a else None
    spec = json.load(open(spec_path))
    ch = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "channels", spec["channel"] + ".json")))
    provider = provider or ch.get("voice", {}).get("provider", "espeak")
    os.makedirs(out, exist_ok=True)
    timings = []
    for i, shot in enumerate(spec["shots"], 1):
        line = shot.get("narration", "").strip()
        wav = os.path.join(out, f"line_{i:02d}.wav")
        if not line:
            timings.append({"shot": i, "seconds": 0.0}); continue
        if provider == "elevenlabs":
            mp3 = wav[:-4] + ".mp3"
            if not os.path.exists(mp3):
                elevenlabs(line, ch["voice"]["voice_id"], mp3)
            to_wav(mp3, wav)
        elif provider == "files":
            to_wav(os.path.join(files_dir, f"line_{i:02d}.mp3"), wav)
        else:
            raw = wav[:-4] + "_raw.wav"
            subprocess.run(["espeak-ng", "-v", "en-us", "-s", "165", "-w", raw, line], check=True)
            to_wav(raw, wav)
        timings.append({"shot": i, "seconds": round(dur(wav), 3)})
    json.dump(timings, open(os.path.join(out, "timings.json"), "w"), indent=1)
    print(f"VOICE_OK {provider} {len(timings)} lines, {sum(t['seconds'] for t in timings):.1f}s of speech")

if __name__ == "__main__":
    main()
