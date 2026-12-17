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


def lag_google(tekst, stemme, fil):
    for forsøk in range(4):
        try:
            return _lag_google(tekst, stemme, fil)
        except Exception as e:
            print(f"   ⟳ {fil.name}: {e}", flush=True)
            if forsøk == 3: raise


def _lag_google(tekst, stemme, fil):
    """Google Cloud Text-to-Speech, med innloggingen fra gcloud. Prosjektet som
    betaler, står i GCP_PROSJEKT i .env (Text-to-Speech API må være slått på)."""
    import base64
    # GCLOUD_KONFIG=privat bruker en egen gcloud-konfigurasjon (f.eks. en privat konto)
    # uten å bytte den aktive konfigurasjonen i resten av terminalen.
    miljø = {**os.environ, "CLOUDSDK_ACTIVE_CONFIG_NAME": os.environ.get("GCLOUD_KONFIG", "")} if os.environ.get("GCLOUD_KONFIG") else None
    token = subprocess.check_output(["gcloud", "auth", "print-access-token"], text=True, env=miljø).strip()
    if "/" in stemme:  # "gemini-2.5-pro-tts/Charon": Gemini-TTS, styrt med stilprompt fra manus
        modell, navn = stemme.split("/")
        kropp = {"input": {"text": tekst, "prompt": manus.get("stilprompt", "")},
                 "voice": {"languageCode": "nb-NO", "name": navn, "model_name": modell},
                 "audioConfig": {"audioEncoding": "MP3"}}
    else:
        kropp = {"input": {"text": tekst}, "voice": {"languageCode": "nb-NO", "name": stemme},
                 "audioConfig": {"audioEncoding": "MP3", "speakingRate": float(os.environ.get("TALEFART", "1.05"))}}
    req = urllib.request.Request("https://texttospeech.googleapis.com/v1/text:synthesize", method="POST",
        data=json.dumps(kropp).encode(), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                                                  "x-goog-user-project": os.environ["GCP_PROSJEKT"]})
    with urllib.request.urlopen(req, timeout=120) as svar:
        fil.write_bytes(base64.b64decode(json.loads(svar.read())["audioContent"]))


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
from concurrent.futures import ThreadPoolExecutor


def én(scene):
    fil = LYD / f"{scene['id']}.mp3"
    nøkkel = hashlib.sha1(f"{stemme}|{manus.get('stilprompt','')}|{scene['tale']}".encode()).hexdigest()
    merke = LYD / f"{scene['id']}.sha"
    if not fil.exists() or not merke.exists() or merke.read_text() != nøkkel:
        print(f"🎙️  {scene['id']} ...", flush=True)
        (lag_google if manus.get("tts") == "google" else lag)(scene["tale"], stemme, fil)
        merke.write_text(nøkkel)
    return scene["id"], round(varighet(fil), 3)


with ThreadPoolExecutor(5) as pool:
    ut.update(dict(pool.map(én, manus["scener"])))
(LYD / "varighet.json").write_text(json.dumps(ut, indent=2))
print(json.dumps(ut, indent=2), f"\nTotalt tale: {sum(ut.values()):.1f} s", file=sys.stderr)
