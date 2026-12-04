#!/usr/bin/env python3
"""每日 GitHub 候选收集（确定性部分）：搜索 + 趋势 + 精选清单 → 机械预筛 → 候选池 JSON。

语义挑选（哪几个真正值得拆、为什么）由 Bot 读池子后自己判断，见 skills/github-ui-collector/SKILL.md。
本脚本不做关键词路由，也不替维护者做决定。

用法：python3 tools/collect_github.py [--out state/pool-YYYY-MM-DD.json] [--no-trending] [--no-awesome] [--limit-queries N]
在本工具包根目录运行。候选账本和池子写在本工具包的 state/，不写进输出目录。
依赖：已登录的 gh CLI；curl（取 trending 页面）；PyYAML。
"""
import argparse
import base64
import datetime
import json
import pathlib
import re
import subprocess
import sys
import time
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit

import yaml

from kitlib import KIT_ROOT, iso_date, load_yaml, today, timezone
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"


class FetchError(RuntimeError):
    pass


def gh_json(args, *, missing_ok=False):
    for attempt in range(3):
        result = subprocess.run(["gh", *args], capture_output=True, text=True, timeout=60)
        if result.returncode == 0:
            return json.loads(result.stdout)
        reason = result.stderr.strip()
        if missing_ok and "(HTTP 404)" in reason:
            return None
        if "rate limit" in reason.lower() and attempt < 2:
            time.sleep(20 * (attempt + 1))
            continue
        raise FetchError(f"gh {' '.join(args[:3])}: {reason[:200] or f'exit {result.returncode}'}")


def from_search(query, limit=30):
    args = ["search", "repos", "--sort", "updated", "--limit", str(limit), "--visibility", "public", "--json", "fullName", "--", query]
    rows = gh_json(args)
    if not isinstance(rows, list):
        raise FetchError("gh search repos returned an unexpected response")
    return [{"repo": row["fullName"], "via": f"gh search「{query}」"} for row in rows]


def from_trending(lang):
    result = subprocess.run(
        ["curl", "-fsSL", "--max-time", "30", "-A", UA, f"https://github.com/trending/{lang}?since=daily"],
        capture_output=True, text=True, timeout=35,
    )
    if result.returncode:
        raise FetchError(f"GitHub Trending ({lang}): {result.stderr.strip()[:200]}")
    repos = re.findall(r'href="/([\w.-]+/[\w.-]+)/stargazers"', result.stdout)
    return [{"repo": repo, "via": f"trending/{lang}"} for repo in dict.fromkeys(repos)]


def readme_text(repo, *, missing_ok=False):
    data = gh_json(["api", f"repos/{repo}/readme"], missing_ok=missing_ok)
    if data is None and missing_ok:
        return ""
    if not isinstance(data, dict) or data.get("encoding") != "base64" or not isinstance(data.get("content"), str):
        raise FetchError(f"{repo}: README response did not include base64 content")
    return base64.b64decode("".join(data["content"].split()), validate=True).decode("utf-8", "replace")


def from_awesome(list_repo):
    text = readme_text(list_repo)
    repos = re.findall(r"https?://github\.com/([A-Za-z0-9-]+/[A-Za-z0-9_.-]+)", text, flags=re.I)
    out = []
    for repo in dict.fromkeys(repo.removesuffix(".git") for repo in repos):
        if repo.lower() == list_repo.lower() or repo.split("/")[0].lower() in ("sponsors", "topics", "orgs", "features", "apps"):
            continue
        out.append({"repo": repo, "via": f"awesome:{list_repo}"})
    return out


def details(repo):
    d = gh_json(["api", f"repos/{repo}"], missing_ok=True)
    if d is None: return None
    if type(d.get("private")) is not bool:
        raise FetchError(f"{repo}: repository response is missing visibility")
    timestamp = d.get("pushed_at")
    pushed_at = ""
    if timestamp:
        date = datetime.datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        if date.utcoffset() is None:
            raise FetchError(f"{repo}: pushed_at is missing a time zone")
        pushed_at = date.astimezone(timezone()).date().isoformat()
    return {
        "repo": d["full_name"], "url": d["html_url"], "description": d.get("description") or "",
        "stars": d.get("stargazers_count", 0), "license": (d.get("license") or {}).get("spdx_id"),
        "pushed_at": pushed_at, "language": d.get("language"), "archived": d.get("archived"),
        "fork": d.get("fork"), "private": d.get("private"), "homepage": d.get("homepage") or "", "topics": d.get("topics") or [],
    }


def readme_signals(repo):
    text = readme_text(repo, missing_ok=True)
    images = len(re.findall(r"!\[[^\]]*\]\([^)]+\)|<img\s", text, flags=re.I))
    links = re.findall(r"(?<!!)\[([^\]\n]+)\]\(<?https?://([^\s)>]+)", text, flags=re.I)
    demo = sum(bool(re.search(r"\b(?:demo|preview|live|playground)\b|在线", label, flags=re.I))
               for label, url in links if urlsplit("https://" + url).hostname != "github.com")
    plain = re.sub(r"<[^>]+>|!\[[^\]]*\]\([^)]+\)|\[([^\]]*)\]\([^)]+\)", r"\1", text)
    plain = re.sub(r"\s+", " ", plain).strip()
    return {"images": images, "demo_links": demo, "excerpt": plain[:600]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--no-trending", action="store_true")
    ap.add_argument("--no-awesome", action="store_true")
    ap.add_argument("--limit-queries", type=int, default=0)
    a = ap.parse_args()
    if a.limit_queries < 0:
        ap.error("--limit-queries must be non-negative")
    return collect(a)


def collect(a):
    out = output_path(a.out)
    cfg = load_yaml((KIT_ROOT / "config/sources.yaml").read_text(encoding="utf-8"))
    pf = cfg["prefilter"]
    ledger_path = KIT_ROOT / "state/candidates.json"
    ledger = json.loads(ledger_path.read_text()) if ledger_path.exists() else {"repos": {}}
    run_date = today()
    previous = {key.lower(): value for key, value in ledger["repos"].items()}

    raw = []
    qs = cfg.get("search_queries", [])
    if a.limit_queries: qs = qs[: a.limit_queries]
    for q in qs: raw += from_search(q)
    if not a.no_trending:
        for lang in cfg.get("trending", {}).get("languages", []): raw += from_trending(lang)
    if not a.no_awesome:
        for lst in cfg.get("awesome_lists", []): raw += from_awesome(lst)

    seen_via = {}
    for r in raw: seen_via.setdefault(r["repo"].lower(), (r["repo"], set()))[1].add(r["via"])
    stats = {"raw": len(raw), "unique": len(seen_via), "dropped": {}}
    def drop(reason): stats["dropped"][reason] = stats["dropped"].get(reason, 0) + 1

    pool = []
    for key, (repo, vias) in seen_via.items():
        prev = previous.get(key)
        if prev:
            dec = prev.get("decision")
            if dec in ("kept", "dropped", "pending"): drop(f"already_{dec}"); continue
            if dec == "expired":
                if prev.get("reproposed"):
                    drop("already_reproposed")
                    continue
                if (run_date - iso_date(prev["decided_at"])).days < 30:
                    drop("expired_recent")
                    continue
        if len(pool) >= pf["max_pool"] * 3: break
        d = details(repo)
        if not d: drop("not_found"); continue
        if d.pop("private"): drop("private"); continue
        trending = any(v.startswith("trending/") for v in vias)
        if pf.get("exclude_archived") and d["archived"]: drop("archived"); continue
        if pf.get("exclude_forks") and d["fork"]: drop("fork"); continue
        if d["stars"] < (pf["min_stars_trending"] if trending else pf["min_stars"]): drop("stars"); continue
        if pf.get("require_license") and not d["license"]: drop("no_license"); continue
        if d["language"] not in pf["ui_languages"]: drop("language"); continue
        if (not d["pushed_at"] or (run_date - iso_date(d["pushed_at"])).days > pf["pushed_within_days"]):
            drop("stale"); continue
        d["via"] = sorted(vias)
        pool.append(d)

    # 粗排只按来源数和星数。演示与图片信号随后附给人工筛选。
    pool.sort(key=lambda d: (-len(d["via"]), -d["stars"], d["repo"].lower()))
    pool = pool[: pf["max_pool"]]
    for d in pool:
        d["readme"] = readme_signals(d["repo"])
        d["has_demo"] = bool(d["homepage"]) or d["readme"]["demo_links"] > 0
    if out is None:
        out = output_path(KIT_ROOT / f"state/pool-{run_date.isoformat()}.json")
    payload = {"date": run_date.isoformat(),
               "generated_at": datetime.datetime.now(timezone()).isoformat(timespec="minutes"),
               "stats": stats, "pool": pool}
    temp_path = None
    try:
        with NamedTemporaryFile(dir=out.parent, mode="w", encoding="utf-8", delete=False) as fh:
            temp_path = pathlib.Path(fh.name)
            json.dump(payload, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        temp_path.replace(out)
    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink()
    print(f"pool={len(pool)} raw={stats['raw']} unique={stats['unique']} dropped={stats['dropped']} -> {out}")
    return 0


def output_path(value):
    if value is None:
        return None
    requested = pathlib.Path(value).absolute()
    out = requested.resolve()
    if (requested.is_relative_to(KIT_ROOT) or out.is_relative_to(KIT_ROOT)) and (
            out.parent != KIT_ROOT / "state" or not re.fullmatch(r"pool-.+\.json", out.name)):
        raise ValueError("pool output in the kit must use state/pool-*.json")
    return out


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (FetchError, OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired, yaml.YAMLError) as exc:
        sys.exit(f"ERROR {exc}")
