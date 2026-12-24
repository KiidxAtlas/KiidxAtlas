"""Generate the images below the banner: python3 widgets.py (needs an authenticated `gh`)."""
import collections
import json
import math
import subprocess
from html import escape
from pathlib import Path

USER = "KiidxAtlas"
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
THEMES = {
    "dark": dict(ink="#f6ead2", muted="#c9b896", accent="#f5b14c", line="#f5b14c", panel="#241c18",
                 edge="#4a2a1b", far=(36, 28, 24), near=(122, 66, 28),
                 bands=["#f5b14c", "#c8752d", "#8d4a22", "#5e341f", "#3a2a22"]),
    "light": dict(ink="#16140f", muted="#4d4232", accent="#8a4b12", line="#8a4b12", panel="#fbf8f1",
                  edge="#e2c99c", far=(240, 231, 212), near=(245, 169, 58),
                  bands=["#f5a93a", "#c8752d", "#8d4a22", "#d9b98a", "#eadfc8"]),
}
DOTS = "".join(f'<circle cx="{8 * a}" cy="{8 * b}" r="{3.4 - .4 * (abs(a) + abs(b)):.1f}" fill="currentColor" stroke="none"/>'
               for a in range(-2, 3) for b in range(-2, 3) if a * a + b * b < 6)
CARDS = {
    "dial": ("Dial", "Terminal coding agent in Rust", '<path d="M-13,-9L-3,0L-13,9M2,10H14"/>'),
    "simple-stipple": ("Simple Stipple", "Patterns for laser engraving", DOTS),
    "python-hover": ("Python Hover", "Python docs on hover in VS Code", '<path d="M-14,-13H14V6H0L-7,13V6H-14ZM-7,-4H7"/>'),
    "gg-runner": ("GG Runner", "Desktop controller for a CNC mill", '<path d="M-7,-16H7V-4L0,5L-7,-4ZM-15,14H15"/>'),
}
BUTTONS = {"website": ("rootatlas.dev", False), "dial": ("Dial", False), "coffee": ("Buy me a coffee", True)}
QUERY = """query($user:String!){user(login:$user){
contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}
repositories(first:100,privacy:PUBLIC,isFork:false,ownerAffiliations:OWNER){nodes{languages(first:20){edges{size node{name}}}}}}}"""


def fetch():
    run = subprocess.run(["gh", "api", "graphql", "-f", f"query={QUERY}", "-f", f"user={USER}"],
                         check=True, stdout=subprocess.PIPE)
    return json.loads(run.stdout)["data"]["user"]


def svg(w, h, title, body, css=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">'
            f'<style>text{{font-family:{FONT}}}{css}</style>\n{body}\n</svg>\n')


def text(x, y, value, size, fill, weight=400, anchor="start"):
    return (f'<text x="{x:g}" y="{y:g}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
            f'text-anchor="{anchor}">{escape(value)}</text>')


def terrain(t, calendar):
    # 364 days ending today: every ridge is one weekday, with no blank future days.
    days = [d for w in calendar["weeks"] for d in w["contributionDays"]][-364:]
    peak = max(d["contributionCount"] for d in days) or 1
    columns = len(days) // 7
    xs = [10 + 980 * i / (columns - 1) for i in range(columns)]
    total = f'{calendar["totalContributions"]:,} contributions in the past year'
    out = [text(10, 30, "Contribution terrain", 22, t["accent"], 700), text(990, 30, total, 20, t["muted"], anchor="end")]
    for row in range(7):
        base = 178 + 28 * row
        # Square-root heights keep quiet days visible beside very busy ones.
        ys = [base - 118 * math.sqrt(d["contributionCount"] / peak) for d in days[row::7]]
        ridge = f"M{xs[0]:.1f},{ys[0]:.1f}"
        for x0, y0, x1, y1 in zip(xs, ys, xs[1:], ys[1:]):
            mid = (x0 + x1) / 2
            ridge += f"C{mid:.1f},{y0:.1f} {mid:.1f},{y1:.1f} {x1:.1f},{y1:.1f}"
        depth = row / 6
        fill = ",".join(str(round(a + (b - a) * depth)) for a, b in zip(t["far"], t["near"]))
        out.append(f'<g class="ridge" style="transform-origin:0 {base + 28}px;animation-delay:{.12 * row:.2f}s">'
                   f'<path d="{ridge}V{base + 28}H10Z" fill="rgb({fill})"/>'
                   f'<path d="{ridge}" fill="none" stroke="{t["line"]}" stroke-width="1.8" opacity="{.45 + .55 * depth:.2f}"/></g>')
    for i in range(1, columns - 1):
        month = days[7 * i]["date"][5:7]
        if month != days[7 * (i - 1)]["date"][5:7]:
            out.append(text(round(xs[i]), 402, MONTHS[int(month) - 1], 18, t["muted"], anchor="middle"))
    css = ("@media (prefers-reduced-motion:no-preference){.ridge{animation:rise 1.4s cubic-bezier(.2,.8,.2,1) backwards}}"
           "@keyframes rise{from{transform:scaleY(0)}}")
    return svg(1000, 415, f"Contribution terrain: {total}", "\n".join(out), css)


def core(t, repos):
    sizes = collections.Counter()
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            sizes[edge["node"]["name"]] += edge["size"]
    total = sum(sizes.values())
    bands = sizes.most_common(4)
    bands.append(("Other", total - sum(size for _, size in bands)))
    labels = [f"{name} {100 * size / total:.1f}%" for name, size in bands]
    out = [text(10, 30, "Core sample", 22, t["accent"], 700),
           text(990, 30, "languages in my public repos", 20, t["muted"], anchor="end"),
           '<clipPath id="core"><rect x="10" y="50" width="980" height="56" rx="28"/></clipPath><g clip-path="url(#core)">']
    # Paint right to left; each band covers the start of the next with a wavy edge.
    end = 990.0
    for i in range(len(bands) - 1, -1, -1):
        edge = f"H{end:.1f}q9,14 0,28t0,28" if i < len(bands) - 1 else "H990V106"
        out.append(f'<path d="M10,50{edge}H10Z" fill="{t["bands"][i]}"/>')
        end -= 980 * bands[i][1] / total
    out.append("</g>")
    x = 10
    for label, color in zip(labels, t["bands"]):
        out += [f'<circle cx="{x + 8}" cy="134" r="7" fill="{color}" stroke="{t["muted"]}"/>', text(x + 24, 140, label, 18, t["muted"])]
        x += 24 + 11 * len(label) + 24
    return svg(1000, 155, "Languages in my public repos: " + ", ".join(labels), "\n".join(out))


def card(t, name, blurb, icon):
    body = (f'<rect x="1" y="1" width="448" height="104" rx="14" fill="{t["panel"]}" stroke="{t["edge"]}" stroke-width="2"/>'
            f'<circle cx="54" cy="53" r="32" fill="{t["edge"]}"/><g transform="translate(54 53)" color="{t["accent"]}" fill="none" '
            f'stroke="currentColor" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round">{icon}</g>')
    return svg(450, 106, f"{name}: {blurb}", body + text(102, 48, name, 22, t["ink"], 700) + text(102, 75, blurb, 16, t["muted"]))


def button(t, label, primary):
    fill, ink = ("#f5b14c", "#16140f") if primary else (t["panel"], t["ink"])
    body = f'<rect x="1" y="1" width="288" height="48" rx="24" fill="{fill}" stroke="{t["line"]}" stroke-width="1.5"/>'
    return svg(290, 50, label, body + text(145, 31, label, 18, ink, 700, "middle"))


if __name__ == "__main__":
    data = fetch()
    assets = Path(__file__).parent / "assets"
    for theme, t in THEMES.items():
        images = {"terrain": terrain(t, data["contributionsCollection"]["contributionCalendar"]),
                  "core": core(t, data["repositories"]["nodes"])}
        images.update({f"card-{key}": card(t, *value) for key, value in CARDS.items()})
        images.update({f"button-{key}": button(t, *value) for key, value in BUTTONS.items()})
        for name, image in images.items():
            (assets / f"{name}-{theme}.svg").write_text(image, encoding="utf-8")
