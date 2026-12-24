"""Generate the light and dark profile banners: python3 build.py"""
import math
import random
from pathlib import Path

W, H = 1000, 720
CX, CY = 500, 720
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
TAGLINE = ("I conceptualize and implement solutions", "and explore new ways to achieve results.")
# Outer radii, from the surface to the core.
LAYERS = [520, 380, 225]
THEMES = {
    "dark": dict(sky="#0d1117", ink="#f6ead2", muted="#c9b896", star="#f6ead2",
                 fills=["#241c18", "#4a2a1b", "#f5b14c"],
                 line="#f5b14c", glow="#f5912c"),
    "light": dict(sky="#fbf8f1", ink="#16140f", muted="#4d4232", star="#b8842f",
                  fills=["#eadfc8", "#e6c48a", "#f5a93a"],
                  line="#8a4b12", glow="#f5b14c"),
}


def contour(radius, phase):
    """A closed, gently uneven ring, so the strata do not look machine-drawn."""
    points = []
    k = radius / 520
    for i in range(181):
        a = math.tau * i / 180
        r = radius + k * (5 * math.sin(5 * a + phase) + 2.5 * math.sin(11 * a - phase))
        points.append(f"{CX + r * math.cos(a):.1f},{CY + r * math.sin(a):.1f}")
    return "M" + "L".join(points) + "Z"


def banner(t):
    rng = random.Random(7)
    out = [f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">
<title id="t">Atlas: {" ".join(TAGLINE)}</title>
<desc id="d">A cross-section of a planet with a glowing core, under a starry sky.</desc>
<defs><radialGradient id="g"><stop offset="0" stop-color="{t['glow']}" stop-opacity=".65"/><stop offset="1" stop-color="{t['glow']}" stop-opacity="0"/></radialGradient></defs>
<style>
text{{font-family:{FONT};text-anchor:middle}}
.c{{fill:none;stroke:{t['line']};stroke-width:1.3;stroke-dasharray:150 22 50 28;animation:drift 24s linear infinite}}
.r{{animation-direction:reverse;animation-duration:36s}}
.s{{fill:{t['star']};animation:twinkle 5s ease-in-out infinite}}
.g{{transform-origin:{CX}px {CY}px;animation:pulse 6s ease-in-out infinite}}
@keyframes drift{{to{{stroke-dashoffset:-500}}}}
@keyframes twinkle{{50%{{opacity:.15}}}}
@keyframes pulse{{50%{{transform:scale(1.12);opacity:.7}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<rect width="{W}" height="{H}" rx="18" fill="{t['sky']}"/>''']
    for _ in range(70):
        x, y = rng.uniform(20, W - 20), rng.uniform(16, 420)
        in_planet = math.hypot(x - CX, y - CY) < LAYERS[0] + 14
        in_title = 180 < x < 820 and 25 < y < 180
        if not in_planet and not in_title:
            out.append(f'<circle class="s" cx="{x:.0f}" cy="{y:.0f}" r="{rng.uniform(.7, 1.9):.1f}" style="animation-delay:-{rng.uniform(0, 5):.1f}s"/>')
    # One x per letter: browsers disagree on trailing letter-spacing when centring.
    xs = " ".join(str(CX + 82 * n) for n in range(-2, 3))
    out.append(f'<text x="{xs}" y="100" font-size="92" font-weight="800" fill="{t["ink"]}">ATLAS</text>')
    for n, line in enumerate(TAGLINE):
        out.append(f'<text x="{CX}" y="{143 + 29 * n}" font-size="21" fill="{t["muted"]}">{line}</text>')
    for i, r in enumerate(LAYERS):
        core = i == len(LAYERS) - 1
        if core:
            out.append(f'<circle class="g" cx="{CX}" cy="{CY}" r="320" fill="url(#g)"/>')
        out.append(f'<path d="{contour(r, i)}" fill="{t["fills"][i]}" stroke="{t["line"]}" stroke-width="2"/>')
        # Keep contour lines near the layer edges.
        for k, inset in enumerate((8, 15) if not core else (8,)):
            direction = " r" if (i + k) % 2 else ""
            out.append(f'<path class="c{direction}" d="{contour(r - inset, i + .5 * k)}" opacity="{.6 - .2 * k:.1f}"/>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    assets = Path(__file__).parent / "assets"
    for name, theme in THEMES.items():
        (assets / f"under-earth-{name}.svg").write_text(banner(theme), encoding="utf-8")
