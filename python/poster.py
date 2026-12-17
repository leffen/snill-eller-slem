"""Poster verkstedets anmeldelse som ekte PR-kommentarer via GitHub-API (nivå 3).

  python poster.py <pr-nr i data/> <github-pr-url>   [--tørt]

Leser JSON-blokken verksmesteren skrev til slutt (maling/pr-<nr>.log), og lager
én review: dommen i hovedteksten, og hvert funn som en kommentar på fil og linje.
GitHub godtar bare kommentarer på linjer som er med i diffen, så funn utenfor
diffen havner i hovedteksten i stedet for at hele reviewen blir avvist.
Bruker `gh api`, så innloggingen er den gh har (GH_TOKEN for en annen konto).
"""

import json
import re
import subprocess
import sys
from pathlib import Path

from male import hent_json
from verktoy import _les_diffen

ROT = Path(__file__).resolve().parent.parent
PREFIKS = "data/repo/"  # PR-en i forken legger Ønskelisten under data/repo/
MERKE = {"brudd": "🔴 Må fikses", "vet_ikke": "🟡 Et menneske må sjekke", "forslag": "💡 Forslag (smak, ikke krav)"}
DOM = {"slem": "🔴 SLEM", "snill": "🟢 SNILL", "sjekkes": "🟡 SJEKKES TO GANGER"}


def linjer_i_diffen(nr):
    """{fil: {linjenumre som finnes på høyre side av diffen}}"""
    ut = {}
    for f in _les_diffen(nr):
        tall = set()
        for l in f["linjer"]:
            m = re.match(r"^[+ ]\s*(\d+) \|", l)
            if m:
                tall.add(int(m.group(1)))
        ut[f["fil"]] = tall
    return ut


def lag_review(nr):
    logg = (ROT / "maling" / f"pr-{nr}.log").read_text(encoding="utf-8")
    svar = hent_json(logg) or {"dom": "?", "funn": []}
    dom_linje = next((re.sub(r"^\s*🎅 verksmesteren ", "", l) for l in logg.splitlines() if "## Dom" in l), "")
    gyldige = linjer_i_diffen(str(nr))
    kommentarer, utenfor = [], []
    for f in svar["funn"]:
        fil, linje = f.get("fil", ""), int(f.get("linje") or 0)
        tekst = f"**{MERKE.get(f.get('type'), f.get('type'))}**: {f.get('tema', '')}"
        if linje in gyldige.get(fil, set()):
            kommentarer.append({"path": PREFIKS + fil, "line": linje, "side": "RIGHT", "body": tekst})
        else:
            utenfor.append(f"- `{fil}:{linje}` {tekst}")
    kropp = (
        f"## 🎅 Nisseverkstedet: {DOM.get(svar['dom'], svar['dom'])}\n\n{dom_linje.replace('## ', '')}\n\n"
        f"{len(kommentarer)} funn står som kommentarer i koden."
        + ("\n\n### Funn utenfor diffen\n" + "\n".join(utenfor) if utenfor else "")
        + "\n\n_Laget av sikkerhets-, lesbarhets-, test- og kontrollnissen. Hele anmeldelsen ligger i `maling/pr-"
        + f"{nr}.log`._"
    )
    return {"event": "COMMENT", "body": kropp, "comments": kommentarer}


def main():
    nr, url = sys.argv[1], sys.argv[2]
    m = re.match(r"https://github\.com/([^/]+/[^/]+)/pull/(\d+)", url)
    if not m:
        sys.exit("Oppgi PR-en som https://github.com/eier/repo/pull/1")
    review = lag_review(nr)
    if "--tørt" in sys.argv:
        print(json.dumps(review, ensure_ascii=False, indent=2))
        return
    ut = subprocess.run(["gh", "api", f"repos/{m.group(1)}/pulls/{m.group(2)}/reviews", "--input", "-"],
                        input=json.dumps(review), capture_output=True, text=True)
    if ut.returncode:
        sys.exit(f"GitHub sa nei: {ut.stderr or ut.stdout}")
    print(f"🎅 Postet {len(review['comments'])} kommentarer: {json.loads(ut.stdout)['html_url']}")


if __name__ == "__main__":
    main()
