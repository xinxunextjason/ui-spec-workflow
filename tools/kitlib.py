"""Paths and helpers for the UI spec breakdown kit."""
from __future__ import annotations

import datetime
import os
import pathlib
import re
from urllib.parse import quote, unquote, urlsplit
from zoneinfo import ZoneInfo

import yaml

KIT_ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_OUT = KIT_ROOT / "output"
DEFAULT_SRC_ROOT = pathlib.Path.home() / "ui-spec-src"
DEFAULT_TZ = "Asia/Taipei"

TAG_LISTS = ("style_tags", "type_tags", "pattern_tags", "platforms")
CONFIDENCES = ("high", "medium", "low")
SPEC_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
GIT_SHA = re.compile(r"[0-9a-f]{40}")
FRONTMATTER = re.compile(r"\A---[ \t]*\n(.*?)^---[ \t]*(?:\n|\Z)", re.M | re.S)
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})([^\n]*)$")
HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.+?)(?:[ \t]+#+)?[ \t]*$")
ORIGIN_TYPES = ("github", "online", "desktop", "iphone")
GITHUB_REPO = re.compile(r"[A-Za-z0-9._-]+/[A-Za-z0-9._-]+")
GITHUB_BLOB = re.compile(
    r"^https://github\.com/([^/]+)/([^/]+)/blob/([0-9a-f]{40})/([^#]+)"
    r"(?:#L([1-9][0-9]*)(?:-L([1-9][0-9]*))?)?$"
)
MD_LINK = re.compile(r"^\[`?([^\]`]+)`?\]\((https://[^)\s]+)\)$")


def timezone():
    return ZoneInfo(os.environ.get("UI_SPEC_TZ", DEFAULT_TZ))


# Back-compat alias used by a few call sites that previously imported TAIPEI.
def _zone():
    return timezone()


class UniqueKeysLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        keys = set()
        for key_node, _ in node.value:
            if key_node.tag == "tag:yaml.org,2002:merge":
                key = "<<"
            else:
                key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, (str, int, float, datetime.date, type(None))):
                raise yaml.constructor.ConstructorError(
                    None, None, "expected a scalar YAML key", key_node.start_mark)
            if key in keys:
                raise yaml.constructor.ConstructorError(
                    None, None, f"duplicate YAML key: {key!r}", key_node.start_mark)
            keys.add(key)
        return super().construct_mapping(node, deep=deep)


def load_yaml(text):
    return yaml.load(text, Loader=UniqueKeysLoader)


def iso_date(value):
    value = str(value)
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError(f"expected YYYY-MM-DD, got {value!r}")
    return datetime.date.fromisoformat(value)


def today():
    return datetime.datetime.now(timezone()).date()


def add_output_argument(parser, **kwargs):
    parser.add_argument(
        "--out",
        default=None,
        help="directory for finished specs and evidence (default: ./output, or $UI_SPEC_OUT)",
        **kwargs,
    )


def _resolve_configured_path(value, env_name, config_key, default, *, must_exist=False):
    if value:
        raw = value
    elif os.environ.get(env_name):
        raw = os.environ[env_name]
    else:
        raw = default
        config = KIT_ROOT / "config/output.yaml"
        if config.is_file():
            data = yaml.safe_load(config.read_text(encoding="utf-8")) or {}
            raw = data.get(config_key) or raw
    path = pathlib.Path(raw).expanduser()
    path = path.resolve() if path.is_absolute() else (KIT_ROOT / path).resolve()
    if must_exist and not path.exists():
        raise ValueError(f"{config_key} path does not exist: {path}")
    return path


def resolve_output(value=None, *, create=True):
    path = _resolve_configured_path(value, "UI_SPEC_OUT", "output_root", DEFAULT_OUT)
    if create:
        (path / "specs").mkdir(parents=True, exist_ok=True)
        (path / "evidence").mkdir(parents=True, exist_ok=True)
    elif not path.is_dir():
        raise ValueError(f"not an output directory: {path}")
    return path


def resolve_src_root(value=None):
    return _resolve_configured_path(value, "UI_SPEC_SRC", "src_root", DEFAULT_SRC_ROOT)


def resolve_taxonomy_path():
    env = os.environ.get("UI_SPEC_TAXONOMY")
    if env:
        path = pathlib.Path(env).expanduser()
        return path.resolve() if path.is_absolute() else (KIT_ROOT / path).resolve()
    config = KIT_ROOT / "config/output.yaml"
    if config.is_file():
        data = yaml.safe_load(config.read_text(encoding="utf-8")) or {}
        if data.get("taxonomy"):
            path = pathlib.Path(data["taxonomy"]).expanduser()
            return path.resolve() if path.is_absolute() else (KIT_ROOT / path).resolve()
    default = KIT_ROOT / "config/taxonomy.md"
    return default if default.is_file() else None


def split_markdown(text, path):
    match = FRONTMATTER.match(text)
    if not match:
        raise ValueError(f"{path}: missing frontmatter")
    try:
        fm = load_yaml(match[1])
    except (ValueError, yaml.YAMLError) as exc:
        raise ValueError(f"{path}: invalid frontmatter YAML: {exc}") from exc
    if not isinstance(fm, dict) or not all(isinstance(key, str) for key in fm):
        raise ValueError(f"{path}: frontmatter must be a YAML mapping with string keys")
    return fm, text[match.end():]


def read_markdown(path):
    return split_markdown(path.read_text(encoding="utf-8-sig"), path)


def markdown_parts(body):
    """Return prose (for heading/link checks) and fenced code blocks."""
    prose, blocks = [], []
    opener = None
    comment = False
    for line in body.splitlines():
        if opener is None and (comment or not FENCE.fullmatch(line)):
            visible = ""
            while line:
                if comment:
                    _, end, line = line.partition("-->")
                    if not end:
                        break
                    comment = False
                else:
                    before, start, after = line.partition("<!--")
                    visible += before
                    if not start:
                        break
                    comment, line = True, after
            line = visible
        match = FENCE.fullmatch(line)
        if opener is None:
            if match and not (match[1][0] == "`" and "`" in match[2]):
                opener, info = match[1], match[2].strip().split()
                block = []
                prose.append("")
            else:
                prose.append(line)
        elif match and match[1].startswith(opener) and not match[2].strip():
            blocks.append((info[0].lower() if info else "", "\n".join(block)))
            opener = None
        else:
            block.append(line)
    if opener:
        raise ValueError("unclosed Markdown code fence")
    return "\n".join(prose), blocks


def headings(body, level=None):
    for line in body.splitlines():
        match = HEADING.fullmatch(line)
        if match and (level is None or len(match[1]) == level):
            yield match[2]


def taxonomy():
    path = resolve_taxonomy_path()
    if path is None or not path.is_file():
        raise ValueError("taxonomy file not found (set config/taxonomy.md or UI_SPEC_TAXONOMY)")
    text = path.read_text(encoding="utf-8")
    out = {}
    for section in re.split(r"^## ", text, flags=re.M)[1:]:
        key = re.search(r"`([a-z_]+)`", section.splitlines()[0])
        if not key:
            continue
        name = key[1]
        if name == "platforms":
            out[name] = re.findall(r"`([^`]+)`", section.split("\n", 1)[1])
        elif name in (*TAG_LISTS, "source_path"):
            rows = re.findall(r"^\|\s*([^|]+?)\s*\|", section, flags=re.M)
            out[name] = [row for row in rows if row.strip() != "标签" and not re.fullmatch(r":?-+:?", row)]
    if set(out) != {*TAG_LISTS, "source_path"}:
        raise ValueError(f"{path}: missing tag group")
    return out


def tag_errors(fm, tax):
    for key in TAG_LISTS:
        if key not in fm:
            continue
        values = fm[key]
        if not isinstance(values, list) or not all(isinstance(value, str) for value in values):
            yield f"{key} must be a list of strings"
            continue
        for value in values:
            if value not in tax[key]:
                yield f"{key}: {value!r} not in taxonomy"
        if len(values) != len(set(values)):
            yield f"{key} has duplicate tags"
    if "source_path" in fm and fm["source_path"] not in tax["source_path"]:
        yield f"source_path {fm['source_path']!r} not in taxonomy"


def origin_sources(fm):
    sources = fm.get("sources")
    if not isinstance(sources, list):
        return []
    return [item for item in sources if isinstance(item, dict)]


def github_origins(fm):
    return [item for item in origin_sources(fm) if item.get("type") == "github"]


def primary_github(fm):
    items = github_origins(fm)
    return items[0] if items else None


def github_permalink(repo, commit, path, start=None, end=None):
    quoted = quote(path, safe="/")
    url = f"https://github.com/{repo}/blob/{commit}/{quoted}"
    if start:
        url += f"#L{start}" + (f"-L{end}" if end and int(end) != int(start) else "")
    return url


def parse_locator(value):
    """Return (label, url_or_none, raw) from an evidence-register locator cell."""
    value = value.strip()
    match = MD_LINK.fullmatch(value)
    if match:
        return match[1].strip(), match[2], value
    if value.startswith("`") and value.endswith("`") and len(value) >= 2:
        value = value[1:-1]
    if value.startswith(("http://", "https://")):
        return None, value, value
    return value, None, value


def parse_github_blob(url):
    match = GITHUB_BLOB.fullmatch(url)
    if not match:
        return None
    owner, name, sha, path, start, end = match.groups()
    return {
        "repo": f"{owner}/{name}",
        "commit": sha,
        "path": unquote(path),
        "start": start,
        "end": end or start,
    }


def origin_errors(sources):
    """Yield error messages for a raw-spec `sources` list. Empty or invalid fails."""
    if not isinstance(sources, list) or not sources:
        yield "sources must be a nonempty list of origin citations"
        return
    if not all(isinstance(item, dict) for item in sources):
        yield "each sources entry must be a mapping"
        return
    valid = 0
    for index, item in enumerate(sources, 1):
        prefix = f"sources[{index}]"
        kind = item.get("type")
        if kind not in ORIGIN_TYPES:
            yield f"{prefix}.type must be one of: {', '.join(ORIGIN_TYPES)}"
            continue
        required = {
            "github": ("repo", "url", "commit", "license"),
            "online": ("url", "license"),
            "desktop": ("app_name", "version", "license"),
            "iphone": ("app_name", "version", "app_store_url", "license"),
        }[kind]
        missing = [key for key in required if not (isinstance(item.get(key), str) and str(item[key]).strip())]
        if missing:
            yield f"{prefix} ({kind}) missing {', '.join(missing)}"
            continue
        try:
            iso_date(item.get("accessed"))
        except ValueError as exc:
            yield f"{prefix}.accessed: {exc}"
            continue
        if item["license"] == "NOASSERTION" and not (isinstance(item.get("license_notes"), str) and item["license_notes"].strip()):
            yield f"{prefix}.license_notes required for NOASSERTION"
            continue
        if kind == "github":
            repo = item["repo"].strip()
            if not GITHUB_REPO.fullmatch(repo):
                yield f"{prefix}.repo must be GitHub owner/name"
                continue
            commit = item["commit"].strip()
            if not GIT_SHA.fullmatch(commit):
                yield f"{prefix}.commit must be a 40-char SHA"
                continue
            url = item["url"].strip().rstrip("/")
            if url.endswith(".git"):
                url = url[:-4]
            parts = urlsplit(url)
            if (parts.scheme != "https" or parts.hostname != "github.com" or parts.username
                    or parts.path.strip("/") != repo):
                yield f"{prefix}.url must be https://github.com/{repo}"
                continue
        elif kind == "online":
            parts = urlsplit(item["url"].strip())
            if parts.scheme not in ("http", "https") or not parts.hostname or parts.username:
                yield f"{prefix}.url must be an HTTP(S) URL without credentials"
                continue
        elif kind == "iphone":
            parts = urlsplit(item["app_store_url"].strip())
            if (parts.scheme != "https" or not parts.hostname
                    or not parts.hostname.endswith("apple.com") or parts.username):
                yield f"{prefix}.app_store_url must be an https App Store URL"
                continue
        valid += 1
    if not valid:
        yield "sources must include at least one complete origin citation"
