#!/usr/bin/env python3
"""Generate a Codex model catalog JSON from a WorkBuddy2API gateway.

Codex reads its model picker from a catalog file pointed at by
model_catalog_json in config.toml. The gateway exposes a compatible
/v1/models endpoint, so the catalog can be rebuilt whenever accounts or
model availability change.

Usage:
    python gen-model-catalog.py --api-key sk-xxx
    python gen-model-catalog.py --api-key sk-xxx --out workbuddy-local.json
    python gen-model-catalog.py --api-key sk-xxx --keep-prefix

By default the "cn:" and "global:" realm prefixes are stripped from the
slug so the picker shows clean names. Use --keep-prefix when you want to
pin a realm explicitly.
"""

import argparse
import json
import sys
import urllib.request

BASE_INSTRUCTIONS = (
    "You are Codex, a coding agent working inside the user's workspace. "
    "Read files before editing, prefer small focused diffs, and explain "
    "trade-offs briefly when a decision matters."
)

REASONING_LEVELS = [
    {"effort": "low", "description": "Fast responses with lighter reasoning"},
    {"effort": "medium", "description": "Balances speed and reasoning depth"},
    {"effort": "high", "description": "Greater reasoning depth for complex problems"},
]


def fetch_models(base_url, api_key, timeout=30):
    url = base_url.rstrip("/") + "/v1/models"
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + api_key})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    data = payload.get("data") or payload.get("models") or []
    if not data:
        raise SystemExit("gateway returned no models")
    return data


def strip_prefix(slug):
    for prefix in ("cn:", "global:"):
        if slug.startswith(prefix):
            return slug[len(prefix):]
    return slug


def build_entry(model, index, keep_prefix):
    raw_id = model.get("id") or model.get("slug") or ""
    slug = raw_id if keep_prefix else strip_prefix(raw_id)
    name = model.get("name") or model.get("display_name") or slug

    ctx = model.get("context_length") or model.get("context_window") or 128000
    ctx = int(ctx)
    max_ctx = model.get("max_allowed_size") or ctx

    entry = {
        "slug": slug,
        "display_name": name,
        "description": model.get("description") or name,
        "default_reasoning_level": model.get("reasoning_effort") or "medium",
        "supported_reasoning_levels": REASONING_LEVELS,
        "shell_type": "shell_command",
        "visibility": "list",
        "supported_in_api": True,
        "priority": index + 1,
        "additional_speed_tiers": [],
        "availability_nux": None,
        "upgrade": None,
        "base_instructions": BASE_INSTRUCTIONS,
        "supports_reasoning_summaries": bool(model.get("supports_reasoning")),
        "default_reasoning_summary": model.get("reasoning_summary") or "auto",
        "support_verbosity": False,
        "default_verbosity": "medium",
        "apply_patch_tool_type": "freeform",
        "truncation_policy": {"mode": "tokens", "limit": 10000},
        "supports_parallel_tool_calls": bool(model.get("supports_tool_call")),
        "supports_image_detail_original": bool(model.get("supports_images")),
        "context_window": ctx,
        "max_context_window": int(max_ctx),
        "effective_context_window_percent": 95,
        "experimental_supported_tools": [],
        "input_modalities": ["text", "image"] if model.get("supports_images") else ["text"],
        "supports_search_tool": False,
        "auto_compact_token_limit": None,
        "use_responses_lite": False,
        "service_tiers": [],
    }
    return entry


def build_catalog(models, keep_prefix, limit):
    entries = []
    seen = set()
    for i, model in enumerate(models):
        entry = build_entry(model, i, keep_prefix)
        if entry["slug"] in seen:
            # keep the realm prefix when stripped slugs collide
            entry = build_entry(model, i, True)
            if entry["slug"] in seen:
                continue
        seen.add(entry["slug"])
        entries.append(entry)
        if limit and len(entries) >= limit:
            break
    for idx, entry in enumerate(entries):
        entry["priority"] = idx + 1
    return {"models": entries}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:7863")
    ap.add_argument("--api-key", required=True)
    ap.add_argument("--out", default="workbuddy-local.json")
    ap.add_argument("--keep-prefix", action="store_true")
    ap.add_argument("--limit", type=int, default=0, help="keep only the first N models")
    args = ap.parse_args()

    models = fetch_models(args.base_url, args.api_key)
    catalog = build_catalog(models, args.keep_prefix, args.limit)
    entries = catalog["models"]

    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(catalog, fh, ensure_ascii=False, indent=2)

    print("wrote %s with %d models" % (args.out, len(entries)))
    for e in entries[:5]:
        print("  %-32s %s" % (e["slug"], e["display_name"]))
    if len(entries) > 5:
        print("  ...")
    return 0


if __name__ == "__main__":
    sys.exit(main())
