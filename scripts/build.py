"""Rebuild the README and its images from profile.json (macOS: text is outlined with CoreText)."""
import hashlib, json, math, random, subprocess
from html import escape
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
P = json.loads((ROOT / "profile.json").read_text())
BG, LINE, ORG, VIO, AQUA, TXT, SOFT = "#0a1224", "#2a3b66", "#ffa24a", "#a78bff", "#5be3e6", "#eef3ff", "#93a3c7"
cache, wanted = {}, []
alt_w = f'{P["work"][0]}. {P["work"][1]} ' + " ".join(f"{t}: {d}" for t, _, d in P["work"][2])
alt_study = lambda i: f"{i[0]}: {', '.join(i[2])}. From: {i[3]}"
slug = lambda i: "study-" + "".join(c if c.isalnum() else "-" for c in i[0].lower()).replace("---", "-")
alt_a = f'{P["name"]}, {P["role"]}, {P["field"]}. ' + " ".join(f"{t.capitalize()}: {h}. " + (d if isinstance(d, str) else " ".join(f"{k}: {v}" for k, v in d)) for t, h, d in P["journey"])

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

def wrap(s, size, weight, room):
    space, lines, used = width("n n", size, weight) - width("nn", size, weight), [[]], 0
    for word in s.split(" "):  # a non-breaking space keeps two words together
        w = width(word, size, weight)
        if lines[-1] and used + space + w > room: lines.append([]); used = 0
        used += w + (space if lines[-1] else 0); lines[-1].append(word)
    return [" ".join(l) for l in lines]

def voronoi(sites, box):
    """Cells of the plane closest to each site, clipped to a square: one polygon per site."""
    cells = []
    for i, (ax, ay) in enumerate(sites):
        poly = [(-box, -box), (box, -box), (box, box), (-box, box)]
        for j, (cx, cy) in enumerate(sites):
            if i == j: continue
            side = lambda p: (p[0]-(ax+cx)/2)*(cx-ax) + (p[1]-(ay+cy)/2)*(cy-ay); out = []
            for p, q in zip(poly, poly[1:] + poly[:1]):
                sp, sq = side(p), side(q)
                if sp <= 0: out.append(p)
                if sp*sq < 0: t = sp/(sp-sq); out.append((p[0]+t*(q[0]-p[0]), p[1]+t*(q[1]-p[1])))
            poly = out
        cells.append(poly)
    return cells

KINDS = {"EDUCATION": 1, "THESIS": 0, "PERSONAL": 2, "UNIVERSITY": 3}  # any other stop gets the planet with the beacon
def planet(tag, r):
    """One planet per stop, drawn around 0,0: Voronoi cells, rings, storm, moons, beacon."""
    i = KINDS.get(tag, 4)
    col = [AQUA, VIO, ORG, VIO, AQUA][i % 5]; dark = ["#0b1c38", "#1b1a45", "#3a2233", "#16213f", "#0b2a3a"][i % 5]
    ball = lambda inner: (f'<circle r="{r+26}" fill="{col}" opacity=".07"/><circle r="{r+12}" fill="{col}" opacity=".1"/><circle r="{r}" fill="{dark}"/><g clip-path="url(#ball)">{inner}'
                          f'<path d="M0 {-r-4}A{r+4} {r+4} 0 0 1 0 {r+4}A{r*1.35:.0f} {r*1.35:.0f} 0 0 0 0 {-r-4}Z" fill="{BG}" opacity=".45"/></g><circle r="{r}" fill="none" stroke="{col}" stroke-width="3.5"/>')
    moon = lambda rad, size, fill, sec, off: f'<g class="spin" style="animation-duration:{sec}s;animation-delay:-{off}s"><circle cx="{rad}" r="{size}" fill="{fill}"/></g>'
    if i == 0:
        rnd = random.Random(5); sites = []
        while len(sites) < 17:
            q = (rnd.randint(-100, 100), rnd.randint(-100, 100))
            if all(math.dist(q, o) > 40 for o in sites): sites.append(q)
        cells = "".join(f'<path d="M{"L".join(f"{x:.0f} {y:.0f}" for x, y in c)}Z" fill="{["#12325a", "#17406a", "#1c5566", "#0f2747"][k % 4]}" stroke="{AQUA}" stroke-width="1.8" stroke-opacity=".7"/>' for k, c in enumerate(voronoi(sites, 125)))
        inside = sorted(q for q in sites if math.hypot(*q) < 88); route = [inside.pop(0)]
        while inside and len(route) < 7: route.append(inside.pop(min(range(len(inside)), key=lambda j: math.dist(inside[j], route[-1]))))
        graph = f'<path d="M{"L".join(f"{x} {y}" for x, y in route)}" fill="none" stroke="{ORG}" stroke-width="3" stroke-dasharray="2 7" stroke-linecap="round"/>' + "".join(f'<circle cx="{x}" cy="{y}" r="7" fill="{BG}" stroke="{ORG}" stroke-width="3"/><circle class="node" style="animation-delay:{k*.5-3:g}s" cx="{x}" cy="{y}" r="5" fill="{ORG}"/>' for k, (x, y) in enumerate(route))
        return ball(cells) + graph
    if i % 5 == 1:
        ring = lambda half: "".join(f'<path d="M{-a} 0A{a} {c} 0 0 {half} {a} 0" fill="none" stroke="{k}" stroke-width="{w}"/>' for a, c, k, w in ((r*1.55, r*.36, AQUA, 5), (r*1.36, r*.29, TXT, 2)))
        bands = "".join(f'<path d="M{-r} {y}Q0 {y+22} {r} {y}" fill="none" stroke="{VIO}" stroke-width="{w}" opacity=".45"/>' for y, w in ((-58,8),(-22,4),(28,10),(62,5)))
        return f'<g transform="rotate(-16)">{ring(1)}{ball(bands)}{ring(0)}</g>'
    if i % 5 == 2:
        bands = "".join(f'<path d="M{-r} {y}C{-r/2:.0f} {y-14} {r/2:.0f} {y+14} {r} {y}V{y+h}C{r/2:.0f} {y+h+14} {-r/2:.0f} {y+h-14} {-r} {y+h}Z" fill="{ORG}" opacity="{o}"/>' for y, h, o in ((-82,18,.35),(-42,28,.6),(12,14,.3),(50,24,.5)))
        storm = f'<g transform="translate(-34 38)"><ellipse rx="27" ry="17" fill="{dark}" stroke="{TXT}" stroke-width="2.5"/><path d="M-15 2Q-6 -10 6 -5T13 5" fill="none" stroke="{TXT}" stroke-width="2.5" stroke-linecap="round"/></g>'
        return ball(bands + storm)
    if i % 5 == 3:
        craters = "".join(f'<circle cx="{x}" cy="{y}" r="{q}" fill="#22305c" stroke="{LINE}" stroke-width="2"/>' for x, y, q in ((-46,-38,20),(-20,34,26),(26,-14,13),(-74,20,11),(14,-70,12)))
        orbits = "".join(f'<circle r="{q}" fill="none" stroke="{LINE}" stroke-width="1.5" stroke-dasharray="3 9" stroke-linecap="round"/>' for q in (r+26, r+48))
        return ball(craters) + orbits + moon(r+26, 8, ORG, 7, 1) + moon(r+26, 6, AQUA, 7, 4.4) + moon(r+48, 10, TXT, 12, 5) + moon(r+48, 6, ORG, 12, 9.5)
    land = f'<path d="M-104 -30Q-70 -62 -42 -38T-14 -6Q-34 16 -58 8T-104 14ZM-30 104Q-22 58 14 54T56 84L40 104ZM10 -104Q18 -72 48 -74T84 -60V-104Z" fill="#1c5566"/>'
    ping = f'<g transform="translate(-40 -22)"><circle class="ping" r="46" fill="none" stroke="{ORG}" stroke-width="3"/><circle r="6" fill="{ORG}"/></g>'
    return ball(land + ping) + f'<circle r="{r+36}" fill="none" stroke="{VIO}" stroke-width="2" stroke-dasharray="3 11" stroke-linecap="round"/><g class="spin" style="animation-duration:11s;animation-delay:-7s"><g transform="translate({r+36} 0)">' \
        + R(-6, -24, 12, 15, "#1b2a5c", f'stroke="{VIO}" stroke-width="2"') + R(-6, 9, 12, 15, "#1b2a5c", f'stroke="{VIO}" stroke-width="2"') + R(-7, -8, 14, 16, TXT, 'rx="3"') + "</g></g>"

EARTH = (470, 1060, 500, 620)  # center x, center y, radius, satellite orbit
def earth():
    """First stop: the night Earth with its satellite, cut by the mission bar."""
    rnd = random.Random(8); cx, cy, re, ro = EARTH
    panel = lambda x: R(x, -15, 54, 30, "#1b2a5c", f'stroke="{VIO}" stroke-width="2.5"') + f'<path d="M{x+18} -15V15M{x+36} -15V15" stroke="{VIO}" stroke-width="1.5"/>'
    b = [f'<circle cx="{cx}" cy="{cy}" r="{re+90}" fill="url(#g)"/><circle cx="{cx}" cy="{cy}" r="{re}" fill="#0b1c38" stroke="{AQUA}" stroke-width="3"/><g clip-path="url(#e)" fill="none" stroke="{LINE}" stroke-width="1.5">']
    for k in (.25, .5, .75): b.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{re*k}" ry="{re}"/>')
    for a in (20, 38, 56): b.append(f'<ellipse cx="{cx}" cy="{cy-re*math.sin(math.radians(a))+60:.0f}" rx="{re*math.cos(math.radians(a))+30:.0f}" ry="85"/>')
    b.append(f'<g fill="{ORG}" stroke="none">' + "".join(f'<circle cx="{rnd.gauss(rnd.choice([270,470,660]),40):.0f}" cy="{rnd.gauss(700,38):.0f}" r="{rnd.choice([3,4,5])}"/>' for _ in range(30)) + "</g></g>")
    b.append(f'<circle cx="{cx}" cy="{cy}" r="{ro}" fill="none" stroke="{VIO}" stroke-width="2" stroke-dasharray="3 11" stroke-linecap="round"/>')
    b.append(f'<g class="orb"><g transform="translate({cx} {cy-ro}) scale(1.2)"><path d="M-30 0H30" stroke="{TXT}" stroke-width="4"/>{panel(-80)}{panel(26)}'
             + R(-17, -21, 34, 42, "#16213f", f'rx="4" stroke="{TXT}" stroke-width="3"') + f'<path d="M-13 30A13 13 0 0 1 13 30Z" fill="{ORG}"/><path d="M0 21V36" stroke="{ORG}" stroke-width="3"/></g></g>')
    # launch pad on the horizon
    b.append(f'<path d="M{cx-50} {cy-re+2}H{cx+50}" stroke="{TXT}" stroke-width="6" stroke-linecap="round"/><path d="M{cx-42} {cy-re}V{cy-re-62}M{cx-42} {cy-re-56}H{cx-24}M{cx-42} {cy-re-30}H{cx-28}" stroke="{SOFT}" stroke-width="4" stroke-linecap="round"/>')
    return "".join(b)

def scene():
    """One picture for name and story: the ship leaves the Earth, the planets come to it, each stop shows one part of the text."""
    J = P["journey"]; n = len(J) + 1; W, H, bar = 900, 880, 792; S, go = 8.5, 2.2; stay = S - go; L = n*S
    px, py, r, sx, sy = 640, 250, 104, 200, 250; ex, ey, er, eo = EARTH; pad = ey - er - 48
    at = [0] + [1100 + i*W for i in range(n)]; at[n] = at[n-1] + W + 250
    pc = lambda t, whole=L: f"{max(0, min(t/whole, 1))*100:.2f}%"
    ease = "animation-timing-function:cubic-bezier(.6,0,.25,1)"
    slide = lambda name, xs: f"@keyframes {name}{{" + "".join(f"{pc(i*S)},{pc(i*S+stay)}{{transform:translateX({-xs[i]}px);{ease}}}" for i in range(n)) + f"to{{transform:translateX({-xs[n]}px)}}}}.{name}{{animation:{name} {L}s linear infinite}}"
    dock, fly = f"translate({ex}px,{pad}px) rotate(-90deg)", f"translate({sx}px,{sy}px) scale(1.3)"
    ship = [f"0%,{pc(stay-.5)}{{transform:{dock};animation-timing-function:ease-in}}", f"{pc(stay+.35)}{{transform:translate({ex-10}px,330px) rotate(-80deg) scale(1.1);animation-timing-function:linear}}",
            f"{pc(stay+1.1)}{{transform:translate(330px,205px) rotate(-14deg) scale(1.2);animation-timing-function:ease-out}}"]
    for i in range(1, n):
        ship.append(f"{pc(i*S)},{pc(i*S+stay-.25)}{{transform:{fly};animation-timing-function:ease-in-out}}")
        if i < n-1: ship += [f"{pc(i*S+stay+go*.4)}{{transform:translate({sx+90}px,{sy-34}px) rotate(-7deg) scale(1.3);animation-timing-function:ease-in-out}}", f"{pc(i*S+stay+go*.72)}{{transform:translate({sx+45}px,{sy+14}px) rotate(4deg) scale(1.3);animation-timing-function:ease-out}}"]
    ship += [f"{pc(L-go*.55)}{{transform:translate(330px,205px) rotate(-14deg) scale(1.2);animation-timing-function:ease-in-out}}", f"{pc(L-go*.2)}{{transform:translate({ex}px,350px) rotate(-90deg) scale(1.05);animation-timing-function:ease-out}}", f"to{{transform:{dock}}}"]
    burn = [f"0%,{pc(stay-.8)}{{transform:scaleX(0)}}{pc(stay-.4)}{{transform:scaleX(1.3)}}{pc(stay+go*.6)}{{transform:scaleX(1.7)}}"]
    for i in range(1, n): burn.append(f"{pc(i*S)},{pc(i*S+stay-.35)}{{transform:scaleX(.45)}}{pc(i*S+stay)},{pc(i*S+stay+go*.6)}{{transform:scaleX(1.7)}}")
    small = "translate(0,-88px) scale(.36)"
    css = (slide("world", at) + slide("far", [i*W//n for i in range(n+1)]) + slide("near", [2*i*W//n for i in range(n+1)])
           + f"@keyframes name{{0%,{pc(stay-.2)}{{transform:none;{ease}}}{pc(stay+go*.6)},{pc(L-go*.7)}{{transform:{small};{ease}}}to{{transform:none}}}}.name{{transform-origin:50px 150px;animation:name {L}s infinite}}"
           f"@keyframes say{{0%,{pc(stay-.3)}{{opacity:1;transform:none}}{pc(stay)}{{opacity:0;transform:translateX(-40px)}}{pc(stay+.01)},{pc(L-.5)}{{opacity:0;transform:translateX(40px)}}to{{opacity:1;transform:none}}}}.say{{opacity:0;animation:say {L}s linear infinite}}.say.first{{opacity:1}}"
           f"@keyframes lit{{0%,{pc(stay)}{{opacity:1}}{pc(stay+.3)},{pc(L-.4)}{{opacity:0}}to{{opacity:1}}}}.lit{{opacity:0;animation:lit {L}s linear infinite}}.lit.first{{opacity:1}}"
           f"@keyframes ship{{{''.join(ship)}}}.ship{{transform:{dock};animation:ship {L}s infinite}}@keyframes burn{{{''.join(burn)}to{{transform:scaleX(0)}}}}.burn{{transform:scaleX(0);animation:burn {L}s linear infinite}}"
           f"@keyframes rush{{0%,{pc(stay+.3, S)}{{opacity:0;transform:translateX(400px)}}{pc(stay+go*.45, S)}{{opacity:.7}}{pc(stay+go*.8, S)},to{{opacity:0;transform:translateX(-600px)}}}}.rush{{opacity:0;animation:rush {S}s linear infinite}}"
           f"@keyframes orb{{from{{transform:rotate(-75deg)}}to{{transform:rotate(75deg)}}}}.orb{{transform-origin:{ex}px {ey}px;transform:rotate(22deg);animation:orb {L}s linear -{L*97/150:.2f}s infinite}}"
           "@keyframes fl{50%{transform:scaleX(.7)}}.fl{animation:fl .2s linear infinite}@keyframes node{0%,45%{opacity:0}10%,35%{opacity:1}}.node{animation:node 3s linear infinite}"
           "@keyframes spin{to{transform:rotate(360deg)}}.spin{animation:spin 9s linear infinite}@keyframes ping{from{transform:scale(.2);opacity:1}to{transform:scale(1);opacity:0}}.ping{animation:ping 3s ease-out infinite}")
    rnd = random.Random(21)
    sky = lambda k, sizes, op: f'<g fill="{TXT}" opacity="{op}">' + "".join(f'<circle cx="{rnd.randint(0, W)}" cy="{rnd.randint(8, bar-8)}" r="{rnd.choice(sizes)}"/>' for _ in range(k)) + "</g>"
    far, near = sky(90, (.9, 1.3), .5), sky(18, (1.7, 2.2), .6)
    b = [f'<defs><clipPath id="c"><rect width="{W}" height="{H}" rx="10"/></clipPath><clipPath id="ball"><circle r="{r}"/></clipPath><clipPath id="e"><circle cx="{ex}" cy="{ey}" r="{er}"/></clipPath>'
         f'<radialGradient id="g" gradientUnits="userSpaceOnUse" cx="{ex}" cy="{ey}" r="{er+90}"><stop offset=".85" stop-color="{AQUA}" stop-opacity=".55"/><stop offset="1" stop-color="{AQUA}" stop-opacity="0"/></radialGradient>'
         f'<linearGradient id="calm" x2="0" y2="1"><stop offset="0" stop-color="{BG}" stop-opacity="0"/><stop offset=".3" stop-color="{BG}" stop-opacity=".85"/></linearGradient><g id="far">{far}</g><g id="near">{near}</g><g id="earth">{earth()}</g></defs><g clip-path="url(#c)">', R(0, 0, W, H, BG),
         f'<g class="far"><use href="#far"/><use href="#far" x="{W}"/></g><g class="near"><use href="#near"/><use href="#near" x="{W}"/><use href="#near" x="{2*W}"/></g>', R(0, 390, W, bar-390, "url(#calm)"),
         f'<g class="rush" stroke="{AQUA}" stroke-width="2.5" stroke-linecap="round">' + "".join(f'<path d="M{rnd.randint(60, 760)} {y}h{rnd.randint(90, 240)}"/>' for y in range(50, 470, 38)) + "</g>",
         '<g class="world"><use href="#earth"/>' + "".join(f'<g transform="translate({px+at[i]} {py}) scale(1.25)">{planet(J[i-1][0], r)}</g>' for i in range(1, n)) + f'<use href="#earth" x="{at[n]}"/></g>']
    size = min(122, int(122 * 780 / max(width(P["name"], 122, "Heavy"), 1))); low = (456 + bar) / 2
    b.append('<g class="name">' + T(50, 150, P["name"], size, TXT, "Heavy") + "</g>" + '<g class="say first">' + T(54, 232, P["role"], 44, ORG, "DemiBold") + T(54, 284, P["field"], 36, AQUA) + "</g>")
    for i, (tag, head, text) in enumerate(J, 1):
        size = min(50, int(50 * 790 / max(width(head, 50, "Heavy"), 1))); body = []
        if isinstance(text, str):
            lines = wrap(text, 33, "Medium", 790); y = low - (len(lines)*45 + 50)/2 + 32
            body = [T(51, y+58+k*45, l, 33, "#c3cee8") for k, l in enumerate(lines)]
        else:  # a list of [name, description]: names on the left, descriptions on the right
            rows = [(name, wrap(d, 27, "Medium", 595)) for name, d in text]; size = min(size, 44)
            y = low - (sum(len(l) for _, l in rows)*34 + (len(rows)-1)*14 + 50)/2 + 26; row = y + 53
            for name, lines in rows:
                body += [T(51, row, name, 28, AQUA, "Bold")] + [T(245, row+k*34, l, 27, "#c3cee8") for k, l in enumerate(lines)]; row += len(lines)*34 + 14
        b.append(f'<g class="say" style="animation-delay:{i*S-L:g}s">' + T(50, y, head, size, ORG, "Heavy") + "".join(body) + "</g>")
    b.append(f'<g class="ship"><g transform="translate(-40 0)"><g class="burn"><path class="fl" d="M0 -10Q-26 -9 -46 0Q-26 9 0 10Z" fill="{ORG}"/><path class="fl" d="M0 -5Q-14 -4 -24 0Q-14 4 0 5Z" fill="{TXT}"/></g></g>'
             f'<path d="M-14 -13L-38 -34H-46L-36 -8ZM-14 13L-38 34H-46L-36 8Z" fill="{VIO}"/><path d="M-41 -11H-32V11H-41Z" fill="#5a6a96"/><path d="M50 0C34 -17 6 -20 -34 -14V14C6 20 34 17 50 0Z" fill="{TXT}"/>'
             f'<path d="M50 0C43 -7 35 -12 27 -14.500V14.500C35 12 43 7 50 0Z" fill="{ORG}"/><circle cx="9" r="7.500" fill="#1f6f86" stroke="{BG}" stroke-width="2.5"/><circle cx="-13" r="5" fill="#1f6f86" stroke="{BG}" stroke-width="2.5"/></g>')
    b.append(R(0, bar, W, H-bar, BG) + f'<path d="M0 {bar}H{W}" stroke="{LINE}" stroke-width="2"/>')
    gap = (W - 200) / max(n - 1, 1); ny = bar + 32
    b.append(f'<path d="M100 {ny}H{W-100}" stroke="{LINE}" stroke-width="3" stroke-dasharray="2 9" stroke-linecap="round"/>')
    for i, tag in enumerate(["EARTH"] + [x[0] for x in J]):
        x = 100 + i*gap; on = f'class="lit{" first" if i == 0 else ""}" style="animation-delay:{i*S-L if i else 0:g}s"'
        b.append(f'<circle cx="{x:g}" cy="{ny}" r="8" fill="{BG}" stroke="{VIO}" stroke-width="3"/>' + T(x, ny+38, tag, 19, SOFT, "DemiBold", "middle")
                 + f'<g {on}><circle cx="{x:g}" cy="{ny}" r="15" fill="none" stroke="{ORG}" stroke-width="2" opacity=".6"/><circle cx="{x:g}" cy="{ny}" r="8" fill="{ORG}"/>' + T(x, ny+38, tag, 19, ORG, "DemiBold", "middle") + "</g>")
    return svg(W, H, alt_a, b + ["</g>"], css)

def frame(h, title, col): return [R(1.5, 1.5, 587, h-3, BG, f'rx="18" stroke="{LINE}" stroke-width="3"'), T(30, 52, title, 30, col, "Bold")]
def side(s, right):
    """Transparent margin on the inner side and below, so a pair is as wide as the scene and every gap is the same."""
    w, h = map(int, s.split('viewBox="0 0 ')[1].split('"')[0].split())
    return s.replace(f'viewBox="0 0 {w} {h}" width="{w}" height="{h}"', f'viewBox="{-8 if right else 0} 0 {w+8} {h+12}" width="{w+8}" height="{h+12}"', 1)
def work():
    """What the job is about: three stations in a row, each with a small animated picture."""
    title, intro, steps = P["work"]; W, cw, gap, top = 900, 256, 32, 122; b, loop = [], 9
    col_w = (W-60-gap*(len(steps)-1))/len(steps); z = col_w/cw; ph = 160*z  # pictures are drawn 256 wide, then scaled to the column
    texts = [wrap(d, 20, "Medium", col_w) for _, _, d in steps]; H = round(top + ph + 48 + max(map(len, texts))*27 + 16)
    b += [R(1.5, 1.5, W-3, H-3, BG, f'rx="18" stroke="{LINE}" stroke-width="3"'), T(30, 56, title, 34, ORG, "Bold"), T(30, 94, intro, 23, SOFT)]
    late = lambda k: f'style="animation-delay:{k*.45:.2f}s"'
    def model():
        box = lambda x, y, k: f'<g class="in" {late(k)}>' + R(x, y, 74, 46, "#14213f", f'rx="5" stroke="{VIO}" stroke-width="2.5"') + f'<path d="M{x} {y+16}H{x+74}" stroke="{VIO}" stroke-width="2.5"/><path d="M{x+10} {y+26}h38M{x+10} {y+36}h26" stroke="{SOFT}" stroke-width="3" stroke-linecap="round"/></g>'
        sheet = f'<g class="in" {late(6)}><path d="M178 34H218L234 50V126H178Z" fill="{TXT}"/><path d="M218 34V50H234Z" fill="{SOFT}"/><path d="M188 64h34M188 76h34M188 88h24M188 100h34M188 112h18" stroke="#5a6c9c" stroke-width="4" stroke-linecap="round"/></g>'
        return f'<path class="in" {late(1)} d="M59 64V82M59 82H40V96M59 82H122V96" fill="none" stroke="{SOFT}" stroke-width="2.5"/>' + box(22, 18, 0) + box(12, 96, 2) + box(92, 96, 3) + f'<path class="in" {late(5)} d="M104 42H164M154 33L165 42L154 51" fill="none" stroke="{ORG}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>' + sheet
    def code():
        rows = [[(0, 62, VIO), (70, 70, ORG)], [(0, 36, AQUA), (44, 58, TXT)], [(22, 48, VIO), (78, 84, TXT)], [(22, 96, AQUA), (126, 40, ORG)], [(22, 58, VIO), (88, 30, TXT)], [(0, 12, TXT)]]
        out, k = [], 0
        for r, row in enumerate(rows):
            y = 32 + r*20; out.append(R(16, y-3, 9, 6, LINE, 'rx="3"'))
            for x, w, c in row: out.append(R(40+x, y-4, w, 8, c, f'rx="4" class="type" {late(k*.7)}')); k += 1
        return "".join(out) + f'<rect class="blink" x="60" y="122" width="10" height="18" fill="{ORG}"/>' + f'<g transform="translate(212 122)"><circle r="25" fill="#14213f" stroke="{AQUA}" stroke-width="2.5"/>' + T(0, 7, "C++", 20, TXT, "Bold", "middle") + "</g>"
    def shell():
        tick = lambda y, w, k: f'<g class="in" {late(k)}><path d="M18 {y}l6 6l11 -12" fill="none" stroke="{AQUA}" stroke-width="3.500" stroke-linecap="round" stroke-linejoin="round"/>' + R(48, y-4, w, 8, SOFT, 'rx="4"') + "</g>"
        return (R(0, 0, cw, 28, "#14213f") + "".join(f'<circle cx="{18+i*18}" cy="14" r="5" fill="{c}"/>' for i, c in enumerate((ORG, VIO, AQUA))) + T(18, 58, "$", 22, ORG, "Bold") + f'<g class="in" {late(1)}>' + T(38, 58, "./automate.sh", 21, TXT, "DemiBold") + "</g>"
                + tick(80, 120, 3) + tick(102, 164, 4.5) + tick(124, 92, 6) + R(18, 142, cw-36, 6, LINE, 'rx="3"') + R(18, 142, cw-36, 6, AQUA, f'rx="3" class="load"'))
    def test():
        cells = "".join(R(20+c*37, 22+r*42, 29, 32, "#14213f", f'rx="6" stroke="{LINE}" stroke-width="2"') + f'<g class="in" {late((r*6+c)*.6)}>' + R(20+c*37, 22+r*42, 29, 32, "#1c5566", f'rx="6" stroke="{AQUA}" stroke-width="2.5"') + "</g>" for r in range(3) for c in range(6))
        return cells + f'<g class="in" {late(11)}><circle cx="212" cy="122" r="25" fill="#14213f" stroke="{ORG}" stroke-width="3"/><path d="M201 122l8 9l15 -17" fill="none" stroke="{ORG}" stroke-width="4.500" stroke-linecap="round" stroke-linejoin="round"/></g>'
    draw = dict(model=model, code=code, test=test, shell=shell)
    for i, ((name, kind, _), lines) in enumerate(zip(steps, texts)):
        x = 30 + i*(col_w+gap); col = (VIO, AQUA, ORG)[i % 3]; mid = top + ph/2
        b.append(f'<g transform="translate({x:g} {top}) scale({z:.4f})"><clipPath id="w{i}"><rect width="{cw}" height="160" rx="14"/></clipPath><g clip-path="url(#w{i})">{R(0, 0, cw, 160, "#0f1a33")}{draw[kind]()}</g>' + R(0, 0, cw, 160, "none", f'rx="14" stroke="{LINE}" stroke-width="2.5"') + "</g>"
                 + T(x, round(top+ph+36), name, 21, col, "Bold") + "".join(T(x, round(top+ph+67)+k*27, l, 20, TXT) for k, l in enumerate(lines)))
        if i: b.append(f'<path d="M{x-gap+8:g} {mid:g}h12M{x-gap+16:g} {mid-7:g}l8 7l-8 7" fill="none" stroke="{SOFT}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>')
    css = (f"@keyframes in{{0%{{opacity:0}}5%,88%{{opacity:1}}94%,100%{{opacity:0}}}}.in{{animation:in {loop}s linear infinite backwards}}"
           f"@keyframes type{{0%{{transform:scaleX(0);opacity:1}}5%,88%{{transform:none;opacity:1}}94%,100%{{transform:none;opacity:0}}}}.type{{transform-box:fill-box;transform-origin:left;animation:type {loop}s linear infinite backwards}}"
           f"@keyframes load{{0%,10%{{transform:scaleX(0)}}50%{{transform:scaleX(.6)}}80%,100%{{transform:none}}}}.load{{transform-box:fill-box;transform-origin:left;animation:load {loop}s ease-in-out infinite}}"
           "@keyframes blink{50%{opacity:0}}.blink{animation:blink 1s steps(1) infinite}")
    return svg(W, H, alt_w, b, css)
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
def icon(kind):
    """Small animated sign in the top right corner of a study panel, drawn around 0,0."""
    st = f'fill="#14213f" stroke="{TXT}" stroke-width="2.5" stroke-linejoin="round"'
    dot = lambda x, y, k, r=5: f'<circle cx="{x}" cy="{y}" r="{r}" fill="#14213f" stroke="{TXT}" stroke-width="2.5"/><circle class="on" style="animation-delay:{k*.4-3.2:.1f}s" cx="{x}" cy="{y}" r="{r}" fill="{ORG}"/>'
    wire = lambda d: f'<path d="{d}" fill="none" stroke="{SOFT}" stroke-width="2.5"/>'
    if kind == "blocks": return "".join(f'<rect x="{x}" y="{y}" width="22" height="18" rx="3" {st}/><rect class="on" style="animation-delay:{k*.5-3.2:.1f}s" x="{x}" y="{y}" width="22" height="18" rx="3" fill="{ORG}"/>' for k, (x, y) in enumerate(((-24, 5), (2, 5), (-11, -17))))
    if kind == "chip": return wire("M-9 -26V26M0 -26V26M9 -26V26M-26 -9H26M-26 0H26M-26 9H26") + f'<rect x="-17" y="-17" width="34" height="34" rx="4" {st}/>' + dot(0, 0, 0, 6)
    if kind == "shield": return f'<path d="M0 -26L22 -17V1C22 14 13 22 0 28C-13 22 -22 14 -22 1V-17Z" {st}/><path class="on" d="M-9 1L-2 9L11 -8" fill="none" stroke="{ORG}" stroke-width="4.500" stroke-linecap="round" stroke-linejoin="round"/>'
    if kind == "net": return wire("M-22 12L-6 -16L20 -8L8 18ZM-6 -16L8 18") + dot(-22, 12, 0) + dot(-6, -16, 1) + dot(20, -8, 2) + dot(8, 18, 3)
    if kind == "tree": return wire("M0 -20L-15 2L-24 22M-15 2L-5 22M0 -20L15 2L22 22") + dot(0, -20, 0) + dot(-15, 2, 1) + dot(15, 2, 1) + dot(-24, 22, 2) + dot(-5, 22, 2) + dot(22, 22, 2)
    pts = [(-22, -12), (-22, 12), (0, -20), (0, 0), (0, 20), (22, 0)]
    return wire("".join(f"M{a} {b}L{c} {e}" for a, b in pts[:2] for c, e in pts[2:5]) + "".join(f"M{c} {e}L22 0" for c, e in pts[2:5])) + "".join(dot(x, y, k) for (x, y), k in zip(pts, (0, 0, 1, 1, 1, 2)))

def rows(topics):
    n, x = 1, 30
    for s in topics:
        w = width(s, 21) + 30
        if x + w > 562 and x > 30: x = 30; n += 1
        x += w + 10
    return n
def study(k, item):
    """One subject: topics as chips that light up in turn, and the courses they come from."""
    title, kind, topics, course = item; col = [AQUA, VIO, ORG][k % 3]
    pair = P["studies"][k//2*2:k//2*2+2]; h = 132 + 50*max(rows(i[2]) for i in pair)
    b, x, y = frame(h, title, col), 30, 106; loop = max(5, len(topics)*.6 + 2)
    for n, s in enumerate(topics):
        w = width(s, 21) + 30
        if x + w > 562 and x > 30: x = 30; y += 50
        b.append(R(x, y-28, w, 41, "#14213f", f'rx="20.500" stroke="{LINE}" stroke-width="1.5"') + R(x, y-28, w, 41, "#1c5566", f'rx="20.500" stroke="{AQUA}" stroke-width="2.5" class="hit" style="animation-delay:{n*.6:.1f}s"')
                 + T(x+w/2, y, s, 21, TXT, "Medium", "middle")); x += w + 10
    note = "Course" + ("s" if ", " in course else "") + ": " + course
    if not wanted and width(note, 18) > 535: raise SystemExit(f"Too long for its panel: {note}")
    b.append(T(30, h-24, note, 18, SOFT) + f'<g transform="translate(536 46)"><g transform="scale(1.15)">{icon(kind)}</g></g>')
    css = (f"@keyframes hit{{0%{{opacity:0}}4%{{opacity:1}}26%,100%{{opacity:0}}}}.hit{{opacity:0;animation:hit {loop:.1f}s linear infinite}}"
           "@keyframes on{0%{opacity:0}8%,30%{opacity:1}55%,100%{opacity:0}}.on{opacity:0;animation:on 3.2s linear infinite}")
    return svg(590, h, alt_study(item), b, css)
def button(t): return svg(390, 64, t, [R(1.5, 1.5, 387, 61, BG, f'rx="10" stroke="{ORG}" stroke-width="3"'), T(195, 41, t, 25, TXT, "DemiBold", "middle")])

def render():
    h = max(skills(300)[0], path(300)[0])
    return {"scene": scene(), "work": work(), "skills": side(skills(h)[1], 0), "path": side(path(h)[1], 1), **{slug(i): side(study(k, i), k % 2) for k, i in enumerate(P.get("studies", []))}, **{f"contact-{t.lower()}": button(t) for t, _ in P["contacts"]}}
while True:
    wanted.clear(); files = render()
    if not wanted: break
    keys = list(dict.fromkeys(wanted))
    res = subprocess.run(["swift", str(ROOT/"scripts/outline.swift")], input=json.dumps(keys), capture_output=True, text=True)
    if res.returncode: raise SystemExit(res.stderr)
    cache.update(zip(keys, map(tuple, json.loads(res.stdout))))
# GitHub can show the previous page for a while after a push: keep the images of the last commits too
log = subprocess.run(["git", "log", "-3", "--format=%H", "--", "README.md"], cwd=ROOT, capture_output=True, text=True).stdout.split()
recent = " ".join(subprocess.run(["git", "show", f"{c}:README.md"], cwd=ROOT, capture_output=True, text=True).stdout for c in log)
for old in (ROOT/"assets").glob("*.svg"):
    if f"assets/{old.name}" not in recent: old.unlink()
# the name changes with the content, so browsers never show an old copy
named = {n: f"{n}.{hashlib.sha256(s.encode()).hexdigest()[:8]}.svg" for n, s in files.items()}
for n, s in files.items(): (ROOT/"assets"/named[n]).write_text(s)

E = lambda s: escape(s, quote=True)
alt_s = "Skills. " + ". ".join(f'{k}: {", ".join(v)}' for k, v in P["skills"])
alt_p = "Path. " + ". ".join(f"{a}: {t}, {d}" for a, t, d in P["path"])
studies = "\n".join(f'  <img src="assets/{slug(i)}.svg" alt="{E(alt_study(i))}" width="410">' for i in P.get("studies", []))
links = "\n".join(f'  <a href="{E(u)}"><img src="assets/contact-{t.lower()}.svg" alt="{E(t)}" width="270"></a>' for t, u in P["contacts"])
projects = "".join(f"### {group}\n\n" + "\n".join((f"- **[{t}]({u})**: {d}" if u else f"- **{t}**: {d}") for t, u, d in items) + "\n\n" for group, items in P.get("projects", {}).items())
readme = f'''<img src="assets/scene.svg" alt="{E(alt_a)}" width="824">

<img src="assets/work.svg" alt="{E(alt_w)}" width="824">

<p>
  <img src="assets/skills.svg" alt="{E(alt_s)}" width="410">
  <img src="assets/path.svg" alt="{E(alt_p)}" width="410">
{studies}
</p>

{projects}<p>
{links}
</p>
'''
for n, name in named.items(): readme = readme.replace(f'src="assets/{n}.svg"', f'src="assets/{name}"')
(ROOT/"README.md").write_text(readme)
todo = json.dumps(P).count("TODO")
print(f"Built {len(files)} images." + (f" {todo} TODO values left in profile.json: do not publish yet." if todo else " Ready to publish."))
