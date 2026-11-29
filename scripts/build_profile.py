"""Builds every animated SVG used by the profile README.

Run locally (uses `gh auth token`) or in GitHub Actions (uses GH_TOKEN).
Live numbers come from the GitHub GraphQL API; if the API is unreachable
the last saved numbers in assets/profile/stats.json are reused.
"""
import datetime, html, json, math, os, subprocess, urllib.request

USER = "chyk2468"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "profile")
os.makedirs(OUT, exist_ok=True)

CY, VI, PK, GR = "#22d3ee", "#a78bfa", "#f472b6", "#4ade80"
BG, PANEL, LINE, MUTED, TXT, SOFT = "#05070d", "#0b1120", "#1e293b", "#64748b", "#e2e8f0", "#94a3b8"
SANS = "'Segoe UI',Inter,-apple-system,Helvetica,Arial,sans-serif"
MONO = "'JetBrains Mono',Consolas,'SF Mono',Menlo,'Courier New',monospace"
PROJECTS_BUILT = 42
E = lambda s: html.escape(str(s), quote=True)


# ---------- live data ----------
def fetch():
    cache = os.path.join(OUT, "stats.json")
    q = """query($u:String!){user(login:$u){
      repositories(ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC,first:100){totalCount nodes{stargazerCount}}
      contributionsCollection{totalCommitContributions contributionCalendar{totalContributions weeks{contributionDays{contributionCount}}}}}}"""
    try:
        tok = os.environ.get("GH_TOKEN") or subprocess.run(["gh", "auth", "token"], capture_output=True, text=True).stdout.strip()
        req = urllib.request.Request("https://api.github.com/graphql", data=json.dumps({"query": q, "variables": {"u": USER}}).encode(),
                                     headers={"Authorization": f"bearer {tok}", "Content-Type": "application/json", "User-Agent": "profile-builder"})
        u = json.load(urllib.request.urlopen(req, timeout=30))["data"]["user"]
        cc = u["contributionsCollection"]
        d = {"contributions": cc["contributionCalendar"]["totalContributions"], "commits": cc["totalCommitContributions"],
             "stars": sum(n["stargazerCount"] for n in u["repositories"]["nodes"]), "repos": u["repositories"]["totalCount"],
             "weeks": [sum(x["contributionCount"] for x in w["contributionDays"]) for w in cc["contributionCalendar"]["weeks"]],
             "synced": datetime.date.today().isoformat()}
        json.dump(d, open(cache, "w"), indent=1)
        return d
    except Exception as ex:
        print("API failed, using cache:", ex)
        return json.load(open(cache))


# ---------- helpers ----------
def wrap(t, n):
    out, cur = [], ""
    for w in t.split():
        if len(cur) + len(w) + 1 > n and cur: out.append(cur); cur = w
        else: cur = (cur + " " + w).strip()
    return out + ([cur] if cur else [])

def keyed(points):
    out = []
    for t, v in points:
        t = round(min(max(t, 0), 1), 4)
        if out and out[-1][0] >= t: out[-1] = (out[-1][0], v) if out[-1][0] > t else (t, v)
        else: out.append((t, v))
    if out[0][0] != 0: out.insert(0, (0, out[0][1]))
    if out[-1][0] != 1: out.append((1, out[-1][1]))
    return ";".join(f"{t:g}" for t, _ in out), ";".join(str(v) for _, v in out)

def anim(attr, points, T):
    kt, v = keyed(points)
    return f'<animate attributeName="{attr}" values="{v}" keyTimes="{kt}" dur="{T}s" repeatCount="indefinite"/>'

def show(a, T, b=0.985):
    """opacity 0 until time a (seconds), visible until fraction b of the loop"""
    return anim("opacity", [(0, 0), (a / T, 0), (a / T + .004, 1), (b, 1), (b + .006, 0)], T)

def blink(dur=.9):
    return f'<animate attributeName="opacity" values="1;0" dur="{dur}s" calcMode="discrete" repeatCount="indefinite"/>'

def hud(w, h, label, code, body, defs="", scan=True, chrome=True):
    br = lambda x, y, dx, dy: f'<path d="M{x},{y+dy*18} L{x},{y} L{x+dx*18},{y}" fill="none" stroke="{CY}" stroke-width="2"/>'
    top = (f'<text x="30" y="32" class="lb">// {E(label)}</text>'
           f'<g><text x="{w-30}" y="32" text-anchor="end" class="cd">{E(code)}</text>'
           f'<circle cx="{w-30-len(code)*8.6-12:.0f}" cy="28" r="4" fill="{GR}">{blink(1.4)}</circle></g>') if chrome else ""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">
<defs>
<linearGradient id="gt" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{CY}"><animate attributeName="stop-color" values="{CY};{VI};{PK};{CY}" dur="8s" repeatCount="indefinite"/></stop><stop offset="1" stop-color="{VI}"><animate attributeName="stop-color" values="{VI};{PK};{CY};{VI}" dur="8s" repeatCount="indefinite"/></stop></linearGradient>
<linearGradient id="holo" gradientUnits="objectBoundingBox" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{VI}"/><stop offset=".35" stop-color="{CY}"/><stop offset=".65" stop-color="{PK}"/><stop offset="1" stop-color="{VI}"/>
<animateTransform attributeName="gradientTransform" type="rotate" from="0 .5 .5" to="360 .5 .5" dur="7s" repeatCount="indefinite"/></linearGradient>
<linearGradient id="scan" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{CY}" stop-opacity="0"/><stop offset=".5" stop-color="{CY}" stop-opacity=".07"/><stop offset="1" stop-color="{CY}" stop-opacity="0"/></linearGradient>
<radialGradient id="vig" cx=".5" cy=".5" r=".75"><stop offset=".6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".55"/></radialGradient>
<filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="40"/></filter>
<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<pattern id="grid" width="28" height="28" patternUnits="userSpaceOnUse"><path d="M28 0H0V28" fill="none" stroke="#7dd3fc" stroke-width=".5"/></pattern>
<clipPath id="card"><rect width="{w}" height="{h}" rx="14"/></clipPath>
{defs}
</defs>
<style>
.lb{{font:600 11px {MONO};fill:{CY};letter-spacing:2.5px}}
.cd{{font:600 11px {MONO};fill:{MUTED};letter-spacing:2px}}
</style>
<g clip-path="url(#card)">
<rect width="{w}" height="{h}" fill="{BG}"/>
<rect width="{w}" height="{h}" fill="url(#grid)" opacity=".06"/>
{body}
{f'<rect x="0" y="-80" width="{w}" height="80" fill="url(#scan)"><animate attributeName="y" values="-80;{h}" dur="5s" repeatCount="indefinite"/></rect>' if scan else ''}
<rect width="{w}" height="{h}" fill="url(#vig)"/>
</g>
<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="14" fill="none" stroke="url(#holo)" stroke-width="1.6" opacity=".9"/>
{br(10,10,1,1)}{br(w-10,10,-1,1)}{br(10,h-10,1,-1)}{br(w-10,h-10,-1,-1)}
{top}
</svg>'''


# ---------- 1. hero ----------
def hero(d):
    W, H, T = 1000, 460, 4.2
    defs, body = [], []
    # horizon + perspective floor
    hz = 330
    body.append(f'<ellipse cx="500" cy="{hz}" rx="460" ry="34" fill="{VI}" opacity=".45" filter="url(#blur)"/>')
    body.append(f'<ellipse cx="820" cy="170" rx="160" ry="120" fill="{CY}" opacity=".16" filter="url(#blur)"/>')
    body.append(f'<ellipse cx="160" cy="110" rx="170" ry="110" fill="{VI}" opacity=".2" filter="url(#blur)"><animate attributeName="cx" values="160;330;160" dur="14s" repeatCount="indefinite"/></ellipse>')
    for k in range(-14, 15):
        body.append(f'<line x1="{500 + k*22}" y1="{hz}" x2="{500 + k*150}" y2="{H}" stroke="{VI}" stroke-opacity=".35" stroke-width="1"/>')
    for i in range(8):
        body.append(f'<line x1="0" x2="{W}" y1="{hz}" y2="{hz}" stroke="{CY}" stroke-width="1.2"><animate attributeName="y1" values="{hz};{H}" dur="2.4s" begin="-{i*0.3:.2f}s" repeatCount="indefinite" calcMode="spline" keySplines=".55 0 1 1" keyTimes="0;1"/><animate attributeName="y2" values="{hz};{H}" dur="2.4s" begin="-{i*0.3:.2f}s" repeatCount="indefinite" calcMode="spline" keySplines=".55 0 1 1" keyTimes="0;1"/><animate attributeName="stroke-opacity" values="0;.75" dur="2.4s" begin="-{i*0.3:.2f}s" repeatCount="indefinite"/></line>')
    body.append(f'<line x1="0" x2="{W}" y1="{hz}" y2="{hz}" stroke="{CY}" stroke-width="1.5" filter="url(#glow)"/>')
    # neural network
    xs, counts, cy0 = [712, 790, 868, 940], [3, 5, 5, 2], 180
    layers = [[(x, cy0 + (j - (n - 1) / 2) * 44) for j in range(n)] for x, n in zip(xs, counts)]
    for L in range(3):
        for a in layers[L]:
            for b in layers[L + 1]:
                body.append(f'<line x1="{a[0]}" y1="{a[1]:.0f}" x2="{b[0]}" y2="{b[1]:.0f}" stroke="#334155" stroke-width=".8"/>')
    seg = 0.9
    for L in range(3):
        for idx, a in enumerate(layers[L]):
            for jdx, b in enumerate(layers[L + 1]):
                if (idx * 3 + jdx + L) % 3: continue
                t0, t1 = L * seg / T, (L + 1) * seg / T
                kt, kp = keyed([(0, 0), (t0, 0), (t1, 1), (1, 1)])
                col = [CY, VI, PK][L]
                body.append(f'<circle r="3" fill="{col}" filter="url(#glow)"><animateMotion path="M{a[0]},{a[1]:.0f} L{b[0]},{b[1]:.0f}" keyPoints="{kp}" keyTimes="{kt}" calcMode="linear" dur="{T}s" repeatCount="indefinite"/>{anim("opacity", [(0,0),(t0,0),(t0+.01,1),(t1,1),(t1+.01,0)], T)}</circle>')
    for L, layer in enumerate(layers):
        for (x, y) in layer:
            ta = L * seg / T
            body.append(f'<circle cx="{x}" cy="{y:.0f}" r="7" fill="{PANEL}" stroke="{CY if L < 3 else GR}" stroke-width="1.6"/>')
            body.append(f'<circle cx="{x}" cy="{y:.0f}" r="3.5" fill="{CY if L < 3 else GR}">{anim("opacity", [(0,.25),(ta,.25),(ta+.02,1),(ta+.2,.25),(1,.25)], T)}</circle>')
    body.append(f'<text x="826" y="305" text-anchor="middle" style="font:500 10.5px {MONO};fill:{MUTED};letter-spacing:1.5px">problem → model → shipped product</text>')
    # glitch name
    nm, ny = "Yashwant Kumar Chitchula", 156
    nstyle = f"font:800 52px {SANS}"
    body.append(f'<text x="40" y="96" style="font:600 15px {MONO};fill:{CY}">&gt; whoami<tspan style="fill:{MUTED}"> --verbose</tspan></text>')
    for col, dx in [(PK, -3), (CY, 3)]:
        body.append(f'<text x="40" y="{ny}" textLength="610" lengthAdjust="spacingAndGlyphs" style="{nstyle};fill:{col}" opacity="0">{nm}'
                    f'{anim("opacity", [(0,0),(.86,0),(.865,.85),(.88,0),(.9,.85),(.915,0),(1,0)], 4.5)}'
                    f'<animateTransform attributeName="transform" type="translate" values="0 0;{dx} 0;{-dx} 1;{dx} -1;0 0" dur=".25s" repeatCount="indefinite"/></text>')
    body.append(f'<text x="40" y="{ny}" textLength="610" lengthAdjust="spacingAndGlyphs" style="{nstyle};fill:url(#gt)">{nm}</text>')
    body.append(f'<text x="42" y="192" style="font:600 13.5px {MONO};fill:{VI};letter-spacing:2px">AI ENGINEER  //  LLM AGENTS · RAG · VISION · IoT</text>')
    # typing line
    phrases = ["I build AI agents that take real actions", "I ship offline RAG over private documents",
               "I turn camera feeds into live analytics", "I wire ESP32 sensors to real-time alerts",
               "I make model decisions explainable"]
    n, S, cw, x0, y = len(phrases), 3.8, 12, 66, 240
    TT = n * S
    curpts = [(0, x0)]
    for i, p in enumerate(phrases):
        Wd = len(p) * cw + 2
        s, Ls = i / n, 1 / n
        pts = [(0, 0), (s, 0), (s + .42 * Ls, Wd), (s + .84 * Ls, Wd), (s + .97 * Ls, 0), (1, 0)]
        kt, v = keyed([(t, round(vv)) for t, vv in pts])
        defs.append(f'<clipPath id="ty{i}"><rect x="{x0}" y="{y-22}" height="32" width="0"><animate attributeName="width" values="{v}" keyTimes="{kt}" dur="{TT}s" repeatCount="indefinite"/></rect></clipPath>')
        body.append(f'<text x="{x0}" y="{y}" clip-path="url(#ty{i})" textLength="{len(p)*cw}" lengthAdjust="spacingAndGlyphs" style="font:500 20px {MONO};fill:{TXT}">{E(p)}</text>')
        curpts += [(s, x0), (s + .42 * Ls, x0 + Wd), (s + .84 * Ls, x0 + Wd), (s + .97 * Ls, x0)]
    kt, v = keyed([(t, round(vv)) for t, vv in curpts + [(1, x0)]])
    body.append(f'<text x="42" y="{y}" style="font:700 20px {MONO};fill:{GR}">❯</text>')
    body.append(f'<rect y="{y-18}" width="10" height="22" fill="{CY}" x="{x0}"><animate attributeName="x" values="{v}" keyTimes="{kt}" dur="{TT}s" repeatCount="indefinite"/>{blink()}</rect>')
    # availability badge
    body.append(f'''<g transform="translate(40,266)"><rect width="430" height="34" rx="17" fill="#052e16" stroke="{GR}" stroke-opacity=".7"/>
<circle cx="20" cy="17" r="5" fill="{GR}"/><circle cx="20" cy="17" r="5" fill="none" stroke="{GR}"><animate attributeName="r" values="5;13" dur="1.6s" repeatCount="indefinite"/><animate attributeName="opacity" values="1;0" dur="1.6s" repeatCount="indefinite"/></circle>
<text x="36" y="22" style="font:700 12.5px {MONO};fill:{GR};letter-spacing:1px">AVAILABLE · AI/ML + SOFTWARE ENGINEERING ROLES</text></g>''')
    # bottom ticker
    tick = f"{d['contributions']} CONTRIBUTIONS / 12 MO   ◆   {d['commits']} COMMITS   ◆   {PROJECTS_BUILT} PROJECTS BUILT   ◆   {d['stars']} STARS EARNED   ◆   "
    tw = len(tick) * 7.2
    body.append(f'<rect x="0" y="{H-34}" width="{W}" height="34" fill="{BG}" opacity=".78"/><line x1="0" x2="{W}" y1="{H-34}" y2="{H-34}" stroke="{LINE}"/>')
    body.append(f'<g><text y="{H-13}" style="font:600 12px {MONO};fill:{SOFT};letter-spacing:.5px">'
                + "".join(f'<tspan x="{k*tw:.0f}">{E(tick)}</tspan>' for k in range(3))
                + f'</text><animateTransform attributeName="transform" type="translate" from="0 0" to="-{tw:.0f} 0" dur="{len(tick)*0.16:.0f}s" repeatCount="indefinite"/></g>')
    return hud(W, H, "IDENTITY", "YASH.OS v2 · ONLINE", "\n".join(body), "\n".join(defs))


# ---------- 2. terminal ----------
def terminal(d):
    W, H, T = 1000, 410, 21
    blocks = [("whoami", [("Yashwant Kumar Chitchula · AI Engineer · B.Tech CSE (AI and ML)", TXT)]),
              ("./scan --projects", "BAR"),
              ("git log --since=12.months | stats", [(f"{d['contributions']} contributions · {d['commits']} commits · {d['stars']} stars earned", TXT)]),
              ("./run_checks --candidate yash", [("✓ ships end to end    ✓ privacy-first AI    ✓ hardware → cloud", GR)]),
              ("status", [("● AVAILABLE — open to AI/ML and Software Engineering roles", GR)])]
    body, defs = [], []
    body.append(f'<rect x="0" y="0" width="{W}" height="46" fill="{PANEL}"/><line x1="0" x2="{W}" y1="46" y2="46" stroke="{LINE}"/>')
    body.append(f'<text x="500" y="28" text-anchor="middle" style="font:500 12px {MONO};fill:{MUTED}">yash@ai-lab: ~ — zsh</text>')
    for i, c in enumerate(["#ff5f57", "#febc2e", "#28c840"]):
        body.append(f'<circle cx="{34+i*20}" cy="23" r="6" fill="{c}"/>')
    y, cw, x0 = 86, 9, 72
    for b, (cmd, out) in enumerate(blocks + [("hire --now", None)]):
        s = 0.6 + b * 3.0
        g = [f'<g opacity="0">{show(s, T)}']
        g.append(f'<text x="30" y="{y}" style="font:700 15px {MONO};fill:{GR}">➜</text><text x="50" y="{y}" style="font:700 15px {MONO};fill:{CY}">~</text>')
        L = len(cmd) * cw
        defs.append(f'<clipPath id="tc{b}"><rect x="{x0}" y="{y-16}" height="22" width="0">{anim("width", [(0,0),(s/T,0),((s+.9)/T,L+2),(1,L+2)], T)}</rect></clipPath>')
        g.append(f'<text x="{x0}" y="{y}" clip-path="url(#tc{b})" textLength="{L}" lengthAdjust="spacingAndGlyphs" style="font:500 15px {MONO};fill:{TXT}">{E(cmd)}</text>')
        g.append("</g>")
        body.append("".join(g))
        if out == "BAR":
            a = s + 1.2
            body.append(f'<g opacity="0">{show(a, T)}<rect x="{x0}" y="{y+12}" width="240" height="12" rx="3" fill="{LINE}"/>'
                        f'<rect x="{x0}" y="{y+12}" height="12" rx="3" fill="url(#gt)" width="0">{anim("width", [(0,0),(a/T,0),((a+1.2)/T,240),(1,240)], T)}</rect></g>')
            body.append(f'<text x="{x0+256}" y="{y+23}" opacity="0" style="font:500 15px {MONO};fill:{TXT}">{show(a+1.25, T)}{PROJECTS_BUILT} projects · 20+ AI/ML systems · 10 LLM agents · 6 vision</text>')
        elif out:
            for k, (txt, col) in enumerate(out):
                body.append(f'<text x="{x0}" y="{y+24+k*22}" opacity="0" xml:space="preserve" style="font:500 15px {MONO};fill:{col}">{show(s+1.15, T)}{E(txt)}</text>')
        else:
            body.append(f'<g opacity="0">{show(s+.9, T)}<rect x="{x0+L+4}" y="{y-14}" width="10" height="18" fill="{CY}">{blink()}</rect></g>')
        y += 56
    return hud(W, H, "", "", "\n".join(body), "\n".join(defs), scan=False, chrome=False)


# ---------- 3. live stats ----------
def stats(d):
    W, H = 1000, 280
    body, defs = [], []
    tiles = [(d["contributions"], "", "CONTRIBUTIONS · 12 MO", CY), (d["commits"], "", "COMMITS · 12 MO", VI),
             (PROJECTS_BUILT, "", "PROJECTS BUILT", PK), (d["stars"], "", "STARS EARNED", GR)]
    fs, lh, dw = 40, 46, 24
    for i, (num, suf, lab, col) in enumerate(tiles):
        tx, ty = 30 + (i % 2) * 232, 58 + (i // 2) * 106
        body.append(f'<rect x="{tx}" y="{ty}" width="216" height="92" rx="10" fill="{PANEL}" stroke="{LINE}"/>')
        body.append(f'<rect x="{tx}" y="{ty}" width="3" height="92" fill="{col}"/>')
        body.append(f'<text x="{tx+18}" y="{ty+24}" style="font:600 10.5px {MONO};fill:{MUTED};letter-spacing:1.5px">{lab}</text>')
        s = str(num); base = ty + 72; sx = tx + 18
        defs.append(f'<clipPath id="od{i}"><rect x="{sx-2}" y="{base-38}" width="{len(s)*dw+6}" height="{lh}"/></clipPath>')
        cols = []
        for j, ch in enumerate(s):
            seq = list(range(10)) + list(range(int(ch) + 1))
            t = "".join(f'<text x="{sx+j*dw}" y="{base+k*lh}" style="font:800 {fs}px {MONO};fill:{TXT}">{v}</text>' for k, v in enumerate(seq))
            cols.append(f'<g>{t}<animateTransform attributeName="transform" type="translate" from="0 0" to="0 -{(len(seq)-1)*lh}" begin="{.12*i+.08*j:.2f}s" dur="2.2s" fill="freeze" calcMode="spline" keySplines=".15 .85 .25 1" keyTimes="0;1"/></g>')
        body.append(f'<g clip-path="url(#od{i})">{"".join(cols)}</g>')
    # contribution chart
    raw = d["weeks"][-52:]
    wk, acc = [], 0
    for v in raw:
        acc += v; wk.append(acc)
    cx0, cx1, cy0, cy1 = 520, 966, 78, 236
    mx = max(wk) or 1
    pts = [(cx0 + i * (cx1 - cx0) / (len(wk) - 1), cy1 - v / mx * (cy1 - cy0)) for i, v in enumerate(wk)]
    def smooth(p):
        s = f"M{p[0][0]:.1f},{p[0][1]:.1f}"
        for i in range(len(p) - 1):
            p0, p1, p2, p3 = p[max(i-1,0)], p[i], p[i+1], p[min(i+2,len(p)-1)]
            c1 = (p1[0] + (p2[0]-p0[0])/6, min(cy1, p1[1] + (p2[1]-p0[1])/6))
            c2 = (p2[0] - (p3[0]-p1[0])/6, min(cy1, p2[1] - (p3[1]-p1[1])/6))
            s += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
        return s
    line = smooth(pts)
    defs.append(f'<linearGradient id="ar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{CY}" stop-opacity=".45"/><stop offset="1" stop-color="{CY}" stop-opacity="0"/></linearGradient>')
    body.append(f'<rect x="500" y="58" width="480" height="198" rx="10" fill="{PANEL}" stroke="{LINE}"/>')
    for k in range(4):
        yy = cy0 + k * (cy1 - cy0) / 3
        body.append(f'<line x1="{cx0}" x2="{cx1}" y1="{yy:.0f}" y2="{yy:.0f}" stroke="{LINE}" stroke-dasharray="2 4"/>')
    body.append(f'<text x="{cx0}" y="74" style="font:600 10.5px {MONO};fill:{MUTED};letter-spacing:1.5px">CUMULATIVE CONTRIBUTIONS · LAST 52 WEEKS</text>')
    T = 9
    body.append(f'<path d="{line} L{cx1},{cy1} L{cx0},{cy1} Z" fill="url(#ar)" opacity="0">{anim("opacity", [(0,0),(.22,0),(.34,1),(.94,1),(.98,0)], T)}</path>')
    body.append(f'<path d="{line}" fill="none" stroke="url(#gt)" stroke-width="2.5" pathLength="100" stroke-dasharray="100" stroke-dashoffset="100" filter="url(#glow)">{anim("stroke-dashoffset", [(0,100),(.3,0),(.94,0),(.98,100)], T)}</path>')
    body.append(f'<circle r="5" fill="#fff" filter="url(#glow)"><animateMotion path="{line}" keyPoints="0;1;1" keyTimes="0;.3;1" calcMode="linear" dur="{T}s" repeatCount="indefinite"/>{anim("opacity", [(0,1),(.94,1),(.98,0)], T)}</circle>')
    px, py = pts[-1]
    body.append(f'<g opacity="0">{anim("opacity", [(0,0),(.3,0),(.34,1),(.94,1),(.98,0)], T)}<circle cx="{px:.1f}" cy="{py:.1f}" r="4" fill="{PK}"/>'
                f'<text x="{px-10:.1f}" y="{py-12:.1f}" text-anchor="end" style="font:800 15px {MONO};fill:{PK}">{wk[-1]} ↗</text></g>')
    return hud(W, H, "TELEMETRY", f"LIVE · SYNCED {d['synced']}", "\n".join(body), "\n".join(defs))


# ---------- 4. why hire me ----------
def why():
    W, H, T = 1000, 230, 6
    mods = [("01", "Ships end to end", "Idea to working product: model, API, UI and Docker deploy, done solo.", CY),
            ("02", "Privacy-first AI", "RAG and LLM agents that run fully offline. Your data never leaves.", VI),
            ("03", "Hardware to cloud", "ESP32 sensor firmware, YOLO vision pipelines and multi-step LLM agents.", PK)]
    body = []
    for i, (n, t, b, col) in enumerate(mods):
        x = 30 + i * 318
        body.append(f'<rect x="{x}" y="52" width="300" height="156" rx="12" fill="{PANEL}" stroke="{col}" stroke-opacity=".3">{anim("stroke-opacity", [(0,.3),(i/3,.3),(i/3+.06,1),(i/3+.25,.3),(1,.3)], T)}</rect>')
        body.append(f'<text x="{x+284}" y="118" text-anchor="end" style="font:800 60px {SANS};fill:none;stroke:{col};stroke-width:1.2" opacity=".28">{n}</text>')
        body.append(f'<text x="{x+20}" y="80" style="font:600 10.5px {MONO};fill:{col};letter-spacing:2px">MODULE_{n}</text>')
        body.append(f'<text x="{x+20}" y="112" style="font:800 21px {SANS};fill:{TXT}">{E(t)}</text>')
        for k, l in enumerate(wrap(b, 36)):
            body.append(f'<text x="{x+20}" y="{150+k*21}" style="font:400 14.5px {SANS};fill:{SOFT}">{E(l)}</text>')
    return hud(W, H, "WHY_HIRE_ME", "3 MODULES LOADED", "\n".join(body))


# ---------- 5. flagship holo cards ----------
CARDS = [
 ("cognios", "CogniOS", "Local-first AI desktop workspace",
  "AI assistants live in a browser tab. They can't touch your local files or tools, and your data leaves the machine.",
  "A Tauri + TypeScript desktop workspace on a Python agent runtime, with tool connectors, TOTP-secured auth and an action flow you can follow.",
  ["Python", "Tauri", "TypeScript", "Rust", "SQLite"], ["Sign in with TOTP", "Describe a task", "Agent plans the steps", "Connectors take action", "Results in workspace"]),
 ("rag", "Offline RAG File Search", "Chat with private documents, zero cloud",
  "Private PDFs can't go into cloud chatbots, and searching hundreds of pages by hand takes hours.",
  "A fully offline pipeline: PyMuPDF ingestion, sentence-transformer embeddings, FAISS search and a local GGUF model via llama.cpp, served in Streamlit.",
  ["Python", "FAISS", "llama.cpp", "LangChain", "Streamlit"], ["Ingest PDF / DOCX", "Chunk and embed", "Index in FAISS", "Retrieve top-k", "Local LLM answers"]),
 ("jira", "Jira AI Agent", "Plain English in, approved Jira actions out",
  "Jira work takes dozens of clicks, and teams keep filing duplicate tickets.",
  "A Groq Llama 3.3 70B agent that checks ChromaDB for similar tickets, plans the actions, and runs them on Jira only after a human approves.",
  ["Groq Llama 3.3", "ChromaDB", "Jira API", "Streamlit"], ["Plain-English request", "LLM plans actions", "Duplicate check", "Human approves", "Jira API executes"]),
 ("veridex", "Veridex", "Fact extraction with page-level evidence",
  "Checking facts across many PDFs is slow, and LLM answers without sources can't be trusted.",
  "A pipeline that parses and chunks documents, extracts facts with an LLM, matches entities across files and cites the exact page for every claim.",
  ["FastAPI", "Groq", "Pydantic", "FAISS", "SQLAlchemy", "Docker"], ["Upload PDFs", "Parse and chunk", "LLM fact extraction", "Entity matching", "Page-level evidence"]),
]

def card(i, c):
    key, title, tag, prob, built, chips, steps = c
    W, H, T = 1000, 360, 5
    acc = [CY, VI, PK, GR][i]
    body = [f'<ellipse cx="140" cy="60" rx="200" ry="90" fill="{acc}" opacity=".12" filter="url(#blur)"/>']
    body.append(f'<text x="30" y="92" style="font:800 34px {SANS};fill:url(#gt)">{E(title)}</text>')
    body.append(f'<text x="32" y="120" style="font:500 15px {SANS};fill:{SOFT}">{E(tag)}</text>')
    body.append(f'<text x="32" y="158" style="font:700 10.5px {MONO};fill:{PK};letter-spacing:2.5px">PROBLEM</text>')
    for k, l in enumerate(wrap(prob, 64)[:2]):
        body.append(f'<text x="32" y="{180+k*21}" style="font:400 15px {SANS};fill:{TXT}">{E(l)}</text>')
    body.append(f'<text x="32" y="232" style="font:700 10.5px {MONO};fill:{CY};letter-spacing:2.5px">WHAT I BUILT</text>')
    for k, l in enumerate(wrap(built, 66)[:3]):
        body.append(f'<text x="32" y="{254+k*21}" style="font:400 15px {SANS};fill:{TXT}">{E(l)}</text>')
    x = 32
    for ch in chips:
        w = len(ch) * 7.4 + 22
        body.append(f'<rect x="{x:.0f}" y="314" width="{w:.0f}" height="26" rx="13" fill="{PANEL}" stroke="{acc}" stroke-opacity=".55"/><text x="{x + w/2:.0f}" y="331" text-anchor="middle" style="font:600 11.5px {MONO};fill:{TXT}">{E(ch)}</text>')
        x += w + 8
    # vertical pipeline
    rx, y0, gap = 640, 72, 56
    body.append(f'<rect x="604" y="50" width="368" height="292" rx="12" fill="{PANEL}" opacity=".7" stroke="{LINE}"/>')
    body.append(f'<line x1="{rx-14}" y1="{y0+17}" x2="{rx-14}" y2="{y0+17+gap*4}" stroke="{LINE}" stroke-width="2"/>')
    body.append(f'<line x1="{rx-14}" y1="{y0+17}" x2="{rx-14}" y2="{y0+17+gap*4}" stroke="{acc}" stroke-width="2" stroke-dasharray="6 6"><animate attributeName="stroke-dashoffset" values="24;0" dur=".8s" repeatCount="indefinite"/></line>')
    for k, s in enumerate(steps):
        yy = y0 + k * gap
        f = k / 4 * .8
        body.append(f'<rect x="{rx}" y="{yy}" width="310" height="34" rx="8" fill="{BG}" stroke="{acc}" stroke-opacity=".25">{anim("stroke-opacity", [(0,.25),(f,.25),(f+.03,1),(f+.18,.25),(1,.25)], T)}</rect>')
        body.append(f'<circle cx="{rx-14}" cy="{yy+17}" r="5" fill="{BG}" stroke="{acc}" stroke-width="2"/>')
        body.append(f'<text x="{rx+14}" y="{yy+22}" style="font:700 11px {MONO};fill:{acc}">0{k+1}</text><text x="{rx+44}" y="{yy+22}" style="font:500 14px {SANS};fill:{TXT}">{E(s)}</text>')
    body.append(f'<circle r="5" fill="#fff" filter="url(#glow)"><animateMotion path="M{rx-14},{y0+17} L{rx-14},{y0+17+gap*4}" keyPoints="0;1;1" keyTimes="0;.8;1" calcMode="linear" dur="{T}s" repeatCount="indefinite"/></circle>')
    return hud(W, H, f"FLAGSHIP_0{i+1}", "SHIPPED · PUBLIC REPO", "\n".join(body))


# ---------- 6. neural skill map ----------
def neural():
    W, H, T = 1000, 440, 4
    core = (500, 236)
    hubs = [("LLM AGENTS + RAG", (318, 130), ["LangChain", "Groq · Gemini", "FAISS · Chroma", "llama.cpp"], CY),
            ("COMPUTER VISION", (682, 130), ["YOLOv8", "OpenCV", "supervision", "Real-ESRGAN"], VI),
            ("ML + DEEP LEARNING", (318, 342), ["PyTorch", "scikit-learn", "TensorFlow", "SHAP · XAI"], PK),
            ("FULL STACK + IoT", (682, 342), ["FastAPI", "React · Next.js", "Docker", "ESP32 · Arduino"], GR)]
    body = []
    body.append(f'<circle cx="{core[0]}" cy="{core[1]}" r="96" fill="none" stroke="{LINE}" stroke-dasharray="2 7"><animateTransform attributeName="transform" type="rotate" from="0 {core[0]} {core[1]}" to="360 {core[0]} {core[1]}" dur="40s" repeatCount="indefinite"/></circle>')
    body.append(f'<ellipse cx="{core[0]}" cy="{core[1]}" rx="160" ry="120" fill="{VI}" opacity=".14" filter="url(#blur)"/>')
    for h, (name, (hx, hy), leaves, col) in enumerate(hubs):
        p = f"M{core[0]},{core[1]} L{hx},{hy}"
        body.append(f'<path d="{p}" stroke="{col}" stroke-opacity=".5" stroke-width="1.6" stroke-dasharray="5 6" fill="none"><animate attributeName="stroke-dashoffset" values="22;0" dur="1s" repeatCount="indefinite"/></path>')
        body.append(f'<circle r="4" fill="{col}" filter="url(#glow)"><animateMotion path="{p}" keyPoints="0;1;1" keyTimes="0;.4;1" calcMode="linear" dur="{T}s" begin="{h*.25}s" repeatCount="indefinite"/></circle>')
        left = hx < core[0]
        lx = 112 if left else 888
        for k, lf in enumerate(leaves):
            ly = hy + (k - 1.5) * 38
            ex = lx + (68 if left else -68)
            sx = hx - 88 if left else hx + 88
            q = f"M{sx},{hy} C{(sx+ex)/2:.0f},{hy} {(sx+ex)/2:.0f},{ly:.0f} {ex},{ly:.0f}"
            body.append(f'<path d="{q}" stroke="{col}" stroke-opacity=".28" stroke-width="1.2" fill="none"/>')
            body.append(f'<circle r="2.6" fill="{col}"><animateMotion path="{q}" keyPoints="0;0;1;1" keyTimes="0;.4;.75;1" calcMode="linear" dur="{T}s" begin="{h*.25}s" repeatCount="indefinite"/></circle>')
            body.append(f'<rect x="{lx-68}" y="{ly-14:.0f}" width="136" height="28" rx="14" fill="{PANEL}" stroke="{col}" stroke-opacity=".5"/><text x="{lx}" y="{ly+5:.0f}" text-anchor="middle" style="font:600 12px {MONO};fill:{TXT}">{E(lf)}</text>')
        body.append(f'<rect x="{hx-88}" y="{hy-20}" width="176" height="40" rx="10" fill="{BG}" stroke="{col}" stroke-width="1.6" filter="url(#glow)"/><text x="{hx}" y="{hy+5}" text-anchor="middle" style="font:700 12px {MONO};fill:{col};letter-spacing:1px">{E(name)}</text>')
    body.append(f'<circle cx="{core[0]}" cy="{core[1]}" r="44" fill="none" stroke="{CY}" stroke-width="2"><animate attributeName="r" values="44;80" dur="2.2s" repeatCount="indefinite"/><animate attributeName="opacity" values=".8;0" dur="2.2s" repeatCount="indefinite"/></circle>')
    body.append(f'<circle cx="{core[0]}" cy="{core[1]}" r="44" fill="url(#gt)"/><text x="{core[0]}" y="{core[1]+7}" text-anchor="middle" style="font:800 20px {SANS};fill:{BG};letter-spacing:2px">YASH</text>')
    return hud(W, H, "NEURAL_STACK", "4 DOMAINS · 20 TOOLS", "\n".join(body))


# ---------- 7. journey ----------
def journey():
    W, H, T = 1000, 250, 7
    nodes = [("B.Tech CSE", "AI and ML specialisation"), ("CS50 AI", "Search, games, logic, learning"),
             ("ML + vision", "Fake news, ECG XAI, traffic AI"), ("LLM agents + RAG", "Jira, Calendar, MailMind, RAG"),
             ("Flagship systems", "CogniOS and Veridex"), ("NEXT: your team", "AI/ML or Software Engineer")]
    n, xs, xe, y = len(nodes), 100, 900, 104
    step = (xe - xs) / (n - 1)
    body = [f'<line x1="{xs}" y1="{y}" x2="{xe}" y2="{y}" stroke="{LINE}" stroke-width="4" stroke-linecap="round"/>',
            f'<line x1="{xs}" y1="{y}" x2="{xs}" y2="{y}" stroke="url(#gt)" stroke-width="4" stroke-linecap="round" filter="url(#glow)">{anim("x2", [(0,xs),(.85,xe),(1,xe)], T)}</line>']
    for i, (t, s) in enumerate(nodes):
        x = xs + i * step
        last = i == n - 1
        col = GR if last else [CY, VI][i % 2]
        tt = i / (n - 1) * .85
        body.append(f'<circle cx="{x:.0f}" cy="{y}" r="13" fill="{BG}" stroke="{col}" stroke-width="3"/>')
        body.append(f'<circle cx="{x:.0f}" cy="{y}" r="6" fill="{col}">{anim("opacity", [(0,.2),(tt,.2),(tt+.02,1),(1,1)], T)}</circle>')
        body.append(f'<circle cx="{x:.0f}" cy="{y}" r="13" fill="none" stroke="{col}" opacity="0">{anim("r", [(0,13),(tt,13),(tt+.1,30),(1,30)], T)}{anim("opacity", [(0,0),(tt,.9),(tt+.1,0),(1,0)], T)}</circle>')
        body.append(f'<text x="{x:.0f}" y="70" text-anchor="middle" style="font:700 10.5px {MONO};fill:{MUTED};letter-spacing:1.5px">STAGE_0{i+1}</text>')
        for j, l in enumerate(wrap(t, 17)):
            body.append(f'<text x="{x:.0f}" y="{150+j*19}" text-anchor="middle" style="font:700 15px {SANS};fill:{GR if last else TXT}">{E(l)}</text>')
        for j, l in enumerate(wrap(s, 19)):
            body.append(f'<text x="{x:.0f}" y="{180+j*17}" text-anchor="middle" style="font:400 12.5px {SANS};fill:{SOFT}">{E(l)}</text>')
    body.append(f'<circle r="7" fill="#fff" filter="url(#glow)"><animateMotion path="M{xs},{y} L{xe},{y}" keyPoints="0;1;1" keyTimes="0;.85;1" calcMode="linear" dur="{T}s" repeatCount="indefinite"/></circle>')
    return hud(W, H, "LEARNING_PATH", "STAGE 06 PENDING", "\n".join(body))


# ---------- 8. call to action ----------
def cta():
    W, H = 1000, 250
    body = [f'<ellipse cx="260" cy="120" rx="200" ry="90" fill="{VI}" opacity=".3" filter="url(#blur)"><animate attributeName="cx" values="260;460;260" dur="10s" repeatCount="indefinite"/></ellipse>',
            f'<ellipse cx="740" cy="140" rx="200" ry="90" fill="{CY}" opacity=".25" filter="url(#blur)"><animate attributeName="cx" values="740;540;740" dur="10s" repeatCount="indefinite"/></ellipse>',
            f'<text x="500" y="104" text-anchor="middle" style="font:800 34px {SANS};fill:url(#gt)">Looking for an engineer who ships AI systems?</text>',
            f'<text x="500" y="140" text-anchor="middle" style="font:500 17px {SANS};fill:{SOFT}">Let\'s build something real together.</text>',
            f'<g><rect x="380" y="164" width="240" height="44" rx="22" fill="{BG}" stroke="url(#holo)" stroke-width="2"/>'
            f'<rect x="380" y="164" width="240" height="44" rx="22" fill="none" stroke="{CY}" stroke-width="2" opacity="0" filter="url(#glow)">{anim("opacity", [(0,0),(.5,.9),(1,0)], 2.2)}</rect>'
            f'<text x="500" y="192" text-anchor="middle" style="font:700 15px {MONO};fill:{TXT}"><tspan style="fill:{GR}">❯</tspan> hire --now</text>'
            f'<rect x="560" y="177" width="9" height="18" fill="{CY}">{blink()}</rect></g>']
    return hud(W, H, "NEXT_STEP", "AWAITING INPUT", "\n".join(body))


if __name__ == "__main__":
    d = fetch()
    files = {"hero": hero(d), "terminal": terminal(d), "stats": stats(d), "why": why(), "neural": neural(),
             "journey": journey(), "cta": cta()}
    for i, c in enumerate(CARDS):
        files["card-" + c[0]] = card(i, c)
    for name, svg in files.items():
        with open(os.path.join(OUT, name + ".svg"), "w", encoding="utf-8", newline="\n") as f:
            f.write(svg)
    print("built", len(files), "svgs", d["synced"], d["contributions"], d["commits"])
