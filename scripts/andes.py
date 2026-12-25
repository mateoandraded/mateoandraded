"""Draws assets/andes.svg: one year of GitHub contributions as a mountain range."""
import json, os, sys, urllib.request
from collections import Counter
from datetime import date

LOGIN = os.environ.get("GH_LOGIN", "mateoandraded")
OUT = sys.argv[1] if len(sys.argv) > 1 else "assets/andes.svg"
QUERY = """query($login:String!){user(login:$login){
  contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount weekday}}}}
  repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){totalCount nodes{languages(first:10){nodes{name color}}}}}}"""


def fetch():
    body = json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode()
    headers = {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "profile-stats"}
    with urllib.request.urlopen(urllib.request.Request("https://api.github.com/graphql", body, headers), timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        sys.exit(str(data["errors"]))
    return data["data"]["user"]


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def css(c, shade=1.0):
    return "#%02x%02x%02x" % tuple(min(255, round(v * shade)) for v in c)


GRASS, EARTH, ROCK, SNOW = (112, 134, 72), (124, 104, 78), (92, 92, 104), (250, 252, 255)


def rock(t):
    return mix(GRASS, EARTH, t * 2) if t < .5 else mix(EARTH, ROCK, t * 2 - 1)


def draw(user):
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = [w["contributionDays"] for w in cal["weeks"]]
    days = [d for w in weeks for d in w]
    top = max(1, max(d["contributionCount"] for d in days))
    months = Counter()
    for d in days:
        months[d["date"][:7]] += d["contributionCount"]
    best = date.fromisoformat(months.most_common(1)[0][0] + "-01").strftime("%B")
    active = sum(d["contributionCount"] > 0 for d in days)
    langs, colors = Counter(), {}
    for repo in user["repositories"]["nodes"]:
        for lang in repo["languages"]["nodes"]:
            if lang["name"] in ("HTML", "CSS"):
                continue
            langs[lang["name"]] += 1
            colors[lang["name"]] = lang["color"] or "#cccccc"

    W, H, ax, ay, bx, by = 1720, 1000, 25.5, 6.2, -21, 12.5
    ox, oy = 236, 402
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img">',
         f'<title>{cal["totalContributions"]} contributions in the last year</title><style>'
         'text{fill:#fff;font-family:"Source Serif 4","Source Serif Pro",Georgia,"Times New Roman",serif}'
         '.n{font-size:74px}.s{font-size:27px;opacity:.92}.m{font-size:22px;opacity:.85}'
         '.c{transform-box:fill-box;transform-origin:50% 100%;animation:rise 1s cubic-bezier(.2,.9,.3,1) backwards}'
         '@keyframes rise{from{transform:scaleY(.3)}}.k{animation:drift 60s linear infinite alternate}'
         '@keyframes drift{to{transform:translateX(160px)}}'
         '@media (prefers-reduced-motion:reduce){.c,.k{animation:none}}</style>'
         '<defs><linearGradient id="sky" x2="0" y2="1"><stop stop-color="#2f63bd"/><stop offset=".62" stop-color="#86b2e4"/>'
         '<stop offset="1" stop-color="#c9dcf0"/></linearGradient><filter id="b" x="-30%" y="-80%" width="160%" height="260%">'
         f'<feGaussianBlur stdDeviation="20"/></filter><clipPath id="r"><rect width="{W}" height="{H}" rx="44"/></clipPath></defs>'
         f'<g clip-path="url(#r)"><rect width="{W}" height="{H}" fill="url(#sky)"/>'
         '<g class="k" fill="#fff" opacity=".5" filter="url(#b)"><ellipse cx="180" cy="390" rx="230" ry="26"/>'
         '<ellipse cx="1180" cy="300" rx="300" ry="22"/><ellipse cx="1560" cy="385" rx="240" ry="30"/></g>']
    numbers = [(cal["totalContributions"], "contributions in a year"), (active, "days building"),
               (user["repositories"]["totalCount"], "public repositories"), (best, "my highest peak")]
    for i, (n, label) in enumerate(numbers):
        x = 70 + i * 410
        o.append(f'<text class="n" x="{x}" y="118">{n}</text><text class="s" x="{x}" y="160">{label}</text>')

    def pt(i, j, h=0):
        return ox + i * ax + j * bx, oy + i * ay + j * by - h

    def poly(points, fill):
        return '<polygon points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in points) + f'" fill="{fill}"/>'

    seen = None
    for i, week in enumerate(weeks):
        for d in week:
            j, n = d["weekday"], d["contributionCount"]
            t = (n / top) ** .6 if n else 0
            h = 9 + t * 215
            g = .95
            A, B, C, D = (pt(i, j), pt(i + g, j), pt(i + g, j + g), pt(i, j + g))
            up = lambda p, z: (p[0], p[1] - z)
            c = rock(t)
            o.append(f'<g class="c" style="animation-delay:{i * .018:.2f}s">')
            o.append(poly([up(D, h), up(C, h), C, D], css(c, .86)) + poly([up(B, h), up(C, h), C, B], css(c, .62)))
            cap = c
            if t > .42:
                cap, s = SNOW, h * (.16 + .3 * t)
                o.append(poly([up(D, h), up(C, h), up(C, h - s * .7), up(D, h - s)], css(SNOW, .93))
                         + poly([up(B, h), up(C, h), up(C, h - s * .7), up(B, h - s)], css(SNOW, .74)))
            o.append(poly([up(A, h), up(B, h), up(C, h), up(D, h)], css(cap, 1.0 if t > .42 else 1.12)) + "</g>")
        first = week[0]["date"]
        if first[:7] != seen and int(first[8:]) <= 7:
            x, y = pt(i, 7.9)
            o.append(f'<text class="m" x="{x:.0f}" y="{y + 22:.0f}" text-anchor="middle">{date.fromisoformat(first).strftime("%b")}</text>')
        seen = first[:7]

    ranked = [(k, v) for k, v in langs.most_common(6) if v * 10 >= sum(langs.values())]
    total = sum(v for _, v in ranked) or 1
    o.append(f'<rect y="872" width="{W}" height="128" fill="#16263f" opacity=".82"/>')
    x = 70
    for k, v in ranked:
        w = (W - 140) * v / total
        o.append(f'<rect x="{x:.1f}" y="900" width="{w - 6:.1f}" height="16" rx="8" fill="{colors[k]}"/>'
                 f'<text class="m" x="{x:.1f}" y="952" style="font-size:25px;opacity:1">{k}</text>'
                 f'<text class="m" x="{x:.1f}" y="980" style="font-size:20px">{v} repos</text>')
        x += w
    o.append("</g></svg>")
    return "".join(o)


if __name__ == "__main__":
    svg = draw(fetch())
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(svg)
