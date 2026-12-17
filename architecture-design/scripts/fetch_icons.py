#!/usr/bin/env python3
"""Resolve icon keys to embeddable icons for the architecture board.

Key syntax (used in .arch.js):
  az:<service>    Microsoft Azure architecture icons: az-icons.com index (643 official icons) first, then the V25 zip
  aws:<service>   AWS architecture icons (official asset package)
  gcp:<service>   Google Cloud icons (official core + legacy packs)
  si:<slug>       brand logo from simple-icons (pinned), filled with the brand colour
  sv:<name>       brand logo from svgl.app (fallback for brands simple-icons dropped, e.g. slack, microsoft, openai)
  lh:<name>       AI/LLM brand logo from @lobehub/icons-static-svg (pinned), e.g. lh:claude-color
  lc:<name>       line glyph: bundled glyphs.json first, then lucide-static (pinned)
  svg:<markup>    inline 24x24 stroke SVG body you drew yourself (resolved by the page, not here)

Usage:
  fetch_icons.py az:service-bus aws:lambda si:stripe        # resolve and print a report
  fetch_icons.py --search az "front door"                   # list candidate icons in a pack
  fetch_icons.py --search aws bucket
As a module: resolve(keys) -> (icons: dict, report: list[dict])
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets" / "icons"
CACHE = Path(os.environ.get("ARCH_ICON_CACHE", Path.home() / ".cache" / "architecture-design"))

SIMPLE_ICONS = "16.40.0"
LOBEHUB = "1.107.0"
LUCIDE = "1.90.0"
JSD = "https://cdn.jsdelivr.net/npm"

PACKS = {
    "az": [("azure.zip", "https://arch-center.azureedge.net/icons/Azure_Public_Service_Icons_V25.zip")],
    "aws": [("aws.zip", None)],  # link is scraped from AWS_PAGE (it changes every release)
    "gcp": [("gcp-core.zip", "https://services.google.com/fh/files/misc/core-products-icons.zip"),
            ("gcp-legacy.zip", "https://services.google.com/fh/files/misc/google-cloud-legacy-icons.zip"),
            ("gcp-category.zip", "https://services.google.com/fh/files/misc/category-icons.zip")],
}
AWS_PAGE = "https://aws.amazon.com/architecture/icons/"
MANUAL = {
    "az": "https://learn.microsoft.com/azure/architecture/icons/ (download the SVG zip)",
    "aws": AWS_PAGE + " (Asset Package / Icon-package zip)",
    "gcp": "https://cloud.google.com/icons (core products + legacy icon zips)",
}

STOP = {
    "az": {"azure", "microsoft", "services", "service", "icon"},
    "aws": {"amazon", "aws", "service", "16", "32", "48", "64", "light", "dark"},
    "gcp": {"google", "512", "color", "rgb", "svg", "icon"},
}

ALIASES = {
    "az": {
        "aks": "kubernetes services", "kubernetes": "kubernetes services", "cosmos": "cosmos db", "cosmosdb": "cosmos db",
        "postgres": "database postgresql server", "postgresql": "database postgresql server", "mysql": "database mysql server",
        "sql": "sql database", "functions": "function apps", "function": "function apps", "storage": "storage accounts",
        "blob": "storage accounts", "key-vault": "key vaults", "keyvault": "key vaults", "apim": "api management services",
        "api-management": "api management services", "front-door": "front door and cdn profiles", "app-service": "app services",
        "webapp": "app services", "openai": "openai", "entra": "entra id", "entra-id": "entra id", "vnet": "virtual networks",
        "event-grid": "event grid topics", "event-hubs": "event hubs", "service-bus": "service bus", "servicebus": "service bus",
        "container-apps": "container apps", "acr": "container registries", "redis": "managed redis", "monitor": "monitor",
        "app-insights": "application insights", "appinsights": "application insights", "log-analytics": "log analytics workspaces",
        "sentinel": "sentinel", "ai-search": "cognitive search", "search": "cognitive search", "foundry": "ai foundry",
        "devops": "devops", "boards": "devops", "repos": "tfs vc repository", "repo": "tfs vc repository", "firewall": "firewalls",
        "app-gateway": "application gateways", "load-balancer": "load balancers", "dns": "dns zones", "logic-apps": "logic apps",
        "data-factory": "data factories", "synapse": "synapse analytics", "databricks": "databricks", "managed-identity": "entra managed identities",
    },
    "aws": {
        "s3": "simple storage service", "sqs": "simple queue service", "sns": "simple notification service", "ses": "simple email service",
        "rds": "rds", "apigw": "api gateway", "api-gateway": "api gateway", "iam": "identity and access management",
        "kms": "key management service", "ecs": "elastic container service", "eks": "elastic kubernetes service",
        "ecr": "elastic container registry", "efs": "efs", "elb": "elastic load balancing", "alb": "elastic load balancing",
        "route53": "route 53", "route-53": "route 53", "opensearch": "opensearch service", "secrets-manager": "secrets manager",
        "step-functions": "step functions", "vpc": "virtual private cloud", "kinesis": "kinesis data streams", "xray": "x ray",
        "cloudwatch": "cloudwatch", "eventbridge": "eventbridge", "dynamodb": "dynamodb", "elasticache": "elasticache",
        "bedrock": "bedrock", "sagemaker": "sagemaker ai", "cognito": "cognito", "cloudfront": "cloudfront", "waf": "waf",
        "lambda": "lambda", "ec2": "ec2", "fargate": "fargate", "aurora": "aurora", "glue": "glue", "athena": "athena",
    },
    "gcp": {
        "gcs": "cloud storage", "storage": "cloud storage", "pubsub": "pubsub", "pub-sub": "pubsub", "bq": "bigquery",
        "functions": "cloud functions", "cloud-functions": "cloud functions", "sql": "cloud sql", "spanner": "cloud spanner",
        "vertex": "vertex ai", "vertex-ai": "vertex ai", "run": "cloud run", "gke": "gke", "lb": "cloud load balancing",
        "load-balancing": "cloud load balancing", "armor": "cloud armor", "secret-manager": "secret manager",
        "logging": "cloud logging", "monitoring": "cloud monitoring", "scheduler": "cloud scheduler", "tasks": "cloud tasks",
        "memorystore": "memorystore", "firestore": "firestore", "artifact-registry": "artifact registry", "build": "cloud build",
    },
}


def log(*a):
    print(*a, file=sys.stderr)


def http_get(url: str, timeout: int = 60) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "architecture-design-skill/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def minify_svg(s: str) -> str:
    s = re.sub(r"<\?xml[^>]*\?>", "", s)
    s = re.sub(r"<!DOCTYPE[^>]*>", "", s, flags=re.I)
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    s = re.sub(r"<title>.*?</title>", "", s, flags=re.S)
    s = re.sub(r">\s+<", "><", s)
    return re.sub(r"\s{2,}", " ", s).strip()


def data_uri(svg: str) -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(minify_svg(svg).encode()).decode()


# ---------------------------------------------------------------- official packs
def ensure_pack(prefix: str) -> list[Path]:
    CACHE.mkdir(parents=True, exist_ok=True)
    zips = []
    for fname, url in PACKS[prefix]:
        z = CACHE / fname
        if not z.exists() or z.stat().st_size < 10_000:
            if prefix == "aws" and url is None:
                html = http_get(AWS_PAGE).decode("utf-8", "replace")
                m = re.findall(r"https://[^\"' ]*Icon-package[^\"' ]*\.zip", html) or re.findall(r"https://[^\"' ]*Asset-Package[^\"' ]*\.zip", html)
                if not m:
                    raise RuntimeError(f"Could not find the AWS icon zip link. Download it manually from {MANUAL['aws']} and save it as {z}")
                url = m[0]
            log(f"downloading {fname} ...")
            try:
                z.write_bytes(http_get(url, timeout=300))
            except Exception as e:  # noqa: BLE001
                raise RuntimeError(f"Download failed for {url}: {e}. Get it manually from {MANUAL[prefix]} and save it as {z}") from e
        zips.append(z)
    return zips


_INDEX: dict[str, list[dict]] = {}


def pack_index(prefix: str) -> list[dict]:
    if prefix in _INDEX:
        return _INDEX[prefix]
    entries = []
    dark_twins = {}
    for rank, z in enumerate(ensure_pack(prefix)):
        with zipfile.ZipFile(z) as zf:
            for name in zf.namelist():
                if not name.lower().endswith(".svg") or "__MACOSX" in name:
                    continue
                base = name.rsplit("/", 1)[-1][:-4]
                pri = rank * 10
                if prefix == "az":
                    pri += 1
                    label = re.sub(r"^\d+-icon-service-", "", base)
                    if "(deprecated)" in label.lower():
                        pri += 30
                elif prefix == "aws":
                    # AWS ships some icons as _Light/_Dark pairs: index the light one, remember the dark twin
                    m = re.match(r"^(Arch|Res)_(.+?)(?:_(Light|Dark))?_(64|48)(?:_(Light|Dark))?$", base)
                    if "Architecture-Service-Icons" in name or "Resource-Icons" in name:
                        if not m or ("Architecture-Service-Icons" in name and m.group(4) != "64") or ("Resource-Icons" in name and m.group(4) != "48"):
                            continue
                        variant = m.group(3) or m.group(5)
                        label = m.group(2)
                        if variant == "Dark":
                            dark_twins[(m.group(1), label)] = (z, name)
                            continue
                        if "Resource-Icons" in name:
                            pri += 5
                    elif "Category-Icons" in name:
                        if not base.endswith("_64"):
                            continue
                        label = re.sub(r"^Arch-Category_|_64$", "", base)
                        pri += 8
                    else:
                        continue
                else:  # gcp
                    if "/SVG/" in name:
                        label = name.split("/")[1]
                    else:
                        label = base
                label_n = norm(label)
                entries.append({"zip": z, "path": name, "label": label, "norm": label_n, "pri": pri,
                                "twin": ("Res" if "Resource-Icons" in name else "Arch", label) if prefix == "aws" else None})
    for e in entries:
        t = e.pop("twin", None)
        if t and t in dark_twins:
            e["dark"] = dark_twins[t]
    _INDEX[prefix] = entries
    return entries


def norm(s: str) -> str:
    s = s.replace("_", " ").replace("-", " ").replace("+", " ")
    s = re.sub(r"\(.*?\)", " ", s)
    s = re.sub(r"([a-z])([A-Z])", r"\1 \2", s)
    return re.sub(r"\s+", " ", s).strip().lower()


def score(query: str, label_norm: str, prefix: str) -> int:
    stop = STOP[prefix]
    q = [t for t in query.split() if t not in stop]
    l = [t for t in label_norm.split() if t not in stop]
    if not q:
        return 0
    if q == l:
        return 100
    if set(q) == set(l):
        return 95
    if all(t in l for t in q):
        return max(40, 85 - 4 * (len(l) - len(q)))
    if "".join(q) == "".join(l):
        return 98
    if "".join(q) in "".join(l):
        return 45
    return 0


AZ_ICONS = "https://az-icons.com"
_AZI = None


def azicons_index() -> list[dict]:
    """Official Azure icon index published by az-icons.com (name, slug, hash). Cached for 30 days."""
    global _AZI
    if _AZI is not None:
        return _AZI
    p = CACHE / "az-icons-index.json"
    import time
    if not p.exists() or time.time() - p.stat().st_mtime > 30 * 86400:
        try:
            html = http_get(AZ_ICONS + "/").decode("utf-8", "replace").replace('\\"', '"')
            rows = re.findall(r'\{"name":"([^"]+)","hash":"([0-9a-f]{32})","folder":"([^"]*)","slug":"([^"]+)"', html)
            if rows:
                CACHE.mkdir(parents=True, exist_ok=True)
                p.write_text(json.dumps([{"name": n, "hash": h, "folder": f, "slug": sl} for n, h, f, sl in rows]))
        except Exception as e:  # noqa: BLE001
            log(f"az-icons.com index unavailable ({e}); using the V25 zip only")
    _AZI = []
    if p.exists():
        seen = set()
        for r in json.loads(p.read_text()):
            if r["hash"] in seen:
                continue
            seen.add(r["hash"])
            _AZI.append({"src": "az-icons", "path": f"az-icons.com/icon/{r['slug']}", "hash": r["hash"], "label": r["name"],
                         "norm": norm(r["name"]), "pri": 0, "slug": r["slug"]})
    return _AZI


def search(prefix: str, query: str, limit: int = 10) -> list[dict]:
    qn = norm(ALIASES.get(prefix, {}).get(query, query))
    ranked = []
    pool = (azicons_index() + pack_index(prefix)) if prefix == "az" else pack_index(prefix)
    for e in pool:
        sc = score(qn, e["norm"], prefix) - e["pri"]
        if sc > 0:
            ranked.append((sc, e))
    ranked.sort(key=lambda t: (-t[0], len(t[1]["norm"])))
    return [dict(e, score=sc) for sc, e in ranked[:limit]]


def read_zip_svg(e: dict) -> str:
    if e.get("src") == "az-icons":
        return cdn_cached(f"{AZ_ICONS}/export/icons/{e['hash']}.svg", f"az-icons/{e['hash']}.svg")
    with zipfile.ZipFile(e["zip"]) as zf:
        return zf.read(e["path"]).decode("utf-8", "replace")


# ---------------------------------------------------------------- CDN sources
def cdn_cached(url: str, rel: str) -> str:
    p = CACHE / "cdn" / rel
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(http_get(url))
    return p.read_text("utf-8", "replace")


_SI_META = None


def si_meta() -> dict:
    global _SI_META
    if _SI_META is None:
        raw = cdn_cached(f"{JSD}/simple-icons@{SIMPLE_ICONS}/data/simple-icons.json", f"simple-icons-{SIMPLE_ICONS}.json")
        _SI_META = {d.get("slug") or "": d for d in json.loads(raw)}
    return _SI_META


def luminance(hexc: str) -> float:
    r, g, b = (int(hexc[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4  # noqa: E731
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def resolve_si(slug: str) -> dict:
    svg = cdn_cached(f"{JSD}/simple-icons@{SIMPLE_ICONS}/icons/{slug}.svg", f"si/{slug}.svg")
    if not svg.lstrip().startswith("<svg"):
        raise KeyError(slug)
    hexc = (si_meta().get(slug) or {}).get("hex", "000000")
    svg = svg.replace("<svg ", f'<svg fill="#{hexc}" ', 1)
    # dark or very light brand colours need the white plate (dark) or are fine on it (light): plate whenever contrast vs dark UI is poor
    return {"t": "img", "src": data_uri(svg), "plate": luminance(hexc) < 0.18 or luminance(hexc) > 0.85}


def resolve_lh(name: str) -> dict:
    svg = cdn_cached(f"{JSD}/@lobehub/icons-static-svg@{LOBEHUB}/icons/{name}.svg", f"lh/{name}.svg")
    if not svg.lstrip().startswith("<svg"):
        raise KeyError(name)
    svg = re.sub(r'\s(height|width)="1em"', "", svg).replace('style="flex:none;line-height:1"', "")
    mono = "currentColor" in svg
    svg = svg.replace("currentColor", "#000")
    return {"t": "img", "src": data_uri(svg), "plate": mono}


def resolve_sv(name: str) -> dict:
    svg = cdn_cached(f"https://svgl.app/library/{name}.svg", f"sv/{name}.svg")
    if not svg.lstrip().startswith("<svg"):
        (CACHE / "cdn" / "sv" / f"{name}.svg").unlink(missing_ok=True)
        raise KeyError(name)
    return {"t": "img", "src": data_uri(svg), "plate": True}


_GLYPHS = None


def resolve_lc(name: str) -> dict:
    global _GLYPHS
    if _GLYPHS is None:
        _GLYPHS = json.loads((ASSETS / "glyphs.json").read_text())
    if name in _GLYPHS:
        return {"t": "svg", "body": _GLYPHS[name], "src_note": "glyphs.json"}
    svg = cdn_cached(f"{JSD}/lucide-static@{LUCIDE}/icons/{name}.svg", f"lc/{name}.svg")
    m = re.search(r"<svg[^>]*>(.*)</svg>", svg, flags=re.S)
    if not m:
        raise KeyError(name)
    return {"t": "svg", "body": re.sub(r">\s+<", "><", m.group(1)).strip()}


_CURATED = None


def curated() -> dict:
    global _CURATED
    if _CURATED is None:
        p = ASSETS / "azure-core.json"
        _CURATED = json.loads(p.read_text()) if p.exists() else {}
    return _CURATED


# ---------------------------------------------------------------- main resolver
def resolve_one(key: str) -> tuple[dict | None, dict]:
    if ":" not in key:
        return None, {"key": key, "status": "error", "note": "missing prefix (az:, aws:, gcp:, si:, lh:, lc:, svg:)"}
    prefix, name = key.split(":", 1)
    try:
        if prefix == "svg":
            return None, {"key": key[:40] + "…", "status": "inline", "source": "drawn SVG"}
        if prefix == "az" and name in curated():
            return {"t": "img", "src": curated()[name]}, {"key": key, "status": "ok", "source": "azure-core.json"}
        if prefix in ("az", "aws", "gcp"):
            hits = search(prefix, name, 5)
            if not hits:
                return None, {"key": key, "status": "missing", "note": f"no icon in the {prefix} pack. Try --search {prefix} <word>, or draw svg:"}
            best = hits[0]
            src = f"az-icons.com · {best['label']}" if best.get("src") == "az-icons" else best["path"].rsplit("/", 1)[-1]
            rep = {"key": key, "status": "ok" if best["score"] >= 85 else "fuzzy", "source": src, "score": best["score"]}
            if rep["status"] == "fuzzy":
                rep["alternatives"] = [h["label"] for h in hits[1:4]]
            ic = {"t": "img", "src": data_uri(read_zip_svg(best))}
            if best.get("dark"):
                z, path = best["dark"]
                ic["srcDark"] = data_uri(read_zip_svg({"zip": z, "path": path}))
                rep["source"] += " (+ dark-theme twin)"
            return ic, rep
        if prefix == "si":
            return resolve_si(name), {"key": key, "status": "ok", "source": f"simple-icons@{SIMPLE_ICONS}"}
        if prefix == "sv":
            return resolve_sv(name), {"key": key, "status": "ok", "source": "svgl.app (unversioned, cached)"}
        if prefix == "lh":
            return resolve_lh(name), {"key": key, "status": "ok", "source": f"@lobehub/icons-static-svg@{LOBEHUB}"}
        if prefix == "lc":
            ic = resolve_lc(name)
            return ic, {"key": key, "status": "ok", "source": ic.pop("src_note", f"lucide-static@{LUCIDE}")}
        return None, {"key": key, "status": "error", "note": f"unknown prefix {prefix}"}
    except KeyError:
        return None, {"key": key, "status": "missing", "note": "not found at the source. Check the slug, or draw svg:"}
    except urllib.error.HTTPError as e:
        hint = " simple-icons removed some big brands; try sv:<name> (svgl.app) or lh:<name>." if prefix == "si" else ""
        return None, {"key": key, "status": "missing", "note": f"HTTP {e.code}.{hint}"}
    except Exception as e:  # noqa: BLE001
        return None, {"key": key, "status": "error", "note": str(e)}


def resolve(keys) -> tuple[dict, list]:
    icons, report = {}, []
    for k in sorted(set(k for k in keys if k)):
        ic, rep = resolve_one(k)
        if ic:
            icons[k] = ic
        report.append(rep)
    return icons, report


def print_report(report: list) -> int:
    bad = 0
    for r in report:
        st = r["status"]
        line = f"  [{st:7}] {r['key']}"
        if r.get("source"):
            line += f"  <- {r['source']}"
        if r.get("score") is not None:
            line += f"  (match {r['score']})"
        if r.get("alternatives"):
            line += f"  also: {', '.join(r['alternatives'])}"
        if r.get("note"):
            line += f"  {r['note']}"
        log(line)
        bad += st in ("missing", "error")
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("keys", nargs="*")
    ap.add_argument("--search", nargs=2, metavar=("PACK", "QUERY"))
    ap.add_argument("--out", help="write resolved icons JSON here")
    a = ap.parse_args()
    if a.search:
        for h in search(a.search[0], a.search[1], 15):
            key = h.get("slug") or h["norm"].replace(" ", "-")
            print(f"{h['score']:4}  {a.search[0]}:{key}   [{h['path']}]")
        return
    icons, report = resolve(a.keys)
    bad = print_report(report)
    if a.out:
        Path(a.out).write_text(json.dumps(icons))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
