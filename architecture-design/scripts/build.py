#!/usr/bin/env python3
"""Build a self-contained architecture board HTML from a .arch.js data file.

  build.py my-system.arch.js -o my-system-architecture.html [--check]

The .arch.js file is plain JavaScript that assigns `const ARCH = {...}` (helper
functions and comments allowed). It is evaluated with Node, so `node` must be on PATH.
Every icon key it uses is resolved by fetch_icons.py and embedded as a data URI, so the
output works offline (only the Google Fonts link is external, with system fallbacks).
--check runs check_layout.py on the result.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fetch_icons  # noqa: E402

TEMPLATE = HERE.parent / "assets" / "template.html"

NODE_EVAL = r"""
const fs = require('fs'), vm = require('vm');
const src = fs.readFileSync(process.argv[1], 'utf8');
const ctx = {};
vm.createContext(ctx);
vm.runInContext(src + '\n;globalThis.__out = (typeof ARCH !== "undefined") ? ARCH : globalThis.ARCH;', ctx, { filename: process.argv[1] });
if (!ctx.__out) { console.error('The file must define `const ARCH = {...}`'); process.exit(2); }
process.stdout.write(JSON.stringify(ctx.__out));
"""

CREDITS = {
    "az": "Azure icons © Microsoft, used under the Azure architecture icon terms.",
    "aws": "AWS icons © Amazon Web Services, used under the AWS architecture icon terms.",
    "gcp": "Google Cloud icons © Google, used under the Google Cloud icon terms.",
    "si": "Brand logos from Simple Icons (CC0); trademarks belong to their owners.",
    "sv": "Brand logos from svgl.app; trademarks belong to their owners.",
    "lh": "AI provider logos from LobeHub Icons; trademarks belong to their owners.",
}


def load_arch(path: Path) -> dict:
    r = subprocess.run(["node", "-e", NODE_EVAL, str(path)], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"Could not evaluate {path}:\n{r.stderr}")
    return json.loads(r.stdout)


def icon_keys(arch: dict) -> set[str]:
    keys = set()
    for n in arch.get("nodes", []):
        keys.add(n.get("icon"))
    for c in (arch.get("composites") or {}).values():
        keys.add(c.get("icon"))
        for s in c.get("subs", []):
            keys.add(s.get("icon"))
    return {k for k in keys if k and not k.startswith("svg:")}


CLOUD = re.compile(r"\b(Azure|Microsoft|Entra|Foundry|APIM|Amazon|AWS|Lambda|Bedrock|DynamoDB|CloudFront|S3|SQS|SNS|Google|GCP|Cloud Run|Pub/Sub|BigQuery|Cloud SQL|Vertex|GKE|Secret Manager)\b")


def lint(arch: dict) -> list[str]:
    """Cheap data checks that do not need a browser."""
    errs = []
    nodes = arch.get("nodes", [])
    comps = arch.get("composites") or {}
    ids = [n["id"] for n in nodes] + [s["id"] for c in comps.values() for s in c.get("subs", [])]
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        errs.append(f"duplicate ids: {sorted(dup)}")
    groups = arch.get("groups") or {}
    for n in nodes + [s for c in comps.values() for s in c.get("subs", [])]:
        where = n.get("id")
        if n.get("g") and n["g"] not in groups:
            errs.append(f"{where}: group '{n['g']}' is not declared in ARCH.groups")
        for f in ("label", "what", "why"):
            if not n.get(f):
                errs.append(f"{where}: missing '{f}' (the popover needs it)")
        icon = n.get("icon") or ""
        if CLOUD.search(n.get("svc") or "") and (icon.startswith("lc:") or icon.startswith("svg:")):
            errs.append(f"{where}: svc names a cloud service ({CLOUD.search(n['svc']).group(0)}) but the icon is a generic glyph '{icon[:20]}'. "
                        "Hard rule: use that service's official icon (fetch_icons.py --search az|aws|gcp …)")
        if not n.get("svc") and n.get("kind") not in ("topic", "bar"):
            errs.append(f"{where}: missing 'svc' (exact managed service + tier, or 'self-hosted …' / 'external · …')")
    for k in comps:
        if k not in [n["id"] for n in nodes]:
            errs.append(f"composite '{k}' has no top-level node with that id")
    idset = set(ids)
    for e in arch.get("edges", []):
        for end in ("from", "to"):
            if e.get(end) not in idset:
                errs.append(f"edge {e.get('from')}→{e.get('to')}: unknown {end}")
        if not e.get("label") and e.get("style") != "off":
            errs.append(f"edge {e.get('from')}→{e.get('to')}: no label (say what flows)")
    return errs


def build(src: Path, out: Path) -> int:
    arch = load_arch(src)
    errs = lint(arch)
    icons, report = fetch_icons.resolve(icon_keys(arch))
    print(f"icons ({len(icons)} resolved):", file=sys.stderr)
    bad_icons = fetch_icons.print_report(report)
    prefixes = {k.split(":", 1)[0] for k in icons}
    credits = list(arch.get("credits") or []) + [CREDITS[p] for p in ("az", "aws", "gcp", "si", "sv", "lh") if p in prefixes]
    arch["credits"] = credits
    page = TEMPLATE.read_text()
    page = page.replace("{{TITLE}}", html.escape(arch.get("title") or "Architecture"))
    data = json.dumps(arch, ensure_ascii=False).replace("</", "<\\/")
    page = page.replace("/*@ARCH*/null", data, 1).replace("/*@ICONS*/{}", json.dumps(icons).replace("</", "<\\/"), 1)
    out.write_text(page)
    print(f"wrote {out} ({out.stat().st_size // 1024} KB)", file=sys.stderr)
    if errs:
        print(f"\n{len(errs)} data problem(s):", file=sys.stderr)
        for e in errs:
            print("  - " + e, file=sys.stderr)
    return len(errs) + bad_icons


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", type=Path)
    ap.add_argument("-o", "--out", type=Path)
    ap.add_argument("--check", action="store_true", help="run check_layout.py after building")
    a = ap.parse_args()
    out = a.out or a.src.with_name(a.src.name.replace(".arch.js", "") + "-architecture.html")
    problems = build(a.src, out)
    if a.check:
        r = subprocess.run([sys.executable, str(HERE / "check_layout.py"), str(out)])
        problems += r.returncode
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
