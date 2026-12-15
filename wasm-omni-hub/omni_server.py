from catalog_seed import SEED_MODELS
from pathlib import Path
import uuid
import asyncio
import json
import os
import random
import time
import urllib.parse
from datetime import datetime, timezone
import httpx
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse

IS_VERCEL = bool(os.environ.get("VERCEL"))
BASE_DIR = "/tmp" if IS_VERCEL else os.path.dirname(os.path.abspath(__file__))
CATALOG_FILE = os.path.join(BASE_DIR, "models_live.json")

CF_PROXY_BASE = "https://cf-ai-openai-proxy.thangta2015i.workers.dev"
CJ2API_BASE = "https://cj2api.keh5.workers.dev/v1"
PENGUINGPT_BASE = "https://penguingpt.gpgpg4445.workers.dev/v1"
JARVISCLAW_BASE = "https://api.jarvisclaw.ai/v1"
APIFREEAI_BASE = "https://api.apifreeai.com"
G4F_CLOUD_BASES = ["https://g4f.space", "https://g4f.dev"]
KILO_BASE = "https://api.kilo.ai/api/gateway"
LLM7_BASE = "https://api.llm7.io/v1"
AIRFORCE_BASE = "https://api.airforce/v1"
CHATANNOTATOR_BASE = "https://chatannotator-cors.thangta2015i.workers.dev/v1"

master_models = set()
last_sync_time = None
is_syncing = False
provider_cooldown = {}

app = FastAPI(title="Omni Free No-Key AI Gateway", version="2.2")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def is_in_cooldown(name: str) -> bool:
    return time.time() < provider_cooldown.get(name, 0)


def set_cooldown(name: str, seconds: int = 180):
    provider_cooldown[name] = time.time() + seconds


def _is_valid_penguingpt_model(mid: str) -> bool:
    low = mid.lower()
    if "gemini" in low:
        return False
    return ("gpt" in low) or ("sana" in low)


def load_initial_catalog():
    if master_models:
        return
    if os.path.exists(CATALOG_FILE):
        try:
            with open(CATALOG_FILE, "r", encoding="utf-8") as f:
                raw = json.load(f)
            for item in raw:
                if not isinstance(item, str):
                    continue
                if item.startswith(("hf/", "llm7/", "kilo/", "cj2api/", "javrisclaw/", "jarvisclaw/")):
                    continue
                if item.startswith("penguingpt/"):
                    raw_id = item.split("/", 1)[1]
                    if _is_valid_penguingpt_model(raw_id):
                        master_models.add(item)
                    continue
                master_models.add(item)
        except Exception:
            pass

    defaults = [
        "jarvisclaw/auto/free",
        "TheDrummer/Skyfall-31B-v4",
        "llm7/default",
        "kilo/kilo-auto/free",
        "cj2api/llama3.1-8B",
        "penguingpt/gpt-4o-mini",
        "penguingpt/sana",
        "g4f-space/llama-3.3-70b",
        "g4f-space/qwen-2.5-72b",
        "g4f-space/deepseek-r1",
        "g4f-space/deepseek-v3",
        "g4f-space/mistral-small",
        "g4f-dev/llama-3.3-70b",
        "g4f-dev/deepseek-r1",
        "apifreeai/llama-3.3-70b",
        "apifreeai/qwen-2.5-72b",
        "apifreeai/deepseek-r1",
        "apifreeai/deepseek-v3",
        "apifreeai/mistral-small",
        "ddg/llama-3.3-70b",
        "ddg/mistral-small-3",
        "ddg/claude-3-haiku",
        "ddg/gpt-4o-mini",
        "ddg/o3-mini",
        "@cf/meta/llama-3.3-70b-instruct-fp8-fast",
        "@cf/qwen/qwen2.5-coder-32b-instruct",
        "@cf/deepseek-ai/deepseek-r1-distill-qwen-32b",
        "@cf/mistralai/mistral-small-3.1-24b-instruct",
        "@cf/google/gemma-3-12b-it",
        "ovh/Meta-Llama-3_3-70B-Instruct",
        "ovh/Qwen2.5-Coder-32B-Instruct",
        "ovh/Qwen2.5-72B-Instruct",
        "ovh/DeepSeek-R1-Distill-Llama-70B",
        "ovh/Mistral-Nemo-Instruct-2407",
        "airforce/llama-3.3-70b",
        "airforce/qwen-2.5-72b",
        "airforce/deepseek-r1",
        "image/flux", "image/flux-realism", "image/flux-anime", "image/flux-3d",
        "image/turbo", "image/pony", "image/deliberate", "image/sdxl",
    ]
    master_models.update(defaults)


async def fetch_json(client: httpx.AsyncClient, url: str, timeout_sec: float = 6.0):
    try:
        r = await client.get(url, timeout=timeout_sec)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None


def _extract_models(prefix: str, payload, filter_fn=None):
    items = []
    if isinstance(payload, dict):
        items = payload.get("data") or payload.get("models") or []
    elif isinstance(payload, list):
        items = payload

    for m in items:
        mid = m if isinstance(m, str) else (m.get("id") or m.get("name"))
        if not mid:
            continue
        if filter_fn and not filter_fn(mid):
            continue
        master_models.add(f"{prefix}/{mid}" if prefix else mid)


async def sync_live_models(force: bool = False):
    global last_sync_time, is_syncing
    load_initial_catalog()
    if is_syncing:
        return {"status": "already_syncing", "total": len(master_models)}
    if not force and last_sync_time and len(master_models) > 1200:
        return {"status": "cached", "total": len(master_models), "synced_at": last_sync_time}

    is_syncing = True
    before = len(master_models)
    try:
        async with httpx.AsyncClient() as client:
            tasks = [
                fetch_json(client, f"{PENGUINGPT_BASE}/models"),
                fetch_json(client, "https://g4f.space/v1/models"),
                fetch_json(client, "https://g4f.dev/v1/models"),
                fetch_json(client, f"{APIFREEAI_BASE}/v1/models"),
                fetch_json(client, f"{CF_PROXY_BASE}/v1/models"),
                fetch_json(client, "https://aihorde.net/api/v2/status/models?type=text"),
                fetch_json(client, "https://aihorde.net/api/v2/status/models?type=image"),
                fetch_json(client, "https://aihorde.net/api/v2/status/models?type=text&model_state=all"),
                fetch_json(client, "https://aihorde.net/api/v2/status/models?type=image&model_state=all"),
                fetch_json(client, "https://text.pollinations.ai/models"),
                fetch_json(client, "https://image.pollinations.ai/models"),
                fetch_json(client, "https://oai.endpoints.kepler.ai.cloud.ovh.net/v1/models"),
                fetch_json(client, f"{AIRFORCE_BASE}/models"),
                fetch_vexa_models(client),
                fetch_json(client, f"{CHATANNOTATOR_BASE}/models"),
            ]
            (
                penguin_res, g4f_sp, g4f_dv, afree_res, cf_res,
                horde_txt, horde_img, horde_txt_all, horde_img_all,
                pol_txt, pol_img, ovh_res, af_res, ca_res, vx_res
            ) = await asyncio.gather(*tasks)

            _extract_models("penguingpt", penguin_res, filter_fn=_is_valid_penguingpt_model)
            _extract_models("g4f-space", g4f_sp)
            _extract_models("g4f-dev", g4f_dv)
            _extract_models("apifreeai", afree_res)
            _extract_models("", cf_res)
            _extract_models("horde", horde_txt)
            _extract_models("image", horde_img)
            _extract_models("horde", horde_txt_all)
            _extract_models("image", horde_img_all)
            _extract_models("text", pol_txt)
            _extract_models("image", pol_img)
            _extract_models("ovh", ovh_res)
            _extract_models("airforce", af_res)
            _extract_models("chatannotator", ca_res)
            _extract_models("vexa", vx_res)

        for m in list(master_models):
            if m.startswith("cj2api/") and m != "cj2api/llama3.1-8B":
                master_models.discard(m)
            elif m.startswith(("javrisclaw/", "jarvisclaw/")) and m != "jarvisclaw/auto/free":
                master_models.discard(m)
            elif m.startswith("penguingpt/"):
                raw_id = m.split("/", 1)[1]
                if not _is_valid_penguingpt_model(raw_id):
                    master_models.discard(m)

        master_models.update([
            "jarvisclaw/auto/free",
            "cj2api/llama3.1-8B",
            "llm7/default",
            "kilo/kilo-auto/free",
            "ddg/llama-3.3-70b",
            "ddg/mistral-small-3",
            "ddg/claude-3-haiku",
            "ddg/gpt-4o-mini",
            "ddg/o3-mini",
        ])
        last_sync_time = datetime.now(timezone.utc).isoformat()
        try:
            with open(CATALOG_FILE, "w", encoding="utf-8") as f:
                json.dump(sorted(master_models), f, ensure_ascii=False, indent=2)
        except Exception:
            pass

        return {
            "status": "synced",
            "total": len(master_models),
            "newly_added": len(master_models) - before,
            "synced_at": last_sync_time,
        }
    finally:
        is_syncing = False


def _map_open_family(model_id: str):
    lower = model_id.lower()
    if "coder" in lower:
        return "qwen-coder"
    if "deepseek" in lower and "r1" in lower:
        return "deepseek-r1"
    if "deepseek" in lower:
        return "deepseek"
    if "qwen" in lower or "qwq" in lower:
        return "qwen"
    if "mistral" in lower or "skyfall" in lower or "nemo" in lower:
        return "mistral"
    if "gemma" in lower:
        return "gemma"
    if "phi" in lower:
        return "phi"
    return "llama"



VEXA_ALL_MODELS = [
    "vexa/toolbaz-v5", "vexa/toolbaz-v4.5-fast", "vexa/gemini-3.6-flash", "vexa/deepseek-v3.1",
    "vexa/gemini-3-flash", "vexa/L3-70B-Euryale-v2.1", "vexa/gemini-2.5-pro", "vexa/gemini-2.5-flash",
    "vexa/deepseek-v3", "vexa/gpt-5.2", "vexa/gpt-5", "vexa/gpt-oss-120b", "vexa/o3-mini",
    "vexa/gpt-4o-latest", "vexa/claude-sonnet-4", "vexa/grok-4-fast", "vexa/toolbaz_v4",
    "vexa/Llama-4-Maverick", "vexa/midnight-rose", "vexa/unfiltered_x", "vexa/pol-openai-fast",
    "vexa/dolphin-logical", "vexa/dolphin-creative", "vexa/dolphin-summarize",
    "vexa/dolphin-code-beginner", "vexa/dolphin-code-advanced", "vexa/aifree",
    "vexa/hd", "vexa/flux", "vexa/turbo-img", "vexa/kontext", "vexa/seedream", "vexa/nanobanana"
]

def merge_all_catalog_models(current_list: list) -> list:
    persisted = load_persistent_models() if "load_persistent_models" in globals() else []
    merged = list(dict.fromkeys([str(x).strip() for x in (list(current_list) + SEED_MODELS + persisted + VEXA_ALL_MODELS) if str(x).strip()]))
    if "save_persistent_models" in globals():
        merged = save_persistent_models(merged)
    return merged

VEXA_BASE = "https://vexa-ai.pages.dev"


async def fetch_vexa_models(client: httpx.AsyncClient):
    fallback_ids = [
        "toolbaz-v5", "toolbaz-v4.5-fast", "gemini-3.6-flash", "deepseek-v3.1",
        "gemini-3-flash", "L3-70B-Euryale-v2.1", "gemini-2.5-pro", "gemini-2.5-flash",
        "deepseek-v3", "gpt-5.2", "gpt-5", "gpt-oss-120b", "o3-mini", "gpt-4o-latest",
        "claude-sonnet-4", "grok-4-fast", "toolbaz_v4", "Llama-4-Maverick",
        "midnight-rose", "unfiltered_x", "pol-openai-fast",
        "dolphin-logical", "dolphin-creative", "dolphin-summarize",
        "dolphin-code-beginner", "dolphin-code-advanced", "aifree",
        "hd", "flux", "turbo-img", "kontext", "seedream", "nanobanana"
    ]
    found = []
    for url in ("https://vexa-ai.pages.dev/models", "https://vexa-ai.pages.dev/v1/models"):
        try:
            r = await client.get(url, timeout=6.0)
            if r.status_code == 200:
                data = r.json()
                if isinstance(data, dict):
                    for k in ("text_models", "image_models"):
                        if isinstance(data.get(k), list):
                            for m in data[k]:
                                if isinstance(m, str) and m.strip():
                                    found.append(m.strip())
                    by_prov = data.get("text_models_by_provider")
                    if isinstance(by_prov, dict):
                        for plist in by_prov.values():
                            if isinstance(plist, list):
                                for item in plist:
                                    if isinstance(item, dict) and item.get("name"):
                                        found.append(str(item["name"]).strip())
                                    elif isinstance(item, str) and item.strip():
                                        found.append(item.strip())
                    if isinstance(data.get("data"), list):
                        for item in data["data"]:
                            if isinstance(item, dict) and item.get("id"):
                                found.append(str(item["id"]).strip())
                if found:
                    break
        except Exception:
            pass
    final_ids = list(dict.fromkeys(found + fallback_ids))
    return {"data": [{"id": m} for m in final_ids]}



async def try_vexa_chat(client: httpx.AsyncClient, target_model: str, messages: list, params: dict):
    if is_in_cooldown("vexa"):
        raise RuntimeError("vexa in cooldown")
    headers = {"Authorization": "Bearer free", "Content-Type": "application/json"}
    last_err = "vexa failed"
    for ep in ("https://vexa-ai.pages.dev/v1/chat/completions", "https://vexa-ai.pages.dev/chat/completions", "https://vexa-ai.pages.dev/chat"):
        try:
            return await try_openai_post(client, "vexa", "Vexa-AI", ep, target_model, messages, params, headers)
        except Exception as e:
            last_err = str(e)
    raise RuntimeError(last_err)


async def try_openai_post(client: httpx.AsyncClient, key: str, provider_label: str, url: str, target_model: str, messages: list, params: dict, headers: dict = None):
    if is_in_cooldown(key):
        raise RuntimeError(f"{key} in cooldown")
    payload = {
        "model": target_model,
        "messages": messages,
        "temperature": params.get("temperature", 0.7),
        "max_tokens": min(int(params.get("max_tokens", 512)), 1024),
    }
    r = await client.post(url, json=payload, headers=headers or {"Content-Type": "application/json"}, timeout=7.5)
    if r.status_code in (401, 402, 429):
        set_cooldown(key, 180)
        raise RuntimeError(f"{key} HTTP {r.status_code}")
    if r.status_code != 200:
        raise RuntimeError(f"{key} HTTP {r.status_code}")
    data = r.json()
    reply = data.get("choices", [{}])[0].get("message", {}).get("content", "")
    if not reply or not reply.strip():
        raise RuntimeError(f"{key} empty")
    return {
        "provider": provider_label,
        "executed_model": data.get("model", target_model),
        "reply": reply.strip(),
    }


async def try_pollinations_get(client: httpx.AsyncClient, model_id: str, messages: list, params: dict):
    if is_in_cooldown("pollinations"):
        raise RuntimeError("Pollinations in cooldown")
    alias = _map_open_family(model_id)
    prompt = "\n".join(f"{m.get('role','user')}: {m.get('content','')}" for m in messages)
    url = f"https://text.pollinations.ai/{urllib.parse.quote(prompt)}?model={alias}"
    r = await client.get(url, timeout=7.0)
    if r.status_code in (401, 402, 429):
        set_cooldown("pollinations", 240)
        raise RuntimeError(f"Pollinations HTTP {r.status_code}")
    if r.status_code != 200 or not r.text.strip():
        raise RuntimeError("Pollinations empty")
    return {"provider": "Pollinations-FastGET (Free No-Key)", "executed_model": alias, "reply": r.text.strip()}


async def try_aihorde_fast_text(client: httpx.AsyncClient, model_id: str, messages: list, params: dict):
    clean = model_id.split("/")[-1].lower().replace("-gguf", "")
    norm = clean.replace("_", "-")
    active = await fetch_json(client, "https://aihorde.net/api/v2/status/models?type=text", timeout_sec=3.5) or []

    matched = next((m for m in active if norm in m.get("name", "").lower().replace("_", "-")), None)
    if not matched:
        ignore = {"instruct", "chat", "base", "gguf", "thedrummer"}
        kws = [w for w in norm.split("-") if len(w) >= 4 and w not in ignore]
        for kw in kws:
            cands = [m for m in active if kw in m.get("name", "").lower()]
            if cands:
                matched = sorted(cands, key=lambda x: x.get("count", 0), reverse=True)[0]
                break

    if not matched:
        raise RuntimeError("AI Horde node offline -> fast fallback")

    eta_sec = matched.get("eta", 999)
    max_wait = 6.5 if IS_VERCEL else 35.0
    if IS_VERCEL and eta_sec > 12:
        raise RuntimeError(f"AI Horde queue {eta_sec}s > Vercel limit -> fast fallback")

    prompt = "\n".join(f"<|im_start|>{m.get('role','user')}\n{m.get('content','')}<|im_end|>" for m in messages) + "\n<|im_start|>assistant\n"
    payload = {
        "prompt": prompt,
        "models": [matched["name"]],
        "params": {
            "max_length": min(int(params.get("max_tokens", 160)), 512),
            "max_context_length": 2048,
            "temperature": params.get("temperature", 0.7),
        },
    }
    r = await client.post("https://aihorde.net/api/v2/generate/text/async", json=payload, headers={"apikey": "0000000000"}, timeout=4.0)
    job = r.json() if r.status_code in (200, 202) else {}
    job_id = job.get("id")
    if not job_id:
        raise RuntimeError("AI Horde queue full -> fast fallback")

    t_start = time.perf_counter()
    while (time.perf_counter() - t_start) < max_wait:
        await asyncio.sleep(1.5)
        chk = await fetch_json(client, f"https://aihorde.net/api/v2/generate/text/status/{job_id}", timeout_sec=3.0) or {}
        if chk.get("done") and chk.get("generations"):
            gen = chk["generations"][0]
            return {
                "provider": "AI-Horde-GPU (Free No-Key)",
                "executed_model": gen.get("model", matched["name"]),
                "queue_info": {"queue_wait_sec": round(time.perf_counter() - t_start, 2)},
                "reply": gen.get("text", "").strip(),
            }
        if chk.get("faulted"):
            break

    raise RuntimeError(f"AI Horde exceeded {max_wait}s -> fast fallback")


async def race_endpoints(coros: list):
    tasks = [asyncio.create_task(c) for c in coros]
    errors = []
    try:
        while tasks:
            done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            winner = None
            for t in done:
                exc = t.exception()
                if exc is None and winner is None:
                    winner = t.result()
                elif exc is not None:
                    errors.append(str(exc))
            if winner is not None:
                for p in pending:
                    p.cancel()
                return winner
            tasks = list(pending)
    finally:
        for t in tasks:
            if not t.done():
                t.cancel()
    raise RuntimeError(" | ".join(errors))


async def route_text(client: httpx.AsyncClient, model_id: str, messages: list, params: dict):
    t0 = time.perf_counter()
    lower = model_id.lower()
    fam = _map_open_family(model_id)
    fallback_note = None

    jc_headers = {"Content-Type": "application/json"}
    if os.environ.get("JARVISCLAW_API_KEY"):
        jc_headers["Authorization"] = f"Bearer {os.environ['JARVISCLAW_API_KEY'].strip()}"

    cf_map = {
        "qwen-coder": "@cf/qwen/qwen2.5-coder-32b-instruct",
        "qwen": "@cf/qwen/qwq-32b",
        "deepseek-r1": "@cf/deepseek-ai/deepseek-r1-distill-qwen-32b",
        "deepseek": "@cf/deepseek-ai/deepseek-r1-distill-qwen-32b",
        "mistral": "@cf/mistralai/mistral-small-3.1-24b-instruct",
        "gemma": "@cf/google/gemma-3-12b-it",
        "phi": "@cf/microsoft/phi-2",
        "llama": "@cf/meta/llama-3.3-70b-instruct-fp8-fast",
    }
    ovh_map = {
        "qwen-coder": "Qwen2.5-Coder-32B-Instruct",
        "qwen": "Qwen2.5-72B-Instruct",
        "deepseek-r1": "DeepSeek-R1-Distill-Llama-70B",
        "deepseek": "DeepSeek-R1-Distill-Llama-70B",
        "mistral": "Mistral-Nemo-Instruct-2407",
        "gemma": "gemma-2-9b-it",
        "phi": "Mistral-Nemo-Instruct-2407",
        "llama": "Meta-Llama-3_3-70B-Instruct",
    }
    g_map = {
        "qwen-coder": "qwen-2.5-coder-32b",
        "qwen": "qwen-2.5-72b",
        "deepseek-r1": "deepseek-r1",
        "deepseek": "deepseek-v3",
        "mistral": "mistral-small",
        "gemma": "gemma-2-27b",
        "phi": "phi-4",
        "llama": "llama-3.3-70b",
    }

    if lower.startswith("jarvisclaw/"):
        try:
            res = await try_openai_post(client, "jarvisclaw", "JarvisClaw-SmartRouter", f"{JARVISCLAW_BASE}/chat/completions", "auto/free", messages, params, jc_headers)
            res["sec"] = round(time.perf_counter() - t0, 2)
            return res
        except Exception:
            pass

    if lower.startswith("penguingpt/"):
        raw = model_id.split("/", 1)[1]
        if not _is_valid_penguingpt_model(raw) or "sana" in raw.lower():
            raw = "gpt-4o-mini"
        try:
            res = await try_openai_post(client, "penguingpt", "PenguinGPT-GPT-Worker", f"{PENGUINGPT_BASE}/chat/completions", raw, messages, params, {"Authorization": "Bearer free"})
            res["sec"] = round(time.perf_counter() - t0, 2)
            return res
        except Exception:
            pass

    if lower.startswith("cj2api/"):
        try:
            res = await try_openai_post(client, "cj2api", "CJ2API-Worker", f"{CJ2API_BASE}/chat/completions", "llama3.1-8B", messages, params, {"Authorization": "Bearer free"})
            res["sec"] = round(time.perf_counter() - t0, 2)
            return res
        except Exception:
            pass

    if lower.startswith("vexa/"):
        raw_vx = model_id.split("/", 1)[1]
        if raw_vx in ("auto", "default", ""):
            raw_vx = "gemini-3-flash"
        try:
            res = await try_vexa_chat(client, raw_vx, messages, params)
            res["sec"] = round(time.perf_counter() - t0, 2)
            return res
        except Exception:
            pass

    if lower.startswith("chatannotator/"):
        raw_ca = model_id.split("/", 1)[1]
        if raw_ca == "auto":
            raw_ca = "gpt-4o-mini"
        try:
            res = await try_openai_post(client, "chatannotator", "ChatAnnotator-Worker", f"{CHATANNOTATOR_BASE}/chat/completions", raw_ca, messages, params, {"Authorization": "Bearer free"})
            res["sec"] = round(time.perf_counter() - t0, 2)
            return res
        except Exception:
            pass

    if lower.startswith("airforce/"):
        raw_af = model_id.split("/", 1)[1]
        try:
            res = await try_openai_post(client, "airforce", "Airforce-Free-API", f"{AIRFORCE_BASE}/chat/completions", raw_af, messages, params, {"Authorization": "Bearer free"})
            res["sec"] = round(time.perf_counter() - t0, 2)
            return res
        except Exception:
            pass

    if any(k in lower for k in ("horde/", "skyfall", "magnum", "drummer", "fimbul", "stheno", "lumimaid")):
        try:
            res = await try_aihorde_fast_text(client, model_id, messages, params)
            res["sec"] = round(time.perf_counter() - t0, 2)
            return res
        except Exception as e:
            fallback_note = str(e)

    # Đầy đủ toàn bộ 12 cụm chat endpoint đua song song (không bỏ sót bất kỳ cụm nào)
    coros = [
        try_openai_post(client, "jarvisclaw", "JarvisClaw-SmartRouter", f"{JARVISCLAW_BASE}/chat/completions", "auto/free", messages, params, jc_headers),
        try_openai_post(client, "penguingpt", "PenguinGPT-GPT-Worker", f"{PENGUINGPT_BASE}/chat/completions", "gpt-4o-mini", messages, params, {"Authorization": "Bearer free"}),
        try_openai_post(client, "cj2api", "CJ2API-Worker", f"{CJ2API_BASE}/chat/completions", "llama3.1-8B", messages, params, {"Authorization": "Bearer free"}),
        try_openai_post(client, "kilo", "Kilo-Code-Gateway", f"{KILO_BASE}/chat/completions", "kilo-auto/free", messages, params),
        try_openai_post(client, "llm7", "LLM7.io-Free-Gateway", f"{LLM7_BASE}/chat/completions", "default", messages, params),
        try_openai_post(client, "g4f_space", "g4f.space-Cloud", "https://g4f.space/v1/chat/completions", g_map[fam], messages, params, {"Authorization": "Bearer free"}),
        try_openai_post(client, "g4f_dev", "g4f.dev-Cloud", "https://g4f.dev/v1/chat/completions", g_map[fam], messages, params, {"Authorization": "Bearer free"}),
        try_openai_post(client, "cloudflare", "Cloudflare-Workers-AI", f"{CF_PROXY_BASE}/v1/chat/completions", cf_map[fam], messages, params, {"Authorization": "Bearer free"}),
        try_openai_post(client, "apifreeai", "ApiFreeAI-Free", f"{APIFREEAI_BASE}/v1/chat/completions", g_map[fam], messages, params, {"Authorization": "Bearer free"}),
        try_openai_post(client, "ovh", "OVHcloud-AI-Endpoints", "https://oai.endpoints.kepler.ai.cloud.ovh.net/v1/chat/completions", ovh_map[fam], messages, params),
        try_openai_post(client, "airforce", "Airforce-Free-API", f"{AIRFORCE_BASE}/chat/completions", g_map[fam], messages, params, {"Authorization": "Bearer free"}),
        try_pollinations_get(client, model_id, messages, params),
    ]
    res = await race_endpoints(coros)
    res["sec"] = round(time.perf_counter() - t0, 2)
    if fallback_note:
        res["queue_info"] = {"fallback_reason": fallback_note}
    return res


async def _try_real_ai_horde_image(client: httpx.AsyncClient, model_id: str, prompt: str):
    horde_model = model_id.split("/", 1)[1] if "/" in model_id else model_id
    alias_map = {
        "flux": "Flux.1-Schnell fp8 (Compact)",
        "flux-realism": "ICBINP - I Can't Believe It's Not Photography",
        "flux-anime": "Anything Diffusion",
        "flux-3d": "DreamShaper",
        "turbo": "SDXL 1.0",
        "sdxl": "SDXL 1.0",
        "pony": "Pony Diffusion XL",
        "deliberate": "Deliberate",
    }
    target_horde_model = alias_map.get(horde_model.lower(), horde_model)
    headers = {"apikey": "0000000000", "Client-Agent": "omni-hub:2.3:vercel"}
    payload = {
        "prompt": prompt,
        "params": {"n": 1, "width": 512, "height": 512, "steps": 20},
        "models": [target_horde_model],
        "nsfw": False,
        "r2": True,
    }
    try:
        sub = await client.post("https://stablehorde.net/api/v2/generate/async", json=payload, headers=headers, timeout=5.0)
        if sub.status_code != 202:
            return None
        job_id = sub.json().get("id")
        if not job_id:
            return None
        for _ in range(10):
            await asyncio.sleep(2.0)
            chk = await client.get(f"https://stablehorde.net/api/v2/generate/status/{job_id}", headers=headers, timeout=4.0)
            if chk.status_code == 200:
                data = chk.json()
                if data.get("done") and data.get("generations"):
                    img_url = data["generations"][0].get("img")
                    used_m = data["generations"][0].get("model") or target_horde_model
                    if img_url:
                        return {"provider": f"AI-Horde ({used_m})", "executed_model": used_m, "image_url": img_url}
    except Exception:
        return None
    return None


async def route_image(client: httpx.AsyncClient, model_id: str, prompt: str, params: dict):
    t0 = time.perf_counter()
    lower = model_id.lower()
    if lower.startswith("penguingpt/") or "sana" in lower:
        try:
            r = await client.post(
                f"{PENGUINGPT_BASE}/images/generations",
                json={"model": "sana", "prompt": prompt, "n": 1, "response_format": "url"},
                headers={"Authorization": "Bearer free"},
                timeout=8.0,
            )
            if r.status_code == 200:
                data = r.json()
                img_url = data.get("data", [{}])[0].get("url") or data.get("url")
                if img_url:
                    return {"provider": "PenguinGPT-Sana-Image", "executed_model": "sana", "image_url": img_url, "sec": round(time.perf_counter() - t0, 2)}
        except Exception:
            pass

    if lower.startswith("image/"):
        horde_res = await _try_real_ai_horde_image(client, model_id, prompt)
        if horde_res:
            horde_res["sec"] = round(time.perf_counter() - t0, 2)
            return horde_res

    engine = "turbo" if "turbo" in lower else ("flux-realism" if "realism" in lower else ("flux-anime" if "anime" in lower else "flux"))
    seed = params.get("seed", random.randint(1, 1000000))
    url = f"https://image.pollinations.ai/prompt/{urllib.parse.quote(prompt)}?model={engine}&width=1024&height=1024&seed={seed}&nologo=true"
    return {"provider": "Pollinations-Image (Free No-Key)", "executed_model": engine, "image_url": url, "sec": round(time.perf_counter() - t0, 2)}


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    idx = Path(__file__).resolve().parent / "index.html"
    if idx.exists():
        return HTMLResponse(
            content=idx.read_text(encoding="utf-8"),
            headers={"Cache-Control": "no-store, no-cache, must-revalidate"}
        )
    return HTMLResponse("<h1>index.html not found</h1>", status_code=404)

@app.get("/v1/providers")
async def get_providers():
    await sync_live_models(force=False)
    now = time.time()
    return {
        "mode": "VERCEL_AND_LOCAL_ALL_15_CLUSTERS_ACTIVE",
        "runtime": "Vercel Serverless" if IS_VERCEL else "Local Python",
        "catalog_total_models": len(master_models),
        "active_chat_clusters": [
            "jarvisclaw", "penguingpt", "cj2api", "kilo", "llm7",
            "g4f.space", "g4f.dev", "cloudflare", "apifreeai", "ovh",
            "airforce", "pollinations", "ai-horde", "chatannotator", "vexa"
        ],
        "jarvisclaw_model": "jarvisclaw/auto/free",
        "last_catalog_sync": last_sync_time,
        "cooldown_providers_sec": {k: round(v - now, 1) for k, v in provider_cooldown.items() if v > now},
    }


@app.api_route("/v1/models/sync", methods=["GET", "POST"])
async def trigger_sync():
    return await sync_live_models(force=True)


@app.get("/v1/models")
async def get_models(q: str = "", limit: int = 0, offset: int = 0):
    await sync_live_models(force=False)
    items = [m for m in sorted(master_models) if q.lower() in m.lower()] if q else sorted(master_models)
    matched = len(items)
    if offset > 0:
        items = items[offset:]
    if limit > 0:
        items = items[:limit]
    _all_m = merge_all_catalog_models(list(items) + (LIVE_MODELS if 'LIVE_MODELS' in globals() else []))
    if "LIVE_MODELS" in globals():
        LIVE_MODELS[:] = _all_m
    return {
        "object": "list",
        "mode": "LIVE_FREE_NO_KEY_MODELS_FULL_CATALOG",
        "total_catalog_models": len(_all_m),
        "matched": matched,
        "last_sync": last_sync_time,
        "models": _all_m,
        "data": [{"id": x, "object": "model", "owned_by": "omni-free"} for x in _all_m],
    }


@app.api_route("/v1/images/generations", methods=["GET", "POST"])
@app.api_route("/v1/images/generation", methods=["GET", "POST"])
async def generate_images(request: Request):
    body = {}
    if request.method == "POST":
        try:
            body = await request.json()
        except Exception:
            body = {}
    prompt = request.query_params.get("prompt") or body.get("prompt") or "A futuristic cyberpunk city at night, 8k"
    model = request.query_params.get("model") or body.get("model") or "flux"
    async with httpx.AsyncClient() as client:
        img = await route_image(client, model, prompt, body)
    return {
        "created": int(time.time()),
        "prompt": prompt,
        "requested_model": model,
        "executed_model": img["executed_model"],
        "active_provider": img["provider"],
        "image_url": img["image_url"],
        "total_sec": img["sec"],
        "data": [{"url": img["image_url"]}],
    }


def _build_openai_sse_stream(content: str, model_name: str, provider: str = "", executed_model: str = "", total_sec: float = 0.0):
    chat_id = f"chatcmpl-{uuid.uuid4().hex[:24]}"
    created_ts = int(time.time())
    first_chunk = {
        "id": chat_id,
        "object": "chat.completion.chunk",
        "created": created_ts,
        "model": executed_model or model_name,
        "provider": provider,
        "choices": [{"index": 0, "delta": {"role": "assistant", "content": ""}, "finish_reason": None}],
    }
    yield f"data: {json.dumps(first_chunk, ensure_ascii=False)}\n\n"
    text = content or ""
    for i in range(0, len(text), 18):
        chunk = {
            "id": chat_id,
            "object": "chat.completion.chunk",
            "created": created_ts,
            "model": executed_model or model_name,
            "choices": [{"index": 0, "delta": {"content": text[i:i + 18]}, "finish_reason": None}],
        }
        yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
    stop_chunk = {
        "id": chat_id,
        "object": "chat.completion.chunk",
        "created": created_ts,
        "model": executed_model or model_name,
        "provider": provider,
        "total_sec": total_sec,
        "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
    }
    yield f"data: {json.dumps(stop_chunk, ensure_ascii=False)}\n\n"
    yield "data: [DONE]\n\n"


@app.post("/v1/chat/completions")
async def chat_completions(request: Request):
    try:
        body = await request.json()
        model = body.get("model", "jarvisclaw/auto/free")
        messages = body.get("messages", [])
        lower_m = model.lower()

        async with httpx.AsyncClient() as client:
            if lower_m.startswith("image/") or (lower_m.startswith("penguingpt/") and "sana" in lower_m):
                last_msg = next((m.get("content", "") for m in reversed(messages) if m.get("role") == "user"), "A scenic landscape")
                img = await route_image(client, model, last_msg, body)
                return {
                    "id": f"omni-img-{int(time.time()*1000)}",
                    "object": "chat.completion",
                    "requested_model": model,
                    "executed_model": img["executed_model"],
                    "provider": img["provider"],
                    "image_url": img["image_url"],
                    "total_sec": img["sec"],
                    "choices": [{"index": 0, "message": {"role": "assistant", "content": f"![Generated Image]({img['image_url']})\n\nLink ảnh: {img['image_url']}"}, "finish_reason": "stop"}],
                }

            r = await route_text(client, model, messages, body)
            resp_payload = {
                "id": f"chatcmpl-{uuid.uuid4().hex[:24]}",
                "object": "chat.completion",
                "created": int(time.time()),
                "model": r["executed_model"],
                "requested_model": model,
                "executed_model": r["executed_model"],
                "provider": r["provider"],
                "queue_info": r.get("queue_info", {"queue_wait_sec": 0}),
                "cost": "0 VND (No Key)",
                "total_sec": r["sec"],
                "choices": [{"index": 0, "message": {"role": "assistant", "content": r["reply"]}, "finish_reason": "stop"}],
            }
            if bool(body.get("stream")):
                return StreamingResponse(
                    _build_openai_sse_stream(
                        r["reply"],
                        model,
                        r["provider"],
                        r["executed_model"],
                        r["sec"],
                    ),
                    media_type="text/event-stream",
                    headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"},
                )
            return resp_payload
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


if __name__ == "__main__":
    import uvicorn
    print("\n✅ OMNI GATEWAY (ALL 13 CLUSTERS ACTIVE) SAN SANG!\n")
    uvicorn.run(app, host="0.0.0.0", port=3000)