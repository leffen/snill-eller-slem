# Handover: Snill eller slem, demovideo (17.12.2026, kl. 19:55)

Julehackaton javaBin, Gave I «Snill eller slem», Python. Videofrist **21:00**
(opplasting på https://javabin-julehackaton.pages.dev/info/opplasting, åpner 20:00).
**Brukeren skal godkjenne videoen før noe lastes opp.** Ingenting er pushet.

## Ferdig
- `python/`: verksmester + sikkerhets-, lesbarhets-, test- og kontrollnisse; parallelle
  verktøykall (tråder); `cloudflare.py` kjører modellen på Workers AI
  (`@cf/deepseek-ai/deepseek-v4.1-flash-1214`), ingen Anthropic-nøkkel.
- Måling: `python male.py --bare-mal` → 11/11 feller i #212 og #214, riktige dommer der.
  #213 gir «sjekkes to ganger» (fasit sier snill) – sagt ærlig i videoen.
- Video: `video/bygg.sh` = tale (`tts.py`) → `lag_data.py` → esbuild → `opptak.mjs`
  (CDP-screencast, **synlig Chrome-vindu**, `SYNLIG=1`) → ffmpeg.
  - `snill-eller-slem-demo.mp4` (19:34) er ENGELSK versjon (Cloudflare Aura-2).
  - Norsk versjon var under opptak 19:50–19:55 (`manus.json`, Google TTS
    `nb-NO-Chirp3-HD-Charon`, ~4:13). Hvis `bilde.mp4` er nyere enn demo-filen og
    demo-filen ikke ble oppdatert: kjør bare siste ffmpeg-linje i `bygg.sh` på nytt
    (bilde.mp4 + lyd/tale.wav → snill-eller-slem-demo.mp4).
- Engelsk manus ligger i `video/manus-en.json`.

## Oppsett som trengs
- `.env` i workshop-mappen (`../.env` fra repoet): CLOUDFLARE_ACCOUNT_ID, CLOUDFLARE_API_TOKEN,
  GCLOUD_KONFIG=privat, GCP_PROSJEKT=aco-workshop-2026 (privat Google-konto, TTS slått på).
- Bygg: `export CHR="$HOME/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing" SYNLIG=1 && ./bygg.sh`
  (Playwright/framer-motion ligger i scratchpad `.../scratchpad/pw`; installer på nytt med
  `npm i playwright@1.49.1 framer-motion@11.15.0 react@18.3.1 react-dom@18.3.1 esbuild@0.24.2` hvis borte, og sett `PW=`.)

## Neste steg
1. Suno-MCP er lagt til (`claude mcp add --transport http suno https://api.suno.com/mcp`),
   brukeren autentiserer med `/mcp` etter restart. Lag/finn et **instrumentalt** julespor
   (vokal under norsk tale skader transkripsjonen), last ned til `video/musikk.mp3`.
2. `./miks.sh` legger musikken under talen (−24 dB, sidechain-ducking) →
   `snill-eller-slem-demo-musikk.mp4`. Ingen nytt opptak trengs.
3. Vis videoen til brukeren, få godkjenning.
4. Spør om teamnavn og repolenke; fork `jule-hackaton-2026/snill-eller-slem` og push
   (krever brukerens ja), last opp innen 21:00.

## Status 20:08
- Ferdig: `video/snill-eller-slem-demo-musikk.mp4` (4:34, norsk humor-manus, Chirp3-HD Puck,
  Suno-spor «Nissenes kodegjennomgang (instrumental)» fa49f2e4). Uten musikk: `snill-eller-slem-demo.mp4`.
- Repo: https://github.com/leffen/snill-eller-slem (fork). Nivå 3 PR-kommentarer: PR #1 (212) og #2 (214).
- Brukeren laster opp selv (teamnavn Krankel). Videoen sier fortsatt «neste steg: kommentarer i GitHub».
