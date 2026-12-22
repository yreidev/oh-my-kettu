#!/usr/bin/env python3
"""Validate Kettu Format 2 themes against official package, security, and contrast rules.

Optionally builds deterministic <theme-id>-<version>.zip packages with `--package <out_dir>`.
Uses only the Python standard library.
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import struct
import sys
import unicodedata
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEMES_DIR = ROOT / "themes"
README_PATH = ROOT / "README.md"

MAX_PACKAGE_BYTES = 25 * 1024 * 1024
MAX_PACKAGE_FILES = 500
MAX_MANIFEST_BYTES = 256 * 1024
MAX_CSS_BYTES = 512 * 1024
MAX_README_BYTES = 128 * 1024
MAX_PREVIEW_DIM = 4096
README_RE = re.compile(r"^README(?:\.[A-Za-z0-9-]+)?\.md$", re.I)

ASSET_CAPS: dict[str, int] = {
    ".png": 5 * 1024 * 1024,
    ".jpg": 5 * 1024 * 1024,
    ".jpeg": 5 * 1024 * 1024,
    ".webp": 5 * 1024 * 1024,
    ".gif": 5 * 1024 * 1024,
    ".avif": 5 * 1024 * 1024,
    ".svg": 512 * 1024,
    ".mp4": 15 * 1024 * 1024,
    ".webm": 15 * 1024 * 1024,
    ".woff2": 4 * 1024 * 1024,
    ".ttf": 4 * 1024 * 1024,
    ".otf": 4 * 1024 * 1024,
    ".wav": 2 * 1024 * 1024,
    ".mp3": 2 * 1024 * 1024,
    ".ogg": 2 * 1024 * 1024,
    ".m4a": 2 * 1024 * 1024,
    ".flac": 2 * 1024 * 1024,
    ".json": 512 * 1024,
}

WIN_RESERVED = {
    "con", "prn", "aux", "nul",
    *(f"com{i}" for i in range(1, 10)),
    *(f"lpt{i}" for i in range(1, 10)),
}

HANDLE_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,30}[a-z0-9])?$")
SEMVER_RE = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$")
OPTION_ID_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,47}$")

PREVIEW_TOKENS = (
    "bg-app", "bg-sidebar", "bg-surface", "bg-subtle", "bg-selected",
    "border-default", "border-subtle", "border-strong",
    "primary-from", "primary-to", "primary-foreground",
)

ALLOWED_AT_RULES = {
    "media", "supports", "container", "keyframes", "-webkit-keyframes",
    "font-face", "layer", "starting-style", "scope", "property",
}

CONTRAST_GROUPS: list[tuple[str, list[str], float]] = [
    ("text-primary", ["bg-app", "bg-sidebar", "bg-surface", "bg-subtle", "bg-code-inline", "bg-code-block", "bg-hover", "bg-selected", "bg-raised", "danger-tint", "success-tint", "info-tint", "warning-tint"], 4.5),
    ("text-secondary", ["bg-app", "bg-sidebar", "bg-surface", "bg-subtle", "bg-code-block", "bg-hover", "bg-selected", "bg-raised"], 4.5),
    ("text-tertiary", ["bg-app", "bg-sidebar", "bg-surface", "bg-subtle", "bg-code-block", "bg-hover", "bg-raised"], 4.5),
    ("text-placeholder", ["bg-surface", "bg-app", "bg-sidebar"], 4.5),
    ("attention", ["bg-app", "bg-sidebar", "bg-surface"], 4.5),
    ("code-inline", ["bg-code-inline"], 4.5),
    ("danger", ["bg-app", "bg-sidebar", "bg-surface", "bg-subtle", "bg-code-block", "bg-hover", "danger-tint"], 4.5),
    ("success", ["bg-app", "bg-sidebar", "bg-surface", "bg-code-block", "success-tint"], 4.5),
    ("info", ["bg-app", "bg-sidebar", "bg-surface", "info-tint", "info-tint-hover"], 4.5),
    ("merged", ["bg-app", "bg-sidebar", "bg-surface", "bg-subtle", "bg-hover", "bg-selected"], 4.5),
    ("warning", ["bg-app", "bg-sidebar", "bg-surface", "warning-tint"], 4.5),
    ("link", ["bg-app", "bg-surface", "bg-subtle"], 4.5),
    ("link-hover", ["bg-app", "bg-surface", "bg-subtle"], 4.5),
    ("switch-on", ["bg-app", "bg-sidebar", "bg-surface"], 3.0),
    ("control-on", ["bg-app", "bg-sidebar", "bg-surface"], 3.0),
    ("send", ["bg-surface"], 3.0),
    ("on-fill", ["send"], 3.0),
    ("bg-surface", ["text-primary", "attention"], 4.5),
    ("primary-foreground", ["primary-from", "primary-hover-from"], 4.5),
    ("bg-app", ["text-primary"], 4.5),
    ("toast-foreground", ["toast"], 4.5),
    ("tooltip-fg", ["tooltip-bg"], 4.5),
]

REGION_FOR_BG = {"bg-sidebar": "sidebar", "bg-app": "thread", "bg-surface": "composer"}
BASES = ("bg-app", "bg-sidebar", "bg-surface")
BLACK = (0.0, 0.0, 0.0, 1.0)
WHITE = (255.0, 255.0, 255.0, 1.0)


def to_handle(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    slug = re.sub(r"-{2,}", "-", slug)
    return slug[:32].strip("-")


def check_magic(ext: str, data: bytes) -> bool:
    if ext == ".png":
        return data.startswith(b"\x89PNG\r\n\x1a\n")
    if ext in (".jpg", ".jpeg"):
        return data.startswith(b"\xff\xd8\xff")
    if ext == ".gif":
        return data.startswith((b"GIF87a", b"GIF89a"))
    if ext == ".webp":
        return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    if ext == ".avif":
        return len(data) >= 12 and data[4:8] == b"ftyp" and any(b in data[8:16] for b in (b"avif", b"avis", b"mif1"))
    if ext == ".mp4":
        return len(data) >= 12 and data[4:8] == b"ftyp"
    if ext == ".webm":
        return data.startswith(b"\x1a\x45\xdf\xa3")
    if ext == ".woff2":
        return data.startswith(b"wOF2")
    if ext == ".ttf":
        return data.startswith((b"\x00\x01\x00\x00", b"true"))
    if ext == ".otf":
        return data.startswith(b"OTTO")
    if ext == ".wav":
        return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WAVE"
    if ext == ".ogg":
        return data.startswith(b"OggS")
    if ext == ".flac":
        return data.startswith(b"fLaC")
    if ext == ".mp3":
        return data.startswith(b"ID3") or (len(data) >= 2 and data[0] == 0xFF and (data[1] & 0xE0) == 0xE0)
    if ext == ".m4a":
        return len(data) >= 12 and data[4:8] == b"ftyp"
    return True


def image_dimensions(ext: str, data: bytes) -> tuple[int, int] | None:
    if ext == ".png" and len(data) >= 24 and data.startswith(b"\x89PNG\r\n\x1a\n"):
        return struct.unpack(">II", data[16:24])
    if ext in (".jpg", ".jpeg") and data.startswith(b"\xff\xd8"):
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                break
            marker = data[i + 1]
            if marker in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return (w, h)
            if marker in (0xD8, 0xD9):
                i += 2
                continue
            if i + 4 > len(data):
                break
            seg_len = struct.unpack(">H", data[i + 2:i + 4])[0]
            i += 2 + seg_len
    if ext == ".webp" and len(data) >= 30 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        chunk = data[12:16]
        if chunk == b"VP8X":
            w = 1 + int.from_bytes(data[24:27], "little")
            h = 1 + int.from_bytes(data[27:30], "little")
            return (w, h)
        if chunk == b"VP8L" and len(data) >= 25:
            bits = struct.unpack("<I", data[21:25])[0]
            return ((bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1)
    return None


def parse_color(value: str | None) -> tuple[float, float, float, float] | None:
    if not isinstance(value, str):
        return None
    s = value.strip().lower()
    if s == "transparent":
        return (0.0, 0.0, 0.0, 0.0)
    if s.startswith("#"):
        h = s[1:]
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        elif len(h) == 4:
            h = "".join(c * 2 for c in h)
        if len(h) == 6 and re.fullmatch(r"[0-9a-f]{6}", h):
            return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 1.0)
        if len(h) == 8 and re.fullmatch(r"[0-9a-f]{8}", h):
            return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(h[6:8], 16) / 255.0)
        return None
    if s.startswith(("rgb(", "rgba(")) and s.endswith(")"):
        inner = s[s.index("(") + 1:-1]
        if "/" in inner:
            rgb_part, a_part = inner.split("/", 1)
            a_str = a_part.strip()
            a = float(a_str[:-1]) / 100.0 if a_str.endswith("%") else float(a_str)
            nums = [float(x) for x in rgb_part.replace(",", " ").split()]
        else:
            nums = [float(x) for x in inner.replace(",", " ").split()]
            a = nums[3] if len(nums) == 4 else 1.0
        if len(nums) >= 3:
            return (nums[0], nums[1], nums[2], max(0.0, min(1.0, a)))
    return None


def composite(fg: tuple[float, float, float, float], bg: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
    a = fg[3] + bg[3] * (1.0 - fg[3])
    if a == 0:
        return (0.0, 0.0, 0.0, 0.0)
    return (
        (fg[0] * fg[3] + bg[0] * bg[3] * (1.0 - fg[3])) / a,
        (fg[1] * fg[3] + bg[1] * bg[3] * (1.0 - fg[3])) / a,
        (fg[2] * fg[3] + bg[2] * bg[3] * (1.0 - fg[3])) / a,
        a,
    )


def luminance(c: tuple[float, float, float, float]) -> float:
    def lin(v: float) -> float:
        x = v / 255.0
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2])


def contrast_ratio(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> float:
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def merge_bg(base: dict, patch: dict | None) -> dict | None:
    if patch is None:
        return None
    src = patch.get("src", base.get("src"))
    if not src:
        return None
    out = dict(base)
    out["src"] = src
    for key in ("fit", "position", "overlay", "overlayOpacity", "blur", "opacity"):
        if key in patch:
            if key == "overlay" and patch[key] is None:
                out.pop("overlay", None)
            else:
                out[key] = patch[key]
    return out


def apply_options(theme: dict, selections: dict) -> dict:
    cur = copy.deepcopy(theme)
    for opt in cur.get("options", []):
        oid = opt["id"]
        val = selections.get(oid, opt.get("default"))
        patch = None
        if opt["type"] == "choice":
            match = next((c for c in opt["choices"] if c["value"] == val), None)
            patch = match.get("patch") if match else None
        elif opt["type"] == "toggle":
            patch = opt.get("whenTrue") if val else opt.get("whenFalse")
        elif opt["type"] == "range":
            target = opt.get("target", "")
            if target.startswith("backgrounds."):
                _, reg, prop = target.split(".")
                for mode in ("light", "dark"):
                    if mode in cur and reg in cur[mode].get("backgrounds", {}):
                        cur[mode]["backgrounds"][reg][prop] = val
            continue
        if patch:
            for mode in ("light", "dark"):
                if mode not in cur:
                    continue
                mp = patch.get(mode)
                if not mp:
                    continue
                if "colors" in mp:
                    cur[mode].setdefault("colors", {}).update(mp["colors"])
                if "tokens" in mp:
                    cur[mode].setdefault("tokens", {}).update(mp["tokens"])
                if "backgrounds" in mp:
                    for reg, rpatch in mp["backgrounds"].items():
                        base_r = cur[mode].get("backgrounds", {}).get(reg, {})
                        merged = merge_bg(base_r, rpatch)
                        if merged is None:
                            cur[mode].get("backgrounds", {}).pop(reg, None)
                        else:
                            cur[mode].setdefault("backgrounds", {})[reg] = merged
    return cur


def check_contrast(theme: dict) -> list[str]:
    modes = [m for m in ("light", "dark") if m in theme]
    choice_opts = [o for o in theme.get("options", []) if o.get("type") == "choice"]
    range_opts = [o for o in theme.get("options", []) if o.get("type") == "range" and o.get("target", "").startswith("backgrounds.")]

    combos: list[dict] = [{}]
    for opt in choice_opts:
        combos = [{**c, opt["id"]: ch["value"]} for c in combos for ch in opt["choices"]]
    for opt in range_opts:
        samples = sorted({opt["default"], opt["min"], opt["max"]})
        combos = [{**c, opt["id"]: s} for c in combos for s in samples]

    seen_errors: set[str] = set()
    errors: list[str] = []

    def bg_under(bg: dict, surf: tuple[float, float, float, float] | None, win_bases: list[tuple[float, float, float, float]]) -> list[tuple[float, float, float, float]]:
        op = float(bg.get("opacity", 1))
        ov = parse_color(bg.get("overlay")) if bg.get("overlay") else None
        ov_a = (ov[3] * float(bg.get("overlayOpacity", 1))) if ov else 0.0
        ov_l = (ov[0], ov[1], ov[2], ov_a) if ov else (0.0, 0.0, 0.0, 0.0)
        under_bases = [surf] if (surf and surf[3] == 1.0) else (win_bases or [BLACK, WHITE])
        out = []
        for ub in under_bases:
            for ext in (BLACK, WHITE):
                mp = composite((ext[0], ext[1], ext[2], op), ub) if op < 1.0 else ext
                out.append(composite(ov_l, mp))
        return out

    for sel in combos:
        resolved = apply_options(theme, sel)
        for mode in modes:
            variant = resolved[mode]
            raw_cols = variant.get("colors", {})
            cols = {**raw_cols, "on-fill": raw_cols.get("on-fill", "#ffffff")}
            bgs = variant.get("backgrounds", {})
            read = lambda tok: parse_color(cols.get(tok))
            raw_win = bg_under(bgs["window"], read("bg-sidebar") or read("bg-app"), [BLACK, WHITE]) if "window" in bgs else []
            bases: list[tuple[float, float, float, float]] = []
            for tok in BASES:
                c = read(tok)
                reg = REGION_FOR_BG.get(tok)
                rbg = bgs.get(reg) if reg else None
                if rbg:
                    s = bg_under(rbg, c, raw_win)
                    bases.extend([composite(c, x) for x in s] if (c and c[3] < 1.0) else s)
                elif c and c[3] == 1.0:
                    bases.append(c)
            for fg, on_list, min_ratio in CONTRAST_GROUPS:
                fgc = read(fg)
                if not fgc:
                    continue
                for bg in on_list:
                    bgc = read(bg)
                    reg = REGION_FOR_BG.get(bg)
                    rbg = bgs.get(reg) if reg else None
                    if rbg:
                        s = bg_under(rbg, bgc, raw_win)
                        unders = [composite(bgc, x) for x in s] if (bgc and bgc[3] < 1.0) else s
                    else:
                        if not bgc or bgc[3] == 0.0:
                            continue
                        if bgc[3] < 1.0:
                            backdrop = bases + raw_win if raw_win else bases
                            unders = [composite(bgc, b) for b in backdrop]
                        else:
                            unders = [bgc]
                    if not unders:
                        continue
                    ratio = min(contrast_ratio(fgc, u) for u in unders)
                    if ratio < min_ratio:
                        label = ", ".join(f"{k}={v}" for k, v in sel.items()) or "default"
                        key = f"{mode}:{fg}:{bg}:{ratio:.2f}"
                        if key not in seen_errors:
                            seen_errors.add(key)
                            errors.append(f"contrast {mode} ({label}): {fg} on {bg} = {ratio:.2f}:1 < {min_ratio}:1")
    return errors


def check_css(css_path: Path, asset_paths: set[str]) -> list[str]:
    errors: list[str] = []
    raw = css_path.read_bytes()
    if len(raw) > MAX_CSS_BYTES:
        errors.append(f"theme.css exceeds {MAX_CSS_BYTES} bytes ({len(raw)})")
    if b"\x00" in raw:
        errors.append("theme.css contains null bytes")
    text = raw.decode("utf-8")
    if re.search(r"</style|<script", text, re.I):
        errors.append("theme.css contains forbidden HTML breakout tag")
    stripped = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    for m in re.finditer(r"@([a-zA-Z-]+)", stripped):
        at_name = m.group(1).lower()
        if at_name not in ALLOWED_AT_RULES:
            errors.append(f"theme.css uses disallowed at-rule @{at_name}")
    for bad in ("expression(", "element(", "behavior:", "-moz-binding:"):
        if bad in stripped.lower():
            errors.append(f"theme.css contains forbidden construct: {bad}")
    for m in re.finditer(r"url\(\s*['\"]?([^'\")]+)['\"]?\s*\)", stripped, re.I):
        target = m.group(1).strip()
        if re.match(r"^(https?:|data:|blob:|file:|//)", target, re.I):
            errors.append(f"theme.css uses external/disallowed url(): {target}")
        else:
            clean = target.split("#", 1)[0]
            if ".." in clean.split("/") or not clean.startswith("assets/") or clean not in asset_paths:
                errors.append(f"theme.css references invalid/missing asset url(): {target}")
    for m in re.finditer(r"\bcontent\s*:\s*([^;}{]+)", stripped, re.I):
        val = m.group(1).strip().lower()
        if val not in ("none", "normal", '""', "''") and "url(" not in val and "counter" not in val:
            errors.append(f"theme.css uses disallowed content value: {m.group(1).strip()}")
    return errors


def check_svg(svg_path: Path) -> list[str]:
    errors: list[str] = []
    raw = svg_path.read_bytes()
    if len(raw) > ASSET_CAPS[".svg"]:
        errors.append(f"{svg_path.name} exceeds 512 KiB")
    text = raw.decode("utf-8")
    low = text.lower()
    for bad in ("<script", "<foreignobject", "<iframe", "<object", "<embed", "<form", "<!doctype", "<!entity"):
        if bad in low:
            errors.append(f"{svg_path.name} contains forbidden SVG token: {bad}")
    if re.search(r"\bon[a-z]+\s*=", low):
        errors.append(f"{svg_path.name} contains inline event handler attribute")
    for m in re.finditer(r"\b(?:href|xlink:href|src)\s*=\s*['\"]([^'\"]+)['\"]", text, re.I):
        val = m.group(1).strip()
        if not val.startswith("#") and not val.startswith("assets/"):
            errors.append(f"{svg_path.name} contains external href/src: {val}")
    return errors


def read_readme_versions() -> dict[str, str]:
    versions: dict[str, str] = {}
    if not README_PATH.is_file():
        return versions
    for line in README_PATH.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\|\s*`themes/([^`]+)`\s*\|[^|]+\|\s*`([^`]+)`\s*\|", line)
        if m:
            versions[m.group(1)] = m.group(2)
    return versions


def check_theme(theme_dir: Path, readme_versions: dict[str, str]) -> tuple[dict | None, list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    theme_id = theme_dir.name

    top_entries = sorted(p.name for p in theme_dir.iterdir())
    allowed_top = {"theme.json", "theme.css", "assets"}
    extra_top = [name for name in top_entries if name not in allowed_top and not README_RE.match(name)]
    if extra_top:
        errors.append(f"disallowed top-level entries: {extra_top}")
    for name in top_entries:
        if README_RE.match(name):
            rp = theme_dir / name
            if rp.is_file():
                raw = rp.read_bytes()
                if len(raw) > MAX_README_BYTES:
                    errors.append(f"{name} exceeds 128 KiB ({len(raw)} bytes)")
                if raw.startswith(b"\xef\xbb\xbf") or b"\x00" in raw:
                    errors.append(f"{name} must be clean UTF-8 without BOM or null bytes")
                try:
                    raw.decode("utf-8")
                except UnicodeDecodeError as exc:
                    errors.append(f"{name} invalid UTF-8: {exc}")

    files: list[Path] = []
    seen_norm: dict[str, str] = {}
    total_bytes = 0
    for p in sorted(theme_dir.rglob("*")):
        if p.is_symlink():
            errors.append(f"symlink not allowed: {p.relative_to(theme_dir)}")
            continue
        rel = p.relative_to(theme_dir).as_posix()
        norm = unicodedata.normalize("NFC", rel).lower()
        if norm in seen_norm:
            errors.append(f"case/Unicode path collision: {rel} vs {seen_norm[norm]}")
        seen_norm[norm] = rel
        for seg in p.relative_to(theme_dir).parts:
            if seg in ("..", ".") or seg.split(".")[0].lower() in WIN_RESERVED:
                errors.append(f"unsafe or Windows-reserved path segment: {rel}")
        if p.is_file():
            files.append(p)
            total_bytes += p.stat().st_size

    if len(files) > MAX_PACKAGE_FILES:
        errors.append(f"too many files: {len(files)} > {MAX_PACKAGE_FILES}")
    if total_bytes > MAX_PACKAGE_BYTES:
        errors.append(f"package exceeds 25 MiB: {total_bytes / (1024 * 1024):.2f} MiB")

    manifest_path = theme_dir / "theme.json"
    if not manifest_path.is_file():
        errors.append("missing required theme.json")
        return None, errors, warnings
    manifest_raw = manifest_path.read_bytes()
    if len(manifest_raw) > MAX_MANIFEST_BYTES:
        errors.append(f"theme.json exceeds 256 KiB ({len(manifest_raw)} bytes)")
    if manifest_raw.startswith(b"\xef\xbb\xbf") or b"\x00" in manifest_raw:
        errors.append("theme.json must be clean UTF-8 without BOM or null bytes")
    try:
        theme = json.loads(manifest_raw.decode("utf-8"))
    except Exception as exc:
        errors.append(f"theme.json invalid JSON: {exc}")
        return None, errors, warnings

    if theme.get("kettuTheme") != 2:
        errors.append(f"kettuTheme must be 2, got {theme.get('kettuTheme')!r}")

    name = theme.get("name")
    if not isinstance(name, str) or not (1 <= len(name) <= 64):
        errors.append("name must be 1..64 characters")
    else:
        slug = to_handle(name)
        if not slug or not HANDLE_RE.match(slug):
            errors.append(f"name {name!r} produces invalid/empty Marketplace slug {slug!r} (include ASCII letters/digits in name, put pure localized title in locales)")
        elif slug == "kettu":
            errors.append("name cannot slugify to reserved 'kettu'")

    version = theme.get("version")
    if not isinstance(version, str) or len(version) > 32 or not SEMVER_RE.match(version):
        errors.append(f"version must be valid SemVer (<= 32 chars), got {version!r}")
    elif theme_id in readme_versions and readme_versions[theme_id] != version:
        errors.append(f"version mismatch: theme.json={version!r} vs README.md={readme_versions[theme_id]!r}")

    desc = theme.get("description")
    if not isinstance(desc, str) or not (1 <= len(desc) <= 280):
        errors.append("description is required for publishing and must be <= 280 chars")

    if "author" in theme and (not isinstance(theme["author"], str) or len(theme["author"]) > 100):
        errors.append("author must be a string <= 100 chars")
    if "license" in theme and (not isinstance(theme["license"], str) or len(theme["license"]) > 64):
        errors.append("license must be a string <= 64 chars")

    modes = [m for m in ("light", "dark") if m in theme]
    if not modes:
        errors.append("must define at least one of 'light' or 'dark'")
    for m in modes:
        cols = theme[m].get("colors", {})
        missing_prev = [t for t in PREVIEW_TOKENS if t not in cols]
        if missing_prev:
            errors.append(f"{m}.colors missing PREVIEW_TOKENS: {missing_prev}")

    options = theme.get("options", [])
    if len(options) > 8:
        errors.append(f"options exceeds limit 8: {len(options)}")
    seen_ids: set[str] = set()
    for opt in options:
        oid = opt.get("id", "")
        if not OPTION_ID_RE.match(oid) or oid in seen_ids:
            errors.append(f"invalid or duplicate option id: {oid!r}")
        seen_ids.add(oid)

    assets_dir = theme_dir / "assets"
    asset_paths: set[str] = set()
    if assets_dir.is_dir():
        for p in sorted(assets_dir.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(theme_dir).as_posix()
            asset_paths.add(rel)
            ext = p.suffix.lower()
            if ext not in ASSET_CAPS:
                errors.append(f"disallowed asset extension: {rel}")
                continue
            data = p.read_bytes()
            if len(data) > ASSET_CAPS[ext]:
                errors.append(f"asset exceeds size cap ({ASSET_CAPS[ext]} bytes): {rel} ({len(data)})")
            if ext == ".svg":
                errors.extend(f"{rel}: {e}" for e in check_svg(p))
            elif ext == ".json":
                try:
                    ct = json.loads(data.decode("utf-8"))
                    if not isinstance(ct, dict) or ("colors" not in ct and "tokenColors" not in ct and "settings" not in ct):
                        errors.append(f"invalid TextMate code theme JSON: {rel}")
                except Exception as exc:
                    errors.append(f"invalid JSON asset {rel}: {exc}")
            elif not check_magic(ext, data):
                errors.append(f"invalid magic bytes for {rel}")

    preview = theme.get("preview")
    if preview is not None:
        p = theme_dir / preview
        if not p.is_file():
            errors.append(f"missing preview asset: {preview}")
        else:
            dims = image_dimensions(p.suffix.lower(), p.read_bytes())
            if dims and (dims[0] > MAX_PREVIEW_DIM or dims[1] > MAX_PREVIEW_DIM):
                errors.append(f"preview dimensions exceed {MAX_PREVIEW_DIM}x{MAX_PREVIEW_DIM}: {dims}")

    referenced: set[str] = set()
    def walk_refs(obj: object) -> None:
        if isinstance(obj, str) and obj.startswith("assets/"):
            referenced.add(obj)
        elif isinstance(obj, dict):
            for v in obj.values():
                walk_refs(v)
        elif isinstance(obj, list):
            for v in obj:
                walk_refs(v)
    walk_refs(theme)

    css_path = theme_dir / "theme.css"
    if css_path.is_file():
        errors.extend(check_css(css_path, asset_paths))
        for m in re.finditer(r"url\(\s*['\"]?(assets/[^'\"#)\s]+)", css_path.read_text(encoding="utf-8"), re.I):
            referenced.add(m.group(1))

    missing = sorted(referenced - asset_paths)
    if missing:
        errors.append(f"missing referenced assets: {missing}")
    unreferenced = sorted(asset_paths - referenced)
    if unreferenced:
        warnings.append(f"unreferenced assets: {unreferenced}")

    errors.extend(check_contrast(theme))
    return theme, errors, warnings


def package_theme(theme_dir: Path, version: str, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    zip_path = out_dir / f"{theme_dir.name}-{version}.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for p in sorted(theme_dir.rglob("*")):
            if not p.is_file() or p.is_symlink():
                continue
            rel = p.relative_to(theme_dir).as_posix()
            info = zipfile.ZipInfo(rel, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, p.read_bytes())
    return zip_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Lint and optionally package Kettu Format 2 themes.")
    parser.add_argument("--package", type=Path, default=None, help="Output directory for deterministic .zip packages.")
    args = parser.parse_args()

    if not THEMES_DIR.is_dir():
        print("No themes/ directory found.", file=sys.stderr)
        return 1

    theme_dirs = sorted(p for p in THEMES_DIR.iterdir() if p.is_dir())
    if not theme_dirs:
        print("No theme directories found under themes/.", file=sys.stderr)
        return 1

    readme_versions = read_readme_versions()
    failed = False
    for td in theme_dirs:
        theme, errors, warnings = check_theme(td, readme_versions)
        file_count = sum(1 for p in td.rglob("*") if p.is_file())
        size_mb = sum(p.stat().st_size for p in td.rglob("*") if p.is_file()) / (1024 * 1024)
        if errors:
            failed = True
            print(f"[FAIL] {td.name} ({file_count}/{MAX_PACKAGE_FILES} files, {size_mb:.2f} MiB)")
            for e in errors:
                print(f"  ERROR: {e}")
        else:
            ver = theme["version"]
            slug = to_handle(theme["name"])
            print(f"[PASS] {td.name} slug={slug!r} v{ver} ({file_count}/{MAX_PACKAGE_FILES} files, {size_mb:.2f} MiB)")
            if args.package is not None:
                zp = package_theme(td, ver, args.package)
                print(f"  PACKAGED: {zp.relative_to(ROOT) if zp.is_relative_to(ROOT) else zp} ({zp.stat().st_size / (1024 * 1024):.2f} MiB)")
        for w in warnings:
            print(f"  WARN: {w}")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
