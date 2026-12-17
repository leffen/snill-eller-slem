"""Startpunktet: python main.py "oppgaven din" """

import os
import sys

from agent import MODELL, kjør_agent
from verksted import eksempel_oppgave, verksmester

if not os.environ.get("CLOUDFLARE_API_TOKEN"):
    sys.exit("Mangler CLOUDFLARE_ACCOUNT_ID og CLOUDFLARE_API_TOKEN i .env.")

oppgave = " ".join(sys.argv[1:]) or eksempel_oppgave
print(f"\n🎄 {oppgave}\n🧠 {MODELL} på Cloudflare Workers AI\n", flush=True)

kjør_agent(**verksmester, oppgave=oppgave)
