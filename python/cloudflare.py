"""Modellen bak nissene: Cloudflare Workers AI i stedet for Anthropic.

Agentløkken i agent.py snakker Anthropic-formatet (content-blokker med text og
tool_use, tool_result tilbake, stop_reason). Workers AI har et OpenAI-kompatibelt
endepunkt. Denne filen oversetter begge veier, så resten av løkken er uendret:

  spør(system, verktøy, messages)  ->  objekt med .content, .stop_reason, .usage

Bare standardbiblioteket, ingen ekstra pakker.
"""

import json
import os
import time
import urllib.error
import urllib.request
from types import SimpleNamespace

CF_MODELL = os.environ.get("CF_MODELL", "@cf/deepseek-ai/deepseek-v4.1-flash-1214")


def _url():
    konto = os.environ.get("CLOUDFLARE_ACCOUNT_ID")
    if not konto or not os.environ.get("CLOUDFLARE_API_TOKEN"):
        raise RuntimeError("Mangler CLOUDFLARE_ACCOUNT_ID eller CLOUDFLARE_API_TOKEN i .env.")
    return f"https://api.cloudflare.com/client/v4/accounts/{konto}/ai/v1/chat/completions"


def _felt(blokk, navn):
    return blokk.get(navn) if isinstance(blokk, dict) else getattr(blokk, navn, None)


def _til_openai(system, messages):
    """Anthropic-meldinger -> OpenAI chat-meldinger."""
    ut = [{"role": "system", "content": system}]
    for m in messages:
        innhold = m["content"]
        if isinstance(innhold, str):
            ut.append({"role": m["role"], "content": innhold})
            continue
        if m["role"] == "assistant":
            tekst = "\n".join(_felt(b, "text") for b in innhold if _felt(b, "type") == "text").strip()
            kall = [
                {"id": _felt(b, "id"), "type": "function",
                 "function": {"name": _felt(b, "name"), "arguments": json.dumps(_felt(b, "input") or {}, ensure_ascii=False)}}
                for b in innhold if _felt(b, "type") == "tool_use"
            ]
            melding = {"role": "assistant", "content": tekst or None}
            if kall:
                melding["tool_calls"] = kall
            ut.append(melding)
        else:  # user med tool_result-blokker
            for b in innhold:
                if _felt(b, "type") == "tool_result":
                    tekst = _felt(b, "content")
                    if _felt(b, "is_error"):
                        tekst = f"FEIL: {tekst}"
                    ut.append({"role": "tool", "tool_call_id": _felt(b, "tool_use_id"), "content": str(tekst)})
                elif _felt(b, "type") == "text":
                    ut.append({"role": "user", "content": _felt(b, "text")})
    return ut


def _post(kropp, forsøk=4):
    data = json.dumps(kropp, ensure_ascii=False).encode("utf-8")
    for i in range(forsøk):
        req = urllib.request.Request(_url(), data=data, method="POST", headers={
            "Authorization": f"Bearer {os.environ['CLOUDFLARE_API_TOKEN']}",
            "Content-Type": "application/json",
        })
        try:
            with urllib.request.urlopen(req, timeout=300) as svar:
                return json.loads(svar.read())
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and i < forsøk - 1:
                time.sleep(2 * (i + 1))
                continue
            raise RuntimeError(f"Workers AI svarte {e.code}: {e.read()[:500]!r}") from None
        except (urllib.error.URLError, TimeoutError):
            if i < forsøk - 1:
                time.sleep(2 * (i + 1))
                continue
            raise


def spør(*, system, verktøy, messages, max_tokens=16000):
    kropp = {"model": CF_MODELL, "messages": _til_openai(system, messages), "max_tokens": max_tokens}
    if verktøy:
        kropp["tools"] = [
            {"type": "function", "function": {"name": v["name"], "description": v["description"], "parameters": v["input_schema"]}}
            for v in verktøy
        ]
    svar = _post(kropp)
    valg = (svar.get("choices") or [{}])[0]
    melding = valg.get("message") or {}

    blokker = []
    if (melding.get("content") or "").strip():
        blokker.append(SimpleNamespace(type="text", text=melding["content"]))
    for k in melding.get("tool_calls") or []:
        try:
            inn = json.loads(k["function"].get("arguments") or "{}")
        except json.JSONDecodeError:
            inn = {}
        blokker.append(SimpleNamespace(type="tool_use", id=k["id"], name=k["function"]["name"], input=inn if isinstance(inn, dict) else {}))

    grunn = valg.get("finish_reason")
    if any(b.type == "tool_use" for b in blokker):
        stopp = "tool_use"
    elif grunn == "length":
        stopp = "max_tokens"
    else:
        stopp = "end_turn"
    bruk = svar.get("usage") or {}
    return SimpleNamespace(
        content=blokker,
        stop_reason=stopp,
        usage=SimpleNamespace(input_tokens=bruk.get("prompt_tokens", 0), output_tokens=bruk.get("completion_tokens", 0)),
    )
