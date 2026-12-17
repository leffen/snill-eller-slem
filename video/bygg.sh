#!/usr/bin/env bash
# Bygger demovideoen: tale (Cloudflare) -> data.js -> React-bundle -> opptak (Playwright) -> mp4 (ffmpeg)
set -euo pipefail
cd "$(dirname "$0")"
PW=${PW:-/private/tmp/claude-501/s/892925058477/scratchpad/pw}
python3 tts.py
python3 lag_data.py
NODE_PATH=$PW/node_modules $PW/node_modules/.bin/esbuild app.jsx --bundle --minify --outfile=app.js --define:process.env.NODE_ENV='"production"' --loader:.jsx=jsx --jsx=automatic --log-level=warning
cp opptak.mjs $PW/opptak.mjs
(cd $PW && node opptak.mjs "$OLDPWD" "$OLDPWD/raa.webm")
START=$(cat raa.webm.start)
# Lydsporet: hver scene sin tale, fylt med stillhet til scenen er ferdig.
python3 - <<'PY'
import json
m=json.load(open("manus.json")); v=json.load(open("lyd/varighet.json")); p=m.get("pause",0.7)
with open("lyd/liste.txt","w") as f:
    for s in m["scener"]:
        f.write(f"file '{s['id']}.wav'\n")
import subprocess
for s in m["scener"]:
    dur=v[s["id"]]+s.get("ekstra",0)+p
    subprocess.run(["ffmpeg","-y","-v","error","-i",f"lyd/{s['id']}.mp3","-af",f"apad,atrim=0:{dur:.3f}","-ar","44100","-ac","1",f"lyd/{s['id']}.wav"],check=True)
PY
ffmpeg -y -v error -f concat -safe 0 -i lyd/liste.txt -c:a pcm_s16le lyd/tale.wav
ffmpeg -y -v error -ss "$START" -i raa.webm -i lyd/tale.wav -map 0:v -map 1:a -c:v libx264 -preset medium -crf 22 -pix_fmt yuv420p -r 30 -c:a aac -b:a 128k -shortest -movflags +faststart snill-eller-slem-demo.mp4
ffprobe -v error -show_entries format=duration,size -of default=nw=1 snill-eller-slem-demo.mp4
