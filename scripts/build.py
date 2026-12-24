"""Rebuild the README and its images from profile.json (macOS: text is outlined with CoreText)."""
import json, math, random, subprocess
from html import escape
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
P = json.loads((ROOT / "profile.json").read_text())
BG, LINE, ORG, VIO, AQUA, TXT, SOFT = "#0a1224", "#2a3b66", "#ffa24a", "#a78bff", "#5be3e6", "#eef3ff", "#93a3c7"
cache, wanted = {}, []

def glyphs(s, size, weight):
    k = (f"AvenirNext-{weight}", size, s)
    if k not in cache:
        wanted.append(k); return "", len(s) * size * .55
    return cache[k]
def width(s, size, weight="Medium"): return glyphs(s, size, weight)[1]
def T(x, y, s, size, fill, weight="Medium", anchor="start"):
    d, w = glyphs(s, size, weight)
    x -= dict(start=0, middle=w/2, end=w)[anchor]
    return f'<path transform="translate({x:.1f} {y})" fill="{fill}" d="{d}"/>'
def R(x, y, w, h, fill, extra=""): return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{fill}" {extra}/>'
def svg(w, h, label, body, css=""):
    if css: css = f"<style>{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>"
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(label)}">{css}{"".join(body)}</svg>'

def banner():
    rnd = random.Random(8); b = []; W = 1200; cx, cy, re, ro = 830, 700, 430, 545
    css = (f"@keyframes orb{{from{{transform:rotate(-50deg)}}to{{transform:rotate(50deg)}}}}.orb{{transform-origin:{cx}px {cy}px;transform:rotate(14deg);animation:orb 24s linear -7s infinite}}"
           "@keyframes tw{50%{opacity:.2}}.tw{animation:tw 4s infinite}@keyframes ping{from{transform:scale(.2);opacity:1}to{transform:scale(1);opacity:0}}.ping{animation:ping 3s ease-out infinite}")
    b.append(f'<defs><clipPath id="c"><rect width="{W}" height="420" rx="10"/></clipPath><clipPath id="e"><circle cx="{cx}" cy="{cy}" r="{re}"/></clipPath>'
             f'<radialGradient id="g" gradientUnits="userSpaceOnUse" cx="{cx}" cy="{cy}" r="{re+70}"><stop offset=".85" stop-color="{AQUA}" stop-opacity=".55"/><stop offset="1" stop-color="{AQUA}" stop-opacity="0"/></radialGradient></defs><g clip-path="url(#c)">' + R(0, 0, W, 420, BG))
    stars = [(rnd.randint(0, W), rnd.randint(6, 410)) for _ in range(110)]
    for i, (x, y) in enumerate(q for q in stars if not (40 < q[0] < 680 and 50 < q[1] < 245)):
        b.append(f'<circle cx="{x}" cy="{y}" r="{rnd.choice([.9,1.3,1.9])}" fill="{TXT}" opacity=".7"' + (f' class="tw" style="animation-delay:-{i%7}s"' if i % 3 == 0 else "") + "/>")
    b.append(f'<circle cx="{cx}" cy="{cy}" r="{re+70}" fill="url(#g)"/><circle cx="{cx}" cy="{cy}" r="{re}" fill="#0b1c38" stroke="{AQUA}" stroke-width="3"/><g clip-path="url(#e)" fill="none" stroke="{LINE}" stroke-width="1.5">')
    for k in (.25, .5, .75): b.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{re*k}" ry="{re}"/>')
    for a in (20, 38, 56): b.append(f'<ellipse cx="{cx}" cy="{cy-re*math.sin(math.radians(a))+60:.0f}" rx="{re*math.cos(math.radians(a))+30:.0f}" ry="70"/>')
    b.append(f'<g fill="{ORG}" stroke="none">')
    for _ in range(22): b.append(f'<circle cx="{rnd.gauss(rnd.choice([700,850,990]),32):.0f}" cy="{rnd.gauss(360,24):.0f}" r="{rnd.choice([2,3,4])}"/>')
    b.append(f'</g></g><g transform="translate(850 345)"><circle class="ping" r="60" fill="none" stroke="{ORG}" stroke-width="2.5"/><circle r="6" fill="{ORG}"/></g>'
             f'<circle cx="{cx}" cy="{cy}" r="{ro}" fill="none" stroke="{VIO}" stroke-width="2" stroke-dasharray="3 11" stroke-linecap="round"/>')
    panel = lambda x: R(x, -15, 54, 30, "#1b2a5c", f'stroke="{VIO}" stroke-width="2.5"') + f'<path d="M{x+18} -15V15M{x+36} -15V15" stroke="{VIO}" stroke-width="1.5"/>'
    b.append(f'<g class="orb"><g transform="translate({cx} {cy-ro})"><path d="M-30 0H30" stroke="{TXT}" stroke-width="4"/>{panel(-80)}{panel(26)}'
             + R(-17, -21, 34, 42, "#16213f", f'rx="4" stroke="{TXT}" stroke-width="3"') + f'<path d="M-13 30A13 13 0 0 1 13 30Z" fill="{ORG}"/><path d="M0 21V36" stroke="{ORG}" stroke-width="3"/></g></g>')
    size = min(88, int(88 * 600 / max(width(P["name"], 88, "Heavy"), 1)))
    b.append(T(60, 128, P["name"], size, TXT, "Heavy") + T(63, 188, P["role"], 32, ORG, "DemiBold") + T(63, 229, P["field"], 26, AQUA) + "</g>")
    return svg(W, 420, f'{P["name"]}, {P["role"]}, {P["field"]}', b, css)

def frame(h, title, col): return [R(1.5, 1.5, 587, h-3, BG, f'rx="10" stroke="{col}" stroke-width="3"'), T(30, 52, title, 30, col, "Bold")]
def skills(h):
    """Telemetry panel: a signal reaches the skills one by one, a trace runs along the bottom."""
    b, y, n = [], 108, 0
    total = sum(len(v) for _, v in P["skills"])
    loop = max(5, total * .45 + 1.5)
    for k, vals in P["skills"]:
        lab, top = n, y
        b.append(T(30, y, k, 20, SOFT)); x = 150
        for s in vals:
            w = width(s, 20) + 28
            if x + w > 565 and x > 150: x = 150; y += 46
            at = f'style="animation-delay:{n*.45:.2f}s"'
            b.append(R(x, y-26, w, 38, "#14213f", f'rx="19" stroke="{LINE}" stroke-width="1.5"')
                     + R(x, y-26, w, 38, "#1c5566", f'rx="19" stroke="{AQUA}" stroke-width="2.5" class="hit" {at}')
                     + T(x+w/2, y, s, 20, TXT, "Medium", "middle")); x += w + 9; n += 1
        b.append(R(14, top-22, 4, 30, AQUA, f'rx="2" class="bar" style="animation-delay:{lab*.45:.2f}s"'))
        y += 62
    h = max(h, y + 40); wy = h - 42; per = 180
    pts = []
    for i in range(0, 541 + per, 2):
        t = (i % per) / per
        v = 20*math.sin(t*22*math.pi)*math.exp(-((t-.5)/.2)**2)
        pts.append(f"{i} {-v:.1f}")
    css = (f"@keyframes hit{{0%{{opacity:0}}3%{{opacity:1}}22%,100%{{opacity:0}}}}.hit{{opacity:0;animation:hit {loop:.2f}s linear infinite}}"
           f"@keyframes bar{{0%,40%,100%{{opacity:.3}}4%{{opacity:1}}}}.bar{{opacity:.3;animation:bar {loop:.2f}s linear infinite}}"
           f"@keyframes run{{to{{transform:translateX(-{per}px)}}}}.run{{animation:run 3s linear infinite}}"
           "@keyframes wave{0%{opacity:0}25%{opacity:1}80%,100%{opacity:0}}.wave{opacity:.6;animation:wave 2.1s linear infinite}"
           "@keyframes aim{0%,100%{transform:rotate(-9deg)}50%{transform:rotate(9deg)}}.aim{animation:aim 8s ease-in-out infinite}")
    trace = (f'<defs><linearGradient id="t"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".15" stop-color="#fff"/><stop offset=".85" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
             f'<mask id="k" maskUnits="userSpaceOnUse" x="25" y="{wy-34}" width="540" height="64"><rect x="25" y="{wy-34}" width="540" height="64" fill="url(#t)"/></mask></defs>'
             f'<g mask="url(#k)"><path d="M25 {wy}H565" stroke="{LINE}" stroke-width="1.5"/><g transform="translate(25 {wy})"><path class="run" d="M{"L".join(pts)}" fill="none" stroke="{AQUA}" stroke-width="2.5" stroke-linejoin="round"/></g></g>')
    dish = (f'<g transform="translate(505 58)"><path d="M-12 18L0 2 12 18Z" fill="#14213f" stroke="{TXT}" stroke-width="2.5" stroke-linejoin="round"/><g class="aim"><g transform="rotate(40)">'
            f'<path d="M-22 -8A22 22 0 0 0 22 -8Z" fill="#14213f" stroke="{TXT}" stroke-width="2.5" stroke-linejoin="round"/><path d="M0 -8V-20" stroke="{TXT}" stroke-width="2.5"/><circle cy="-21" r="3.5" fill="{ORG}"/>'
            + "".join(f'<path class="wave" style="animation-delay:{i*.3:.1f}s" d="M{-r*.6:.1f} {-21-r*.8:.1f}A{r} {r} 0 0 1 {r*.6:.1f} {-21-r*.8:.1f}" fill="none" stroke="{ORG}" stroke-width="2.5" stroke-linecap="round"/>' for i, r in enumerate((11, 19, 27))) + "</g></g></g>")
    return h, svg(590, h, "Skills. " + ". ".join(f'{k}: {", ".join(v)}' for k, v in P["skills"]), frame(h, "Skills", AQUA) + b + [trace, dish], css)

def path(h):
    """Launch panel: a rocket climbs from the first step to today, each stage lights up as it passes."""
    n = len(P["path"]); h = max(h, 160 + (n-1)*80); gap = max(n-1, 1); step = min(130, (h-168)/gap); y0 = 108; X = 44
    loop, climb = 9, .62
    far = step*(n-1)
    css = (f"@keyframes fly{{0%{{transform:translateY({far+4:.0f}px);opacity:0}}5%{{transform:translateY({far:.0f}px);opacity:1}}{5+climb*100:.0f}%{{transform:translateY(0);opacity:1}}{12+climb*100:.0f}%,100%{{transform:translateY(-26px);opacity:0}}}}.fly{{opacity:0;animation:fly {loop}s linear infinite}}"
           "@keyframes fl{50%{transform:scaleY(.55)}}.fl{animation:fl .22s linear infinite}"
           f"@keyframes tr{{0%,5%{{stroke-dashoffset:{far:.0f}}}{5+climb*100:.0f}%,88%{{stroke-dashoffset:0;opacity:1}}98%,100%{{stroke-dashoffset:0;opacity:0}}}}.tr{{stroke-dasharray:{far:.0f};animation:tr {loop}s linear infinite}}"
           f"@keyframes pg{{0%{{transform:scale(.4);opacity:1}}16%,100%{{transform:scale(1);opacity:0}}}}.pg{{opacity:0;animation:pg {loop}s ease-out infinite backwards}}"
           f"@keyframes on{{0%{{opacity:1}}30%,100%{{opacity:0}}}}.on{{opacity:0;animation:on {loop}s linear infinite}}"
           "@keyframes or{to{transform:rotate(360deg)}}.or{animation:or 4s linear infinite}")
    b = frame(h, "Path", VIO)
    b.append(f'<path d="M{X} {y0+far:.1f}V{y0}" stroke="{LINE}" stroke-width="4" stroke-dasharray="2 9" stroke-linecap="round"/><path class="tr" d="M{X} {y0+far:.1f}V{y0}" stroke="{VIO}" stroke-width="4"/>')
    for i, (a, t, d) in enumerate(P["path"]):
        y = y0 + i*step; when = loop*(.05 + climb*(1 - i/gap)); at = f'style="animation-delay:{when-loop:.2f}s"'
        b.append(f'<g transform="translate({X} {y:.1f})"><circle class="pg" {at} r="30" fill="none" stroke="{ORG}" stroke-width="3"/><circle r="10" fill="{BG}" stroke="{VIO}" stroke-width="4"/>'
                 + (f'<circle r="5" fill="{ORG}"/><circle r="21" fill="none" stroke="{ORG}" stroke-width="1.5" opacity=".45"/><g class="or"><circle cx="21" r="4" fill="{ORG}"/></g>' if i == 0 else f'<circle class="on" {at} r="8" fill="{ORG}"/>') + "</g>"
                 + T(84, y+2, t, 23, TXT, "DemiBold") + T(84, y+30, d, 19, SOFT) + T(560, y+2, a, 19, ORG, "Medium", "end"))
    b.append(f'<g class="fly"><g transform="translate({X} {y0})"><g transform="translate(0 15)"><path class="fl" d="M-5 0Q-5 10 0 20Q5 10 5 0Z" fill="{ORG}"/></g><path d="M-7 4L-14 17V9L-7 -5ZM7 4L14 17V9L7 -5Z" fill="{VIO}"/><path d="M0 -24C9 -14 9 2 7 15H-7C-9 2 -9 -14 0 -24Z" fill="{TXT}"/><circle cy="-6" r="3.6" fill="#1f6f86"/></g></g>')
    return h, svg(590, h, "Path. " + ". ".join(f"{a}: {t}, {d}" for a, t, d in P["path"]), b, css)
def button(t): return svg(390, 64, t, [R(1.5, 1.5, 387, 61, BG, f'rx="10" stroke="{ORG}" stroke-width="3"'), T(195, 41, t, 25, TXT, "DemiBold", "middle")])

def render():
    h = max(skills(300)[0], path(300)[0])
    return {"banner": banner(), "skills": skills(h)[1], "path": path(h)[1], **{f"contact-{t.lower()}": button(t) for t, _ in P["contacts"]}}
while True:
    wanted.clear(); files = render()
    if not wanted: break
    keys = list(dict.fromkeys(wanted))
    res = subprocess.run(["swift", str(ROOT/"scripts/outline.swift")], input=json.dumps(keys), capture_output=True, text=True)
    if res.returncode: raise SystemExit(res.stderr)
    cache.update(zip(keys, map(tuple, json.loads(res.stdout))))
for old in (ROOT/"assets").glob("contact-*.svg"): old.unlink()
for n, s in files.items(): (ROOT/"assets"/f"{n}.svg").write_text(s)

E = lambda s: escape(s, quote=True)
alt_s = "Skills. " + ". ".join(f'{k}: {", ".join(v)}' for k, v in P["skills"])
alt_p = "Path. " + ". ".join(f"{a}: {t}, {d}" for a, t, d in P["path"])
links = "\n".join(f'  <a href="{E(u)}"><img src="assets/contact-{t.lower()}.svg" alt="{E(t)}" width="270"></a>' for t, u in P["contacts"])
projects = "\n".join((f"- **[{t}]({u})**: {d}" if u else f"- **{t}**: {d}") for t, u, d in P.get("projects", []))
if projects: projects = f"### Projects\n\n{projects}\n\n"
(ROOT/"README.md").write_text(f'''<img src="assets/banner.svg" alt="{E(P["name"])}, {E(P["role"])}, {E(P["field"])}. A satellite orbits the Earth at night." width="100%">

{P["about"]}

<p>
  <img src="assets/skills.svg" alt="{E(alt_s)}" width="410">
  <img src="assets/path.svg" alt="{E(alt_p)}" width="410">
</p>

{projects}<p>
{links}
</p>
''')
todo = json.dumps(P).count("TODO")
print(f"Built {len(files)} images." + (f" {todo} TODO values left in profile.json: do not publish yet." if todo else " Ready to publish."))
