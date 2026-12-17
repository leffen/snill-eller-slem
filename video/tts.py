"""Lager fortellerstemmen med Cloudflare Workers AI (Deepgram Aura-2).

  python tts.py            leser manus.json, skriver lyd/<id>.mp3 og varighet til lyd/varighet.json
Bare scener med endret tekst lages på nytt (cache på tekst + stemme).
"""

import hashlib
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

HER = Path(__file__).resolve().parent
for env in (HER.parent / ".env", HER.parent.parent / ".env"):
    if env.exists():
        for linje in env.read_text().splitlines():
            if "=" in linje and not linje.strip().startswith("#"):
                k, v = linje.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip("\"'"))

MODELL = "@cf/deepgram/aura-2-en"
LYD = HER / "lyd"
LYD.mkdir(exist_ok=True)


def lag(tekst, stemme, fil):
    url = f"https://api.cloudflare.com/client/v4/accounts/{os.environ['CLOUDFLARE_ACCOUNT_ID']}/ai/run/{MODELL}"
    req = urllib.request.Request(url, method="POST", data=json.dumps({"text": tekst, "speaker": stemme, "encoding": "mp3"}).encode(), headers={
        "Authorization": f"Bearer {os.environ['CLOUDFLARE_API_TOKEN']}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as svar:
        fil.write_bytes(svar.read())


def varighet(fil):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(fil)]).strip())


manus = json.loads((HER / "manus.json").read_text())
stemme = manus.get("stemme", "orion")
ut = {}
for scene in manus["scener"]:
    fil = LYD / f"{scene['id']}.mp3"
    nøkkel = hashlib.sha1(f"{stemme}|{scene['tale']}".encode()).hexdigest()
    merke = LYD / f"{scene['id']}.sha"
    if not fil.exists() or not merke.exists() or merke.read_text() != nøkkel:
        print(f"🎙️  {scene['id']} ...", flush=True)
        lag(scene["tale"], stemme, fil)
        merke.write_text(nøkkel)
    ut[scene["id"]] = round(varighet(fil), 3)
(LYD / "varighet.json").write_text(json.dumps(ut, indent=2))
print(json.dumps(ut, indent=2), f"\nTotalt tale: {sum(ut.values()):.1f} s", file=sys.stderr)
