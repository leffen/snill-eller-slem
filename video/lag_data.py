"""Lager data.js til videosiden: manus + varighet + utvalgte logglinjer + målingen."""
import json, re
from pathlib import Path
HER = Path(__file__).resolve().parent
MALING = HER.parent / "maling"
manus = json.loads((HER / "manus.json").read_text())
varighet = json.loads((HER / "lyd" / "varighet.json").read_text())

def logglinjer(pr, fra=1, til=None):
    linjer = []
    alle = (MALING / f"pr-{pr}.log").read_text().splitlines()
    for l in alle[fra - 1 : til]:
        if not l.strip() or l.startswith("🎄 ") and "kall til modellen" not in l:
            continue
        k = ""
        if re.search(r"## Dom", l): k = "dom"
        elif re.match(r"^\s*\S+ \w+ #{2,3} ", l): k = "overskrift"
        if re.fullmatch(r"\s*\S+ \w+(nissen|mesteren)\s*", l): continue
        if "```" in l or l.strip().startswith(('{"pr"', '"funn"')): continue
        linjer.append({"t": l[:150], "k": k})
    return linjer

logg = {}
for s in manus["scener"]:
    if s["type"] == "logg":
        logg[s["logg"]] = logglinjer(s["pr"], s.get("fra", 1), s.get("til"))
maling = json.loads((MALING / "resultat.json").read_text()) if (MALING / "resultat.json").exists() else []
data = {"scener": manus["scener"], "varighet": varighet, "logg": logg, "maling": maling, "pause": manus.get("pause", 0.7)}
(HER / "data.js").write_text("window.DATA = " + json.dumps(data, ensure_ascii=False) + ";\n")
print("data.js:", {k: len(v) for k, v in logg.items()}, "linjer")
