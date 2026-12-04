#!/usr/bin/env python3
"""Generate Celcouzz IoT-IDS Lab SVGs from real GitHub contribution data."""
import json, os, sys, urllib.request, datetime as dt, html

LOGIN = os.environ.get("USERNAME") or os.environ.get("GITHUB_REPOSITORY_OWNER") or "Celcouzz"
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = os.environ.get("OUT_DIR", "assets/generated")

QUERY = """query($login:String!){ user(login:$login){
  contributionsCollection{ contributionCalendar{ totalContributions
    weeks{ contributionDays{ date contributionCount contributionLevel } } } }
  repositories(ownerAffiliations:OWNER, isFork:false, privacy:PUBLIC){ totalCount } } }"""

LEVEL = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
PAL = ["#1e1b3a", "#4c1d95", "#6d28d9", "#8b5cf6", "#c4b5fd"]
MONO = "font-family=\"'JetBrains Mono','Fira Code',Consolas,monospace\""


def fetch():
    if os.environ.get("MOCK_FILE"):
        return json.load(open(os.environ["MOCK_FILE"]))
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"})
    data = json.load(urllib.request.urlopen(req, timeout=30))
    if "errors" in data:
        sys.exit(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]


def stats(user):
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = [[(d["date"], d["contributionCount"], LEVEL[d["contributionLevel"]]) for d in w["contributionDays"]] for w in cal["weeks"]]
    days = [d for w in weeks for d in w]
    longest = cur = 0
    for _, c, _ in days:
        cur = cur + 1 if c else 0
        longest = max(longest, cur)
    streak = 0
    rev = days[::-1]
    if rev and rev[0][1] == 0:
        rev = rev[1:]  # today not counted yet
    for _, c, _ in rev:
        if not c:
            break
        streak += 1
    peak = max(days, key=lambda d: d[1]) if days else ("-", 0, 0)
    last7 = days[-7:]
    return dict(weeks=weeks, days=days, total=cal["totalContributions"], longest=longest, streak=streak,
                peak=peak, last7=last7, week_total=sum(d[1] for d in last7),
                active=sum(1 for d in days if d[1]), repos=user["repositories"]["totalCount"],
                updated=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"))


CAT_STYLE = """
  .mc-tail{transform-box:fill-box;transform-origin:0% 100%;animation:mcwag 1.4s ease-in-out infinite}
  .mc-blink{transform-box:fill-box;transform-origin:center;animation:mcbl 5s infinite}
  .mc-breathe{transform-box:fill-box;transform-origin:50% 100%;animation:mcbr 3s ease-in-out infinite}
  .mc-peek{animation:mcpk 6s ease-in-out infinite}
  .mc-look{animation:mclk 4s ease-in-out infinite}
  .mc-swat{transform-box:fill-box;transform-origin:0% 100%;animation:mcsw .9s ease-in-out infinite}
  .mc-z{opacity:0;animation:mcz 3s ease-out infinite}
  @keyframes mcwag{0%,100%{transform:rotate(-14deg)}50%{transform:rotate(16deg)}}
  @keyframes mcbl{0%,94%,100%{transform:scaleY(1)}97%{transform:scaleY(.1)}}
  @keyframes mcbr{0%,100%{transform:scale(1)}50%{transform:scale(1.04,1.08)}}
  @keyframes mcpk{0%,15%,85%,100%{transform:translateY(22px)}30%,70%{transform:translateY(0)}}
  @keyframes mclk{0%,40%{transform:translateX(0)}50%,90%{transform:translateX(2px)}}
  @keyframes mcsw{0%,60%,100%{transform:rotate(0)}75%{transform:rotate(-40deg)}}
  @keyframes mcz{0%{opacity:0;transform:translate(0,0)}20%{opacity:1}100%{opacity:0;transform:translate(10px,-22px)}}
"""

CATS = {  # body, shade, eye
    "purple": ("#4c4580", "#5b5394", "#facc15"),
    "orange": ("#f97316", "#fdba74", "#22c55e"),
    "white": ("#e5e7eb", "#f9fafb", "#38bdf8"),
    "black": ("#18181b", "#3f3f46", "#facc15"),
    "grey": ("#6b7280", "#9ca3af", "#a3e635"),
}


def _ears(c, x1, x2, y, k=1):
    b = CATS[c][0]
    return (f'<path d="M{x1-7*k},{y} L{x1-5*k},{y-12*k} L{x1+3*k},{y-3*k} Z" fill="{b}"/>'
            f'<path d="M{x2+7*k},{y} L{x2+5*k},{y-12*k} L{x2-3*k},{y-3*k} Z" fill="{b}"/>'
            f'<path d="M{x1-5*k},{y-2*k} L{x1-4.5*k},{y-8*k} L{x1},{y-3*k} Z" fill="#f9a8d4"/>'
            f'<path d="M{x2+5*k},{y-2*k} L{x2+4.5*k},{y-8*k} L{x2},{y-3*k} Z" fill="#f9a8d4"/>')


def mini_cat(x, y, color="orange", pose="sit", k=1.0):
    """Small animated cat. (x, y) = bottom-centre."""
    b, sh, eye = CATS[color]
    t = f'<g transform="translate({x},{y}) scale({k})">'
    if pose == "sit":
        t += (f'<path class="mc-tail" d="M10,-2 C24,-2 26,-18 18,-24" fill="none" stroke="{b}" stroke-width="4" stroke-linecap="round"/>'
              f'<ellipse cx="0" cy="-11" rx="11" ry="11" fill="{b}"/><ellipse cx="0" cy="-7" rx="6" ry="6" fill="{sh}"/>'
              + _ears(color, -5, 5, -26) +
              f'<circle cx="0" cy="-27" r="9" fill="{b}"/>'
              f'<g class="mc-blink"><circle cx="-3.5" cy="-28" r="1.8" fill="{eye}"/><circle cx="3.5" cy="-28" r="1.8" fill="{eye}"/>'
              f'<circle cx="-3.3" cy="-28" r=".8" fill="#111"/><circle cx="3.7" cy="-28" r=".8" fill="#111"/></g>'
              f'<path d="M-1,-24.5 h2 l-1,1.2z" fill="#f9a8d4"/>'
              f'<ellipse cx="-4" cy="0" rx="3.5" ry="2" fill="{sh}"/><ellipse cx="4" cy="0" rx="3.5" ry="2" fill="{sh}"/>')
    elif pose == "loaf":
        t += (f'<g class="mc-breathe"><path d="M14,-2 C22,-2 22,-10 16,-10" fill="none" stroke="{b}" stroke-width="4" stroke-linecap="round"/>'
              f'<ellipse cx="2" cy="-8" rx="15" ry="8" fill="{b}"/>'
              + _ears(color, -12, -4, -15, .8) +
              f'<circle cx="-8" cy="-11" r="7" fill="{b}"/>'
              f'<path d="M-12,-11 q1.5,1.5 3,0 M-7,-11 q1.5,1.5 3,0" fill="none" stroke="{sh}" stroke-width="1" stroke-linecap="round"/></g>'
              f'<text class="mc-z" x="-6" y="-20" font-family="monospace" font-size="8" font-weight="700" fill="#c4b5fd">z</text>')
    elif pose == "back":
        t += (f'<path class="mc-tail" d="M6,-1 C20,0 22,-6 16,-12" fill="none" stroke="{b}" stroke-width="3.5" stroke-linecap="round"/>'
              f'<ellipse cx="0" cy="-10" rx="10" ry="10" fill="{b}"/>'
              + _ears(color, -4, 4, -24, .9) +
              f'<circle cx="0" cy="-24" r="8" fill="{b}"/>')
    elif pose == "peek":
        t += (f'<g class="mc-peek">'
              + _ears(color, -6, 6, -16) +
              f'<ellipse cx="0" cy="-8" rx="13" ry="11" fill="{b}"/>'
              f'<g class="mc-look"><g class="mc-blink"><ellipse cx="-4.5" cy="-10" rx="2.6" ry="3" fill="{eye}"/><ellipse cx="4.5" cy="-10" rx="2.6" ry="3" fill="{eye}"/>'
              f'<ellipse cx="-4.2" cy="-10" rx="1" ry="2.2" fill="#111"/><ellipse cx="4.8" cy="-10" rx="1" ry="2.2" fill="#111"/></g></g>'
              f'<path d="M-1,-5.5 h2 l-1,1.2z" fill="#f9a8d4"/>'
              f'<ellipse cx="-9" cy="2" rx="4.5" ry="3" fill="{sh}"/><ellipse cx="9" cy="2" rx="4.5" ry="3" fill="{sh}"/></g>')
    elif pose == "swat":
        t += (f'<path class="mc-tail" d="M10,-2 C24,-2 26,-18 18,-24" fill="none" stroke="{b}" stroke-width="4" stroke-linecap="round"/>'
              f'<ellipse cx="0" cy="-11" rx="11" ry="11" fill="{b}"/>'
              + _ears(color, -5, 5, -26) +
              f'<circle cx="0" cy="-27" r="9" fill="{b}"/>'
              f'<path d="M-6,-28 l4,1.5 M6,-28 l-4,1.5" stroke="{eye}" stroke-width="1.6" stroke-linecap="round"/>'
              f'<path d="M-2,-23 q2,-2 4,0" fill="none" stroke="#f9a8d4" stroke-width="1"/>'
              f'<g class="mc-swat"><path d="M-8,-12 L-20,-22" stroke="{b}" stroke-width="5" stroke-linecap="round"/><circle cx="-20" cy="-22" r="3" fill="{sh}"/></g>'
              f'<ellipse cx="4" cy="0" rx="3.5" ry="2" fill="{sh}"/>')
    return t + "</g>"


def batik_corners(W, H, size=170):
    """Kawung batik motif fading out from each corner, plus gold corner ornaments."""
    g = ['<defs>'
         '<pattern id="kawung" width="26" height="26" patternUnits="userSpaceOnUse">'
         '<g fill="#6d28d9" stroke="#c4b5fd" stroke-width=".7">'
         '<ellipse cx="13" cy="6" rx="3.6" ry="6"/><ellipse cx="13" cy="20" rx="3.6" ry="6"/>'
         '<ellipse cx="6" cy="13" rx="6" ry="3.6"/><ellipse cx="20" cy="13" rx="6" ry="3.6"/></g>'
         '<circle cx="13" cy="13" r="1.6" fill="#facc15"/>'
         '<circle cx="0" cy="0" r="1.2" fill="#a78bfa"/><circle cx="26" cy="0" r="1.2" fill="#a78bfa"/>'
         '<circle cx="0" cy="26" r="1.2" fill="#a78bfa"/><circle cx="26" cy="26" r="1.2" fill="#a78bfa"/></pattern>']
    corners = [(0, 0, "0%", "0%"), (W, 0, "100%", "0%"), (0, H, "0%", "100%"), (W, H, "100%", "100%")]
    for i, (_, _, fx, fy) in enumerate(corners):
        g.append(f'<radialGradient id="bf{i}" cx="{fx}" cy="{fy}" r="100%" fx="{fx}" fy="{fy}">'
                 '<stop offset="0" stop-color="#fff" stop-opacity=".6"/><stop offset=".5" stop-color="#fff" stop-opacity=".2"/>'
                 '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
                 f'<mask id="bm{i}"><rect x="0" y="0" width="{size}" height="{size}" fill="url(#bf{i})"/></mask>')
    g.append(f'<clipPath id="bclip"><rect x="1" y="1" width="{W-2}" height="{H-2}" rx="14"/></clipPath></defs>')
    g.append('<g clip-path="url(#bclip)" class="batik">')
    for i, (cx, cy, _, _) in enumerate(corners):
        x = cx - (size if cx else 0)
        y = cy - (size if cy else 0)
        g.append(f'<g transform="translate({x},{y})"><rect width="{size}" height="{size}" fill="url(#kawung)" mask="url(#bm{i})"/></g>')
    g.append('</g>')
    # gold corner brackets with small diamond (tumpal-like accent)
    L = 22
    for cx, cy in [(5, 5), (W-5, 5), (5, H-5), (W-5, H-5)]:
        dx = L if cx < W/2 else -L
        dy = L if cy < H/2 else -L
        g.append(f'<path d="M{cx},{cy+dy} L{cx},{cy} L{cx+dx},{cy}" fill="none" stroke="#facc15" stroke-width="1.6" stroke-opacity=".7"/>'
                 f'<path d="M{cx},{cy-4} l4,4 l-4,4 l-4,-4z" fill="#facc15" fill-opacity=".55"/>')
    return "\n".join(g)


def network_svg(s):
    W, H = 900, 380
    ox, oy, step = 26, 74, 10
    gx, gy = 655, 182          # gateway
    fw = 600                   # firewall x
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
         """<style>
  .blink{animation:blink 1s steps(2) infinite}
  .pulse{transform-box:fill-box;transform-origin:center;animation:pulse 2.4s ease-in-out infinite}
  .ring{transform-box:fill-box;transform-origin:center;animation:ring 2.4s ease-out infinite}
  .log{opacity:0;animation:log 14s linear infinite}
  .hit{opacity:0;animation:hit 1.2s ease-out infinite}
  .scan{animation:scan 6s linear infinite}
  @keyframes blink{0%{opacity:1}50%{opacity:0}}
  @keyframes pulse{0%,100%{transform:scale(1)}50%{transform:scale(1.6)}}
  @keyframes ring{0%{transform:scale(.6);opacity:.9}100%{transform:scale(2.2);opacity:0}}
  @keyframes log{0%{opacity:0}3%{opacity:1}92%{opacity:1}100%{opacity:0}}
  @keyframes hit{0%{opacity:1}100%{opacity:0}}
  @keyframes scan{0%{transform:translateX(0)}100%{transform:translateX(540px)}}
"""+CAT_STYLE+"""</style>""",
         '<defs><pattern id="g" width="20" height="20" patternUnits="userSpaceOnUse"><path d="M20 0H0V20" fill="none" stroke="#7c3aed" stroke-opacity=".07"/></pattern>'
         '<linearGradient id="scan" x1="0" x2="1"><stop offset="0" stop-color="#a78bfa" stop-opacity="0"/><stop offset="1" stop-color="#a78bfa" stop-opacity=".35"/></linearGradient>'
         '<linearGradient id="fw" y1="0" y2="1"><stop offset="0" stop-color="#ef4444" stop-opacity="0"/><stop offset=".5" stop-color="#f87171"/><stop offset="1" stop-color="#ef4444" stop-opacity="0"/></linearGradient></defs>',
         f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="#0b0a16" stroke="#7c3aed" stroke-opacity=".5"/>',
         f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="14" fill="url(#g)"/>',
         batik_corners(W, H),
         # title bar
         '<circle cx="22" cy="20" r="5" fill="#ef4444"/><circle cx="38" cy="20" r="5" fill="#f59e0b"/><circle cx="54" cy="20" r="5" fill="#22c55e"/>',
         f'<text x="72" y="24" {MONO} font-size="12" fill="#a78bfa">celcouzz-ids@malang:~$ <tspan fill="#e9d5ff">./monitor --mesh github.com/{html.escape(LOGIN)}</tspan><tspan class="blink" fill="#e9d5ff">▋</tspan></text>',
         f'<text x="{W-20}" y="24" {MONO} font-size="10" fill="#6b7280" text-anchor="end">LIVE · {s["updated"]}</text>',
         f'<line x1="0" y1="38" x2="{W}" y2="38" stroke="#7c3aed" stroke-opacity=".35"/>',
         f'<text x="{ox}" y="60" {MONO} font-size="11" fill="#c4b5fd">▸ IoT SENSOR MESH <tspan fill="#6b7280">· 1 node = 1 day · glow = commits</tspan></text>']
    # nodes
    for wi, week in enumerate(s["weeks"]):
        for di, (date, c, lv) in enumerate(week):
            x, y = ox + wi * step + 4, oy + di * step + 4
            cls = ' class="pulse"' if lv == 4 else ""
            o.append(f'<circle{cls} cx="{x}" cy="{y}" r="{3.2 if lv else 2.2}" fill="{PAL[lv]}"><title>{date}: {c}</title></circle>')
    cw = len(s["weeks"]) * step
    o.append(f'<rect class="scan" x="{ox-20}" y="{oy-2}" width="20" height="{7*step+2}" fill="url(#scan)"/>')
    # legitimate packets from busiest/recent nodes to gateway
    picks = []
    for wi, week in enumerate(s["weeks"]):
        for di, (date, c, lv) in enumerate(week):
            if c:
                picks.append((c, wi, di))
    picks.sort(reverse=True)
    picks = picks[:14]
    for i, (c, wi, di) in enumerate(picks):
        x, y = ox + wi * step + 4, oy + di * step + 4
        path = f"M{x},{y} Q{(x+gx)/2},{min(y,gy)-60} {gx},{gy}"
        o.append(f'<path d="{path}" fill="none" stroke="#8b5cf6" stroke-opacity=".12"/>')
        o.append(f'<circle r="2.6" fill="#e9d5ff"><animateMotion dur="{2.2 + (i % 4) * .4:.1f}s" begin="{i*0.35:.2f}s" repeatCount="indefinite" path="{path}"/></circle>')
    if not picks:
        o.append(f'<text x="{ox}" y="{oy+90}" {MONO} font-size="10" fill="#6b7280">mesh idle — no packets yet</text>')
    # attacker zone
    ay = 250
    o.append(f'<text x="{ox}" y="{ay-14}" {MONO} font-size="11" fill="#f87171">▸ UNTRUSTED NET <tspan fill="#6b7280">· 203.0.113.0/24</tspan></text>')
    o.append(f'<rect x="{ox}" y="{ay-2}" width="150" height="86" rx="8" fill="#ef4444" fill-opacity=".06" stroke="#ef4444" stroke-opacity=".4" stroke-dasharray="4 3"/>')
    bots = [(ox + 22 + (i % 4) * 34, ay + 18 + (i // 4) * 26) for i in range(8)]
    for bx, by in bots:
        o.append(f'<rect x="{bx-7}" y="{by-6}" width="14" height="12" rx="2" fill="#7f1d1d" stroke="#f87171"/><rect x="{bx-3}" y="{by-2}" width="6" height="2" fill="#fca5a5"/>')
    for i, (bx, by) in enumerate(bots * 2):
        ty = 150 + (i * 23) % 150
        path = f"M{bx},{by} C{bx+180},{by} {fw-120},{ty} {fw-4},{ty}"
        d = 1.1 + (i % 3) * .25
        o.append(f'<circle r="2.4" fill="#f87171"><animateMotion dur="{d:.2f}s" begin="{i*0.17:.2f}s" repeatCount="indefinite" path="{path}"/></circle>')
    # firewall
    o.append(f'<rect x="{fw-3}" y="50" width="6" height="320" fill="url(#fw)"/>')
    for i, yy in enumerate(range(160, 300, 28)):
        o.append(f'<circle class="hit" style="animation-delay:{i*0.23:.2f}s" cx="{fw-4}" cy="{yy}" r="9" fill="none" stroke="#fca5a5" stroke-width="2"/>')
    o.append(f'<text x="{fw}" y="{H-14}" {MONO} font-size="10" fill="#f87171" text-anchor="middle">FIREWALL</text>')
    # gateway / IDS shield
    o.append(f'<circle class="ring" cx="{gx}" cy="{gy}" r="26" fill="none" stroke="#a78bfa"/>')
    o.append(f'<path d="M{gx},{gy-28} L{gx+22},{gy-18} L{gx+22},{gy+2} Q{gx+22},{gy+22} {gx},{gy+32} Q{gx-22},{gy+22} {gx-22},{gy+2} L{gx-22},{gy-18} Z" fill="#1e1b3a" stroke="#a78bfa" stroke-width="2"/>')
    o.append(f'<text x="{gx}" y="{gy+5}" {MONO} font-size="11" font-weight="700" fill="#e9d5ff" text-anchor="middle">IDS</text>')
    o.append(f'<text x="{gx}" y="{gy+52}" {MONO} font-size="10" fill="#a78bfa" text-anchor="middle">gateway</text>')
    o.append(mini_cat(gx, gy - 28, "grey", "sit", .9))           # guard cat on the shield
    o.append(mini_cat(fw + 40, H - 22, "orange", "swat", .9))     # swats DDoS packets
    o.append(mini_cat(ox + 168, 336, "white", "loaf", .9))        # napping next to the botnet
    o.append(f'<text x="{gx}" y="{gy-62}" {MONO} font-size="8" fill="#9ca3af" text-anchor="middle">sec-cat on duty</text>')
    # log panel
    lx, ly = 700, 58
    o.append(f'<rect x="{lx-8}" y="{ly-12}" width="{W-lx-12}" height="250" rx="8" fill="#000" fill-opacity=".35" stroke="#7c3aed" stroke-opacity=".3"/>')
    pk = s["peak"]
    lines = [("#a78bfa", "INFO", f"{len(s['days'])} nodes online"),
             ("#a78bfa", "INFO", f"{s['total']} packets / yr"),
             ("#a78bfa", "INFO", f"peak {pk[1]} @ {pk[0][5:]}"),
             ("#a78bfa", "INFO", f"{s['week_total']} packets / 7d"),
             ("#f59e0b", "WARN", "SYN flood inbound"),
             ("#f59e0b", "WARN", "rate 9.8k pkt/s"),
             ("#ef4444", "DROP", "203.0.113.0/24"),
             ("#ef4444", "DROP", "smote+rf model hit"),
             ("#22c55e", " OK ", "legit traffic pass"),
             ("#22c55e", " OK ", "mesh secure ✓")]
    for i, (col, tag, msg) in enumerate(lines):
        o.append(f'<text class="log" style="animation-delay:{i*0.9:.1f}s" x="{lx}" y="{ly + i*22}" {MONO} font-size="10.5"><tspan fill="{col}">[{tag}]</tspan><tspan fill="#d1d5db"> {html.escape(msg)}</tspan></text>')
    # stat chips
    chips = [("TOTAL", s["total"]), ("ACTIVE", f"{s['active']}d"), ("STREAK", f'{s["streak"]}d'), ("LONGEST", f'{s["longest"]}d'), ("REPOS", s["repos"])]
    cx = lx - 8
    o.append(f'<g {MONO} font-size="9">')
    for i, (k, v) in enumerate(chips):
        x = cx + (i % 2) * 92
        y = 312 + (i // 2) * 22
        if i == 4:
            x = cx
        o.append(f'<rect x="{x}" y="{y}" width="86" height="18" rx="4" fill="#1e1b3a" stroke="#7c3aed" stroke-opacity=".5"/><text x="{x+6}" y="{y+12.5}" fill="#9ca3af">{k} <tspan fill="#e9d5ff" font-weight="700">{v}</tspan></text>')
    o.append('</g></svg>')
    return "\n".join(o)


def cat_lab_svg(s):
    W, H = 900, 250
    last7 = s["last7"]
    awake = s["week_total"] > 0
    wd = "MTWTFSS"
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
         """<style>
  .tw{animation:tw 3s ease-in-out infinite}.tw2{animation-delay:1s}.tw3{animation-delay:2s}
  .tail{transform-box:fill-box;transform-origin:0% 100%;animation:wag 1.2s ease-in-out infinite}
  .pawL{animation:tap .35s ease-in-out infinite}.pawR{animation:tap .35s ease-in-out infinite reverse}
  .blinkeye{transform-box:fill-box;transform-origin:center;animation:be 4s infinite}
  .breathe{transform-box:fill-box;transform-origin:50% 100%;animation:br 3s ease-in-out infinite}
  .z{opacity:0;animation:z 3s ease-out infinite}.z2{animation-delay:1s}.z3{animation-delay:2s}
  .led{animation:led 1.6s ease-in-out infinite}
  .code{animation:code 2.4s steps(6) infinite}
  .cur{animation:cur 1s steps(2) infinite}
  @keyframes tw{0%,100%{opacity:.25}50%{opacity:1}}
  @keyframes wag{0%,100%{transform:rotate(-10deg)}50%{transform:rotate(12deg)}}
  @keyframes tap{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}
  @keyframes be{0%,92%,100%{transform:scaleY(1)}95%{transform:scaleY(.1)}}
  @keyframes br{0%,100%{transform:scale(1)}50%{transform:scale(1.03,1.07)}}
  @keyframes z{0%{opacity:0;transform:translate(0,0)}20%{opacity:1}100%{opacity:0;transform:translate(20px,-40px)}}
  @keyframes led{0%,100%{opacity:1}50%{opacity:.55}}
  @keyframes code{0%{transform:translateY(0)}100%{transform:translateY(-48px)}}
  @keyframes cur{0%{opacity:1}50%{opacity:0}}
"""+CAT_STYLE+"""</style>""",
         f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="#100e22" stroke="#7c3aed" stroke-opacity=".5"/>',
         batik_corners(W, H, 130),
         # window with night sky
         '<rect x="40" y="26" width="170" height="110" rx="6" fill="#0b0a16" stroke="#4c4580" stroke-width="3"/>',
         '<line x1="125" y1="26" x2="125" y2="136" stroke="#4c4580" stroke-width="3"/><line x1="40" y1="81" x2="210" y2="81" stroke="#4c4580" stroke-width="3"/>',
         '<circle cx="178" cy="52" r="12" fill="#fde68a"/><circle cx="184" cy="48" r="10" fill="#0b0a16"/>',
         '<circle class="tw" cx="62" cy="46" r="1.6" fill="#e9d5ff"/><circle class="tw tw2" cx="98" cy="60" r="1.4" fill="#e9d5ff"/><circle class="tw tw3" cx="150" cy="108" r="1.6" fill="#e9d5ff"/><circle class="tw tw2" cx="70" cy="114" r="1.2" fill="#e9d5ff"/>',
         '<path d="M40 136 L70 112 L95 124 L130 100 L165 120 L210 104 L210 136 Z" fill="#1e1b3a"/>',
         f'<text x="125" y="156" {MONO} font-size="10" fill="#6b7280" text-anchor="middle">Malang, ID 🌙</text>',
         mini_cat(92, 136, "white", "back", .85),
         # desk
         '<rect x="0" y="196" width="900" height="54" fill="#1a1733"/><rect x="0" y="194" width="900" height="4" fill="#4c4580"/>']
    # laptop with scrolling code
    o.append('<g transform="translate(300,104)"><rect x="0" y="0" width="150" height="92" rx="6" fill="#26223f" stroke="#6d28d9"/><rect x="8" y="8" width="134" height="76" rx="3" fill="#0b0a16"/>'
             '<clipPath id="scr"><rect x="8" y="8" width="134" height="76"/></clipPath><g clip-path="url(#scr)"><g class="code">')
    code = [("#c084fc", 40), ("#60a5fa", 70), ("#e9d5ff", 55), ("#34d399", 90), ("#c084fc", 30), ("#f472b6", 65), ("#60a5fa", 80), ("#e9d5ff", 45),
            ("#c084fc", 40), ("#60a5fa", 70), ("#e9d5ff", 55), ("#34d399", 90), ("#c084fc", 30), ("#f472b6", 65)]
    for i, (c, w) in enumerate(code):
        o.append(f'<rect x="{16 + (i % 3) * 8}" y="{16 + i*8}" width="{w}" height="3.5" rx="1.5" fill="{c}" opacity=".85"/>')
    o.append('</g></g><rect class="cur" x="16" y="74" width="5" height="6" fill="#e9d5ff"/></g>')
    o.append('<path d="M286 196 L464 196 L452 188 L298 188 Z" fill="#4c4580"/>')
    # cat
    if awake:
        o.append('<g transform="translate(470,96)">'
                 '<path class="tail" d="M78 96 C 104 92, 110 60, 92 48" fill="none" stroke="#4c4580" stroke-width="9" stroke-linecap="round"/>'
                 '<ellipse cx="54" cy="74" rx="34" ry="28" fill="#4c4580"/><ellipse cx="50" cy="82" rx="18" ry="14" fill="#5b5394"/>'
                 '<path d="M14 26 L18 0 L34 18 Z" fill="#4c4580"/><path d="M48 18 L62 -2 L66 24 Z" fill="#4c4580"/>'
                 '<path d="M19 9 L22 18 L29 19 Z" fill="#f9a8d4"/><path d="M57 9 L61 5 L62 18 Z" fill="#f9a8d4"/>'
                 '<circle cx="40" cy="38" r="26" fill="#4c4580"/>'
                 '<g class="blinkeye"><ellipse cx="30" cy="36" rx="4.5" ry="5.5" fill="#facc15"/><ellipse cx="50" cy="36" rx="4.5" ry="5.5" fill="#facc15"/><ellipse cx="29" cy="37" rx="1.8" ry="4" fill="#111"/><ellipse cx="49" cy="37" rx="1.8" ry="4" fill="#111"/></g>'
                 '<path d="M38 46 l4 0 l-2 2.5z" fill="#f9a8d4"/><path d="M40 48.5 q-4 4 -8 1 M40 48.5 q4 4 8 1" fill="none" stroke="#c4b5fd" stroke-width="1.4" stroke-linecap="round"/>'
                 '<g stroke="#c4b5fd" stroke-width="1" opacity=".7"><path d="M22 46 l-14 -2 M22 49 l-14 3 M58 46 l14 -2 M58 49 l14 3"/></g>'
                 '<path d="M20 58 q20 10 40 0" fill="none" stroke="#7c3aed" stroke-width="4" stroke-linecap="round"/><circle cx="40" cy="63" r="3" fill="#facc15"/>'
                 '<ellipse class="pawL" cx="-2" cy="96" rx="9" ry="6" fill="#5b5394"/><ellipse class="pawR" cx="18" cy="98" rx="9" ry="6" fill="#5b5394"/>'
                 '</g>')
        bubble = "coding with hooman 💻"
    else:
        o.append('<g transform="translate(470,140)" class="breathe">'
                 '<path d="M118 54 C 140 50, 140 24, 116 26" fill="none" stroke="#4c4580" stroke-width="10" stroke-linecap="round"/>'
                 '<ellipse cx="70" cy="38" rx="56" ry="22" fill="#4c4580"/>'
                 '<path d="M4 26 L10 2 L22 20 Z" fill="#4c4580"/><path d="M28 18 L40 0 L44 24 Z" fill="#4c4580"/>'
                 '<ellipse cx="26" cy="36" rx="24" ry="20" fill="#4c4580"/>'
                 '<path d="M14 34 q4 4 8 0 M28 34 q4 4 8 0" fill="none" stroke="#c4b5fd" stroke-width="2" stroke-linecap="round"/></g>'
                 f'<g {MONO} font-weight="700" fill="#c4b5fd"><text class="z" x="520" y="140" font-size="18">Z</text><text class="z z2" x="520" y="140" font-size="14">z</text><text class="z z3" x="520" y="140" font-size="11">z</text></g>')
        bubble = "no commits this week… zzz"
    # ESP32 board + LEDs
    o.append('<g transform="translate(640,120)">'
             '<rect x="0" y="0" width="92" height="56" rx="4" fill="#1e3a8a" stroke="#60a5fa"/>'
             '<rect x="26" y="12" width="40" height="30" rx="2" fill="#9ca3af"/><rect x="30" y="16" width="32" height="22" fill="#d1d5db"/>'
             f'<text x="46" y="31" {MONO} font-size="7" fill="#1f2937" text-anchor="middle">ESP32</text>'
             '<rect x="4" y="44" width="10" height="8" fill="#9ca3af"/>')
    for i in range(10):
        o.append(f'<rect x="{6 + i*9}" y="-4" width="3" height="6" fill="#d4d4d8"/><rect x="{6 + i*9}" y="54" width="3" height="6" fill="#d4d4d8"/>')
    o.append('</g>')
    # breadboard with 7 LEDs = last 7 days
    o.append('<g transform="translate(750,150)"><rect x="0" y="0" width="130" height="40" rx="4" fill="#e5e7eb" fill-opacity=".9"/>')
    for i, (date, c, lv) in enumerate(last7):
        x = 12 + i * 17
        lit = c > 0
        col = PAL[max(lv, 3)] if lit else "#374151"
        cls = ' class="led"' if lit else ""
        if lit:
            o.append(f'<circle cx="{x}" cy="-4" r="9" fill="{col}" opacity=".35"/>')
        o.append(f'<path{cls} d="M{x-5},2 L{x-5},-6 A5 5 0 0 1 {x+5},-6 L{x+5},2 Z" fill="{col}"><title>{date}: {c} commits</title></path>')
        o.append(f'<text x="{x}" y="22" {MONO} font-size="9" fill="#374151" text-anchor="middle">{wd[dt.date.fromisoformat(date).weekday()]}</text>')
    o.append('</g>')
    # wires
    o.append('<path d="M732 140 C 745 140, 745 150, 760 150" fill="none" stroke="#ef4444" stroke-width="2"/><path d="M732 160 C 742 165, 760 172, 766 160" fill="none" stroke="#22c55e" stroke-width="2"/>')
    # LCD label
    o.append(f'<g transform="translate(640,40)"><rect x="0" y="0" width="240" height="56" rx="6" fill="#14532d" stroke="#22c55e" stroke-opacity=".6"/>'
             f'<text x="12" y="23" {MONO} font-size="13" fill="#86efac">COMMITS/7D : {s["week_total"]:>3}</text>'
             f'<text x="12" y="44" {MONO} font-size="13" fill="#86efac">CAT STATUS : {"CODING" if awake else "ZZZ.."}<tspan class="cur">█</tspan></text></g>')
    # speech bubble
    o.append(f'<g transform="translate(250,40)"><rect x="0" y="0" width="200" height="34" rx="10" fill="#1e1b3a" stroke="#a78bfa" stroke-opacity=".6"/>'
             f'<path d="M150 34 L162 46 L166 34 Z" fill="#1e1b3a"/>'
             f'<text x="100" y="21" {MONO} font-size="11" fill="#e9d5ff" text-anchor="middle">{html.escape(bubble)}</text></g>')
    o.append(mini_cat(840, 40, "orange", "loaf", 1.1))     # napping on the LCD
    o.append(mini_cat(250, 196, "grey", "sit", 1.0))       # waiting next to the laptop
    o.append(mini_cat(140, H, "black", "peek", 1.1))       # peeking from under the desk
    o.append(f'<text x="{W-16}" y="{H-12}" {MONO} font-size="9" fill="#6b7280" text-anchor="end">LEDs = last 7 days of commits · auto-updated daily</text>')
    o.append('</svg>')
    return "\n".join(o)


def main():
    s = stats(fetch())
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "ids-monitor.svg"), "w", encoding="utf-8").write(network_svg(s))
    open(os.path.join(OUT, "cat-lab.svg"), "w", encoding="utf-8").write(cat_lab_svg(s))
    print(f"generated for {LOGIN}: total={s['total']} week={s['week_total']} streak={s['streak']}")


if __name__ == "__main__":
    main()
