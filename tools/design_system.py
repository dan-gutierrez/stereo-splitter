"""Copy the values of the page into design-system/project/.

    python tools/design_system.py           write tokens.json, bundle.css, font, mark and icons
    python tools/design_system.py --check   fail when they are out of date

Everything comes from shells/web. Notes on use are kept here, because the
stylesheet has no place for them.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "shells" / "web"
OUT = ROOT / "design-system" / "project"

USAGE = {
    "accent": "The one brand color: main button fill, slider fill, stem icons, links, focus ring. As text it is below 4.5:1 on every light ground.",
    "success": "GPU badge dot, switch that is on, mono-safe mark. Marks and fills; as text it is readable in dark only.",
    "warning": "CPU badge dot, model-missing dot, mark for some mono loss. As text it is readable in dark only.",
    "danger": "Error banner and failed chat message, mark for collapse in mono. As text it is below 4.5:1 in light.",
    "bg": "Page ground.",
    "card": "Card ground.",
    "menu-bg": "Ground of the stems menu and the toast.",
    "text": "Main text on bg, card and menu-bg.",
    "muted": "Second-level text on bg, card and menu-bg: labels, captions, placeholders.",
    "sep": "Hairlines, and the outline of ghost buttons, chips and tags.",
    "control": "Quiet fill: segmented control, badge, chat field, hover.",
    "control-strong": "Drop zone outline, wave bars at rest, switch that is off.",
    "track": "Slider track right of the thumb.",
    "card-border": "Edge of a card, menu or toast.",
    "seg-active": "The moving part of a segmented control.",
    "header-bg": "Header ground, over a 20px blur.",
    "accent-tint": "Tinted button, stem icon ground, your own chat message, drop zone while a file is over it.",
    "danger-tint": "Ground of the error banner and a failed chat message.",
    "danger-border": "Outline of the error banner and a failed chat message.",
    "shadow": "Cards. None in dark.",
    "seg-shadow": "The moving part of a segmented control.",
    "menu-shadow": "Stems menu and toast.",
}

# Type styles, by the selector that sets them. The sample is real text from the page.
TYPE = [
    ("Titles", [
        ("hero-h1", ".hero h1", "Put any song anywhere in the room."),
        ("track-name", ".track-name", "demo-song"),
        ("wordmark", ".wordmark", "Stereo Splitter"),
        ("card-title", ".card-title", "Master effects"),
        ("stem-name", ".stem-name", "Vocals"),
        ("overline", ".overline", "Full render"),
    ]),
    ("Text", [
        ("body", "body", "Tip: vocals on Wide with everything else on Center."),
        ("hero-sub", ".hero .sub", "Split a track into stems, then place each one in space"),
        ("chat-msg", ".chat-msg", "Describe what you want to hear."),
        ("p-label", ".p-label", "Width delay"),
        ("p-cap", ".p-cap", "beats per orbit"),
        ("footnote", ".footnote", "Everything runs locally"),
    ]),
    ("Controls", [
        ("btn", ".btn", "Render full song"),
        ("btn-small", ".btn.small", "WAV"),
        ("seg-button", ".seg button", "Auto-pan"),
        ("badge", ".badge", "Apple GPU"),
        ("chip", ".chip", "Slow it down and make it dreamy"),
    ]),
]


def rule(css, selector):
    body = re.search(r"(?:^|\n)" + re.escape(selector) + r" \{(.*?)\}", css, re.S).group(1)
    return dict(re.findall(r"([\w-]+):\s*([^;]+);", body))


def variables(block):
    return dict(re.findall(r"--([\w-]+):\s*([^;]+);", block))


def generate():
    css = (WEB / "styles.css").read_text()
    root = re.search(r":root \{(.*?)\n\}", css, re.S)
    dark = re.search(r"@media \(prefers-color-scheme: dark\) \{\n  :root \{(.*?)\n  \}\n\}\n", css, re.S)
    light_values = variables(root.group(1))
    dark_values = variables(dark.group(1))
    assert set(light_values) == set(USAGE), set(light_values) ^ set(USAGE)

    colors, shadows = [], []
    for name, value in light_values.items():
        by_theme = {"light": value, "dark": dark_values.get(name, value)}
        family = shadows if name.endswith("shadow") else colors
        family.append({"name": name, "value": by_theme, "usage": USAGE[name]})

    base = rule(css, "body")
    groups = []
    for group, styles in TYPE:
        entries = []
        for name, selector, sample in styles:
            # ".btn.small": the second one builds on the first
            r = rule(css, ".btn") | rule(css, ".btn.small") if name == "btn-small" else rule(css, selector)
            size = r["font-size"]
            entry = {"name": name, "fontSize": re.findall(r"[\d.]+px", size)[-1],
                     "lineHeight": float(r.get("line-height", base["line-height"])),
                     "fontWeight": int(r.get("font-weight", 400)), "sample": sample,
                     "usage": f"`{selector}` in styles.css." + (f" In the page: {size}." if "clamp" in size else "")}
            if "letter-spacing" in r:
                entry["letterSpacing"] = r["letter-spacing"]
            entries.append(entry)
        groups.append({"name": group, "family": "sans", "styles": entries})

    tokens = {
        "name": "Stereo Splitter",
        "version": 1,
        "meta": {"source": "shells/web/styles.css", "made-with": "tools/design_system.py"},
        "color": {"themes": [{"id": "light", "name": "Light"}, {"id": "dark", "name": "Dark"}], "tokens": colors},
        "type": {
            "fonts": [{"family": "Space Grotesk", "file": "fonts/SpaceGrotesk.woff2", "weight": "300 700"}],
            "families": {"sans": base["font-family"]},
            "groups": groups,
        },
        "shadow": {"tokens": shadows},
    }

    bundle = css.replace(root.group(0), "").replace(dark.group(0), "")
    bundle = re.sub(r"/\* Space Grotesk.*?\*/\n@font-face \{.*?\n\}\n", "", bundle, flags=re.S)
    bundle = re.sub(r"/\* -+ tokens -+ \*/\n", "", bundle)
    bundle = "/* The page's own rules, from shells/web/styles.css. Values live in tokens.json. */\n" + bundle.strip() + "\n"

    files = {
        "tokens.json": (json.dumps(tokens, indent=2, ensure_ascii=False) + "\n").encode(),
        "components/bundle.css": bundle.encode(),
        "fonts/SpaceGrotesk.woff2": (WEB / "fonts/SpaceGrotesk.woff2").read_bytes(),
        "assets/Logos/stereo-splitter.svg": (WEB / "icon.svg").read_bytes(),
    }
    constants = (WEB / "js/constants.js").read_text()
    line = re.search(r"const LINE = '(.*?)';", constants).group(1)
    for name, svg in re.findall(r"  (vocals|drums|bass|other): [`'](.*?)[`'],?\n", constants):
        svg = svg.replace("${LINE}", line).replace("currentColor", "#0a84ff").replace(' aria-hidden="true"', "")
        files[f"assets/Icons/{name}.svg"] = svg.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ').encode() + b"\n"
    return files


if __name__ == "__main__":
    stale = []
    for name, data in generate().items():
        path = OUT / name
        if path.exists() and path.read_bytes() == data:
            continue
        stale.append(name)
        if "--check" not in sys.argv:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    if "--check" in sys.argv and stale:
        sys.exit("Out of date, run python tools/design_system.py: " + ", ".join(stale))
    print("up to date" if not stale else "wrote " + ", ".join(stale))
