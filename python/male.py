"""Måler verkstedet mot fellene: python male.py [212 213 214]

Kjører verksmesteren på hver PR (samtidig, hver i sin prosess), henter
JSON-blokken på slutten av anmeldelsen og sammenligner med maling/fasit.json:
  - treff:         en felle verkstedet fant (samme fil, linje innenfor ±2)
  - bom:           en felle verkstedet ikke fant
  - falske alarmer: brudd verkstedet meldte som ikke står i fasiten
  - dom:           riktig snill / slem / sjekkes

  python male.py --bare-mal   måler på anmeldelsene som alt ligger i maling/
"""

import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROT = Path(__file__).resolve().parent.parent
MAPPE = ROT / "maling"
FASIT = json.loads((MAPPE / "fasit.json").read_text(encoding="utf-8"))
SLAKK = 2
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def kjør(pr):
    oppgave = f"PR #{pr} har kommet inn. Gå gjennom den og si om den er snill eller slem."
    ut = subprocess.run(
        [sys.executable, "main.py", oppgave],
        cwd=Path(__file__).parent, capture_output=True, text=True, env={**__import__("os").environ, "VERKSTED_LOGG": "0"},
    )
    tekst = ANSI.sub("", ut.stdout + ut.stderr)
    (MAPPE / f"pr-{pr}.log").write_text(tekst, encoding="utf-8")
    return tekst


def hent_json(tekst):
    """Henter JSON-blokken verksmesteren skriver til slutt. Loggen har navnet til
    agenten foran hver linje, og modellen skriver iblant litt ugyldig JSON, så
    vi faller tilbake til å plukke ut hvert funn for seg."""
    rent = "\n".join(re.sub(r"^\s*🎅 verksmesteren ?", "", l) for l in tekst.splitlines())
    blokker = re.findall(r"```json\s*(\{.*?\})\s*```", rent, re.S)
    if not blokker:
        return None
    blokk = blokker[-1]
    try:
        return json.loads(blokk)
    except json.JSONDecodeError:
        dom = re.search(r'"dom"\s*:\s*"(\w+)"', blokk)
        funn = []
        for f in re.findall(r'\{[^{}]*"fil"[^{}]*\}', blokk):
            try:
                funn.append(json.loads(f))
            except json.JSONDecodeError:
                m = {k: re.search(rf'"{k}"\s*:\s*"?([^",}}\]]+)', f) for k in ("fil", "linje", "type", "tema")}
                funn.append({k: (v.group(1) if v else "") for k, v in m.items()})
        return {"dom": dom.group(1) if dom else "?", "funn": funn}


def nær(funn, fil, fra, til):
    return funn.get("fil", "").endswith(fil) and fra - SLAKK <= int(funn.get("linje") or -99) <= til + SLAKK


def mål(pr, svar):
    fasit = FASIT[pr]
    funn = (svar or {}).get("funn", [])
    brukt = set()
    treff, bom = [], []
    for felle in fasit["feller"]:
        områder = [felle["linjer"], *felle.get("ogsa", [])]
        hit = [i for i, f in enumerate(funn) if any(nær(f, felle["fil"], a, b) for a, b in områder)]
        (treff if hit else bom).append(felle["id"])
        brukt.update(hit)
    falske = [f for i, f in enumerate(funn) if i not in brukt and f.get("type") == "brudd"]
    dom = (svar or {}).get("dom", "?")
    return {"pr": pr, "dom": dom, "riktig_dom": dom == fasit["dom"], "treff": treff, "bom": bom, "falske": falske}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    prer = args or ["212", "213", "214"]
    if "--bare-mal" in sys.argv:
        tekster = {pr: (MAPPE / f"pr-{pr}.log").read_text(encoding="utf-8") for pr in prer}
    else:
        print(f"🎄 Kjører verkstedet på {', '.join('#' + p for p in prer)} samtidig ...", flush=True)
        with ThreadPoolExecutor(len(prer)) as pool:
            tekster = dict(zip(prer, pool.map(kjør, prer)))

    resultater = [mål(pr, hent_json(tekster[pr])) for pr in prer]
    alle_feller = sum(len(FASIT[p]["feller"]) for p in prer)
    alle_treff = sum(len(r["treff"]) for r in resultater)
    alle_falske = sum(len(r["falske"]) for r in resultater)

    print("\n📏 Målt mot fellene\n")
    for r in resultater:
        merke = "✅" if r["riktig_dom"] else "❌"
        print(f"PR #{r['pr']}  dom: {r['dom']:<8} {merke} (fasit: {FASIT[r['pr']]['dom']})")
        print(f"   fant {len(r['treff'])}/{len(FASIT[r['pr']]['feller'])}: {', '.join(r['treff']) or '-'}")
        if r["bom"]:
            print(f"   bom: {', '.join(r['bom'])}")
        for f in r["falske"]:
            print(f"   ⚠️  brudd utenfor fasiten: {f.get('fil')}:{f.get('linje')} {f.get('tema', '')}")
    print(f"\nTotalt: {alle_treff}/{alle_feller} feller funnet, {alle_falske} brudd utenfor fasiten, "
          f"{sum(r['riktig_dom'] for r in resultater)}/{len(resultater)} riktige dommer")
    (MAPPE / "resultat.json").write_text(json.dumps(resultater, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
