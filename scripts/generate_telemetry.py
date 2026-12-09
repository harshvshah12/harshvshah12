#!/usr/bin/env python3
"""
Auto-updates all live Crimson & Obsidian GitHub Profile SVGs from real GitHub GraphQL/REST data.
Runs locally or via .github/workflows/update-telemetry.yml.
"""
import datetime
import json
import math
import os
import re
import urllib.request

USERNAME = os.environ.get("GITHUB_USER", "harshvshah12")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
ASSETS_DIR = os.environ.get("ASSETS_DIR", "assets")
os.makedirs(ASSETS_DIR, exist_ok=True)


def gh_graphql(query: str) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "harshvshah12-telemetry",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def gh_rest(path: str):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "harshvshah12-telemetry"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(f"https://api.github.com{path}", headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def retheme_3d_contrib():
    src = os.path.join("profile-3d-contrib", "profile-night-view.svg")
    if not os.path.exists(src):
        print("Skipping 3D retheme (source not found locally):", src)
        return
    with open(src, "r", encoding="utf-8") as f:
        svg = f.read()

    svg = svg.replace("#00000f", "#0D0E12").replace("#00a2ff", "#FF1E42").replace("rgb(255,200,55)", "rgb(255,30,66)")

    def map_rgb(m):
        r, g, b = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if b > r and b > 80:
            return f"rgb({min(255, int(b * 1.05))}, {int(r * 1.1)}, {int(g * 0.35)})"
        return m.group(0)

    svg = re.sub(r"rgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)", map_rgb, svg)
    out = os.path.join(ASSETS_DIR, "contrib-3d-crimson.svg")
    with open(out, "w", encoding="utf-8") as f:
        f.write(svg)
    print("Wrote", out)


def compute_streaks(weeks):
    days = []
    for w in weeks:
        for d in w["contributionDays"]:
            days.append((d["date"], d["contributionCount"]))
    days.sort(key=lambda x: x[0])

    longest = 0
    cur = 0
    for _, cnt in days:
        if cnt > 0:
            cur += 1
            longest = max(longest, cur)
        else:
            cur = 0

    # Current streak (allow today to be 0 if yesterday > 0)
    current = 0
    idx = len(days) - 1
    if idx >= 0 and days[idx][1] == 0:
        idx -= 1
    while idx >= 0 and days[idx][1] > 0:
        current += 1
        idx -= 1
    return current, longest


def write_activity_calendar(cc: dict):
    cal = cc["contributionCalendar"]
    weeks = cal["weeks"]
    total = cal["totalContributions"]
    commits = cc["totalCommitContributions"]
    prs = cc["totalPullRequestContributions"]
    issues = cc["totalIssueContributions"]
    reviews = cc["totalPullRequestReviewContributions"]
    act_total = max(1, commits + prs + issues + reviews)
    cur_streak, long_streak = compute_streaks(weeks)

    pct_c = round(100 * commits / act_total)
    pct_p = round(100 * prs / act_total)
    pct_i = round(100 * issues / act_total)
    pct_r = round(100 * reviews / act_total)

    level_colors = {
        "NONE": "#16181F",
        "FIRST_QUARTILE": "#450A0A",
        "SECOND_QUARTILE": "#7F1D1D",
        "THIRD_QUARTILE": "#DC2626",
        "FOURTH_QUARTILE": "#FF1E42",
    }

    parts = [f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 236" width="1120" height="236" fill="none">
  <defs>
    <filter id="redGlow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="2.5" result="blur"/>
      <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <style>
      .title {{ font-family: 'Segoe UI', -apple-system, Roboto, sans-serif; font-size: 13px; font-weight: 700; fill: #F8FAFC; }}
      .mono {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 11px; fill: #94A3B8; }}
      .accent {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 12px; font-weight: 700; fill: #FF1E42; }}
      .cell {{ animation: cellFade 0.8s ease-out both; }}
      @keyframes cellFade {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
      .pulse {{ animation: pulseNode 2.2s ease-in-out infinite; }}
      @keyframes pulseNode {{ 0%, 100% {{ r: 4; opacity: 1; }} 50% {{ r: 6; opacity: 0.65; }} }}
    </style>
  </defs>
  <rect x="4" y="4" width="1112" height="228" rx="14" fill="#0D0E12" stroke="#2A1215" stroke-width="1.5"/>
  <text x="28" y="34" class="title">{total} contributions in the last year</text>
  <text x="290" y="34" class="mono">Current Streak: </text>
  <text x="398" y="34" class="accent">{cur_streak}d</text>
  <text x="438" y="34" class="mono">Best: </text>
  <text x="476" y="34" class="accent">{long_streak}d</text>
  <text x="720" y="34" text-anchor="end" class="mono">Less</text>''']

    for idx, col in enumerate(["#16181F", "#450A0A", "#7F1D1D", "#DC2626", "#FF1E42"]):
        parts.append(f'  <rect x="{730 + idx*14}" y="24" width="10" height="10" rx="2" fill="{col}"/>')
    parts.append('  <text x="806" y="34" class="mono">More</text>')

    start_x, start_y, cell, gap = 28, 66, 12, 3
    last_month = ""
    for wi, w in enumerate(weeks):
        days = w["contributionDays"]
        if days:
            m = datetime.date.fromisoformat(days[0]["date"]).strftime("%b")
            if m != last_month and wi < len(weeks) - 1:
                parts.append(f'  <text x="{start_x + wi*(cell+gap)}" y="56" class="mono">{m}</text>')
                last_month = m
        for di, d in enumerate(days):
            lvl = d["contributionLevel"]
            fill = level_colors.get(lvl, "#16181F")
            x = start_x + wi * (cell + gap)
            y = start_y + di * (cell + gap)
            delay = round(wi * 0.015, 3)
            glow = ' filter="url(#redGlow)"' if lvl == "FOURTH_QUARTILE" else ""
            parts.append(f'  <rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2.5" fill="{fill}" class="cell" style="animation-delay:{delay}s"{glow}/>')

    parts.append('  <line x1="846" y1="48" x2="846" y2="210" stroke="#2A1215" stroke-width="1.2"/>')
    cx, cy, arm = 978, 130, 52
    parts.append('  <text x="978" y="34" text-anchor="middle" class="title">Activity Overview</text>')
    parts.append(f'  <line x1="{cx-arm}" y1="{cy}" x2="{cx+arm}" y2="{cy}" stroke="#2A1215" stroke-width="2"/>')
    parts.append(f'  <line x1="{cx}" y1="{cy-arm}" x2="{cx}" y2="{cy+arm}" stroke="#2A1215" stroke-width="2"/>')

    c_len = max(6, int(arm * (commits / act_total)))
    p_len = max(4, int(arm * (prs / act_total)))
    i_len = max(2, int(arm * (issues / act_total)))
    r_len = max(2, int(arm * (reviews / act_total)))
    pts = f"{cx-c_len},{cy} {cx},{cy-r_len} {cx+i_len},{cy} {cx},{cy+p_len}"
    parts.append(f'  <polygon points="{pts}" fill="#FF1E42" fill-opacity="0.28" stroke="#FF1E42" stroke-width="2" filter="url(#redGlow)"/>')
    parts.append(f'  <line x1="{cx}" y1="{cy}" x2="{cx-c_len}" y2="{cy}" stroke="#FF1E42" stroke-width="3" stroke-linecap="round"/>')
    parts.append(f'  <circle cx="{cx-c_len}" cy="{cy}" r="4" fill="#FF1E42" class="pulse" filter="url(#redGlow)"/>')
    parts.append(f'  <text x="{cx}" y="{cy-arm-10}" text-anchor="middle" class="mono">Reviews ({pct_r}%)</text>')
    parts.append(f'  <text x="{cx}" y="{cy+arm+18}" text-anchor="middle" class="mono">PRs ({pct_p}%)</text>')
    parts.append(f'  <text x="{cx-arm-8}" y="{cy+4}" text-anchor="end" class="accent">{pct_c}% Commits</text>')
    parts.append(f'  <text x="{cx+arm+8}" y="{cy+4}" text-anchor="start" class="mono">Issues ({pct_i}%)</text>')
    parts.append("</svg>")

    out = os.path.join(ASSETS_DIR, "crimson-activity-calendar.svg")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(parts))
    print("Wrote", out)


def write_rhythm_svg(repos: list, cc: dict):
    # Fetch commit timestamps across top 8 recently pushed repos to compute real IST hour & weekday cadence
    hours = [0] * 24
    weekdays = [0] * 7  # 0=Mon..6=Sun
    ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

    own_repos = [r for r in repos if not r.get("fork")][:10]
    for r in own_repos:
        try:
            commits = gh_rest(f"/repos/{USERNAME}/{r['name']}/commits?per_page=30")
            for c in commits:
                dt_str = c.get("commit", {}).get("author", {}).get("date")
                if dt_str:
                    dt = datetime.datetime.fromisoformat(dt_str.replace("Z", "+00:00")).astimezone(ist)
                    hours[dt.hour] += 1
                    weekdays[dt.weekday()] += 1
        except Exception:
            pass

    max_h = max(1, max(hours))
    max_w = max(1, max(weekdays))
    total_sampled = sum(hours)
    peak_hr = hours.index(max(hours)) if total_sampled else 0
    day_names = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]

    parts = [f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 260" width="1120" height="260" fill="none">
  <defs>
    <filter id="gRed" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="2.5" result="blur"/>
      <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <style>
      .t-head {{ font-family: 'Segoe UI', -apple-system, Roboto, sans-serif; font-size: 14px; font-weight: 700; fill: #F8FAFC; }}
      .t-sub {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 11px; fill: #64748B; letter-spacing: 1px; }}
      .t-lbl {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 11px; fill: #94A3B8; }}
      .t-red {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 11px; font-weight: 700; fill: #FF1E42; }}
      .bar-grow {{ transform-origin: left center; animation: growX 1.2s ease-out both; }}
      @keyframes growX {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}
      .radar-sweep {{ transform-origin: 210px 144px; animation: sweep 10s linear infinite; }}
      @keyframes sweep {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
    </style>
  </defs>
  <rect x="4" y="4" width="548" height="252" rx="14" fill="#0D0E12" stroke="#2A1215" stroke-width="1.5"/>
  <rect x="568" y="4" width="548" height="252" rx="14" fill="#0D0E12" stroke="#2A1215" stroke-width="1.5"/>

  <!-- Left: 24h IST Polar Commit Clock -->
  <text x="28" y="34" class="t-head">24-HOUR COMMIT CADENCE (IST)</text>
  <text x="526" y="34" text-anchor="end" class="t-red">PEAK {peak_hr:02d}:00 IST</text>
''']

    cx, cy = 210, 144
    for rad in (28, 56, 84):
        parts.append(f'  <circle cx="{cx}" cy="{cy}" r="{rad}" stroke="#1E1418" stroke-width="1"/>')

    # Sweeping radar line
    parts.append(f'  <line x1="{cx}" y1="{cy}" x2="{cx}" y2="{cy-86}" stroke="#FF1E42" stroke-opacity="0.35" stroke-width="1.5" class="radar-sweep"/>')

    for h in range(24):
        ang = math.radians(h * 15 - 90)
        r_inner = 22
        r_outer = 22 + (hours[h] / max_h) * 62
        x1 = cx + r_inner * math.cos(ang)
        y1 = cy + r_inner * math.sin(ang)
        x2 = cx + r_outer * math.cos(ang)
        y2 = cy + r_outer * math.sin(ang)
        col = "#FF1E42" if hours[h] >= max_h * 0.6 else ("#DC2626" if hours[h] > 0 else "#2A1215")
        w = 4 if hours[h] > 0 else 2
        parts.append(f'  <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>')

    parts.append(f'  <text x="{cx}" y="{cy-94}" text-anchor="middle" class="t-lbl">00h</text>')
    parts.append(f'  <text x="{cx+102}" y="{cy+4}" text-anchor="start" class="t-lbl">06h</text>')
    parts.append(f'  <text x="{cx}" y="{cy+106}" text-anchor="middle" class="t-lbl">12h</text>')
    parts.append(f'  <text x="{cx-102}" y="{cy+4}" text-anchor="end" class="t-lbl">18h</text>')

    # Summary stats beside clock
    night_commits = sum(hours[22:24]) + sum(hours[0:5])
    day_commits = total_sampled - night_commits
    parts.append(f'  <text x="356" y="102" class="t-sub">SAMPLED COMMITS</text>')
    parts.append(f'  <text x="356" y="122" class="t-red">{total_sampled} recent</text>')
    parts.append(f'  <text x="356" y="154" class="t-sub">NIGHT OWL (22-05h)</text>')
    parts.append(f'  <text x="356" y="174" class="t-lbl">{night_commits} commits</text>')
    parts.append(f'  <text x="356" y="206" class="t-sub">DAYLIGHT (05-22h)</text>')
    parts.append(f'  <text x="356" y="226" class="t-lbl">{day_commits} commits</text>')

    # Right: Weekday Velocity Bars
    parts.append('  <text x="592" y="34" class="t-head">WEEKDAY SHIPPING VELOCITY</text>')
    parts.append('  <text x="1090" y="34" text-anchor="end" class="t-sub">LIVE TELEMETRY</text>')
    for idx, dname in enumerate(day_names):
        y = 66 + idx * 26
        cnt = weekdays[idx]
        bw = max(8, int(360 * (cnt / max_w)))
        col = "#FF1E42" if cnt == max_w else "#B91C1C"
        parts.append(f'  <text x="592" y="{y+11}" class="t-lbl">{dname}</text>')
        parts.append(f'  <rect x="644" y="{y}" width="360" height="14" rx="4" fill="#16181F"/>')
        parts.append(f'  <rect x="644" y="{y}" width="{bw}" height="14" rx="4" fill="{col}" class="bar-grow"/>')
        parts.append(f'  <text x="1090" y="{y+11}" text-anchor="end" class="t-lbl">{cnt}</text>')

    parts.append("</svg>")
    out = os.path.join(ASSETS_DIR, "crimson-rhythm.svg")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(parts))
    print("Wrote", out)


def write_system_hud(user: dict, repos: list, cc: dict):
    own = [r for r in repos if not r.get("fork")]
    langs = {}
    for r in own:
        lg = r.get("language")
        if lg and lg.lower() not in ("html", "css"):
            langs[lg] = langs.get(lg, 0) + 1
    ordered = sorted(langs.items(), key=lambda x: (0 if x[0] == "Python" else 1, -x[1]))
    top_langs = ", ".join(k for k, _ in ordered[:4])
    total_contrib = cc["contributionCalendar"]["totalContributions"]
    updated = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d %H:%M IST")

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 680 390" width="680" height="390" fill="none">
  <defs>
    <style>
      .term-title {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 12px; font-weight: 700; fill: #FF1E42; letter-spacing: 1px; }}
      .k {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 12.5px; font-weight: 700; fill: #FF1E42; }}
      .v {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 12.5px; fill: #E2E8F0; }}
      .dim {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 11px; fill: #64748B; }}
      .blink {{ animation: blink 1.4s step-end infinite; }}
      @keyframes blink {{ 50% {{ opacity: 0; }} }}
    </style>
  </defs>
  <rect x="4" y="4" width="672" height="382" rx="14" fill="#0D0E12" stroke="#2A1215" stroke-width="1.5"/>
  <circle cx="28" cy="26" r="5" fill="#FF1E42"/>
  <circle cx="46" cy="26" r="5" fill="#7F1D1D"/>
  <circle cx="64" cy="26" r="5" fill="#2A1215"/>
  <text x="86" y="30" class="term-title">harshvshah12@neural-core ~ $ neofetch --live</text>
  <line x1="18" y1="44" x2="662" y2="44" stroke="#2A1215" stroke-width="1"/>

  <text x="26" y="76" class="k">IDENTITY    </text><text x="150" y="76" class="v">Harsh Shah · CS Student · Aspiring Data Scientist</text>
  <text x="26" y="104" class="k">BASE        </text><text x="150" y="104" class="v">Pune, India · MIT-WPU</text>
  <text x="26" y="132" class="k">SPECIALTY   </text><text x="150" y="132" class="v">Predictive ML · ETL Pipelines · Statistical Modeling</text>
  <text x="26" y="160" class="k">SERVICES    </text><text x="150" y="160" class="v">ML Modeling · Feature Engineering · Analytics · CV</text>
  <text x="26" y="188" class="k">CORE STACK  </text><text x="150" y="188" class="v">{top_langs}</text>
  <text x="26" y="216" class="k">REPOS       </text><text x="150" y="216" class="v">{len(own)} original public systems</text>
  <text x="26" y="244" class="k">VELOCITY    </text><text x="150" y="244" class="v">{total_contrib} contributions (last 12 months)</text>
  <text x="26" y="272" class="k">AVAILABILITY</text><text x="150" y="272" class="v">Open to Data Science &amp; Data Eng Internships</text>

  <line x1="18" y1="298" x2="662" y2="298" stroke="#2A1215" stroke-width="1"/>
  <text x="26" y="328" class="k">IMPACT &gt;</text>
  <text x="112" y="328" class="v">Turning raw data into validated models, pipelines &amp; decisions.</text>
  <text x="26" y="360" class="dim">AUTO-SYNCED: {updated}</text>
  <rect x="636" y="349" width="8" height="14" fill="#FF1E42" class="blink"/>
</svg>'''
    out = os.path.join(ASSETS_DIR, "crimson-system-hud.svg")
    with open(out, "w", encoding="utf-8") as f:
        f.write(svg)
    print("Wrote", out)


def main():
    retheme_3d_contrib()
    q = """{
      user(login: "%s") {
        contributionsCollection {
          totalCommitContributions
          totalPullRequestContributions
          totalIssueContributions
          totalPullRequestReviewContributions
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                contributionCount
                date
                contributionLevel
              }
            }
          }
        }
      }
    }""" % USERNAME
    gql = gh_graphql(q)
    cc = gql["data"]["user"]["contributionsCollection"]
    user = gh_rest(f"/users/{USERNAME}")
    repos = gh_rest(f"/users/{USERNAME}/repos?per_page=100&type=owner&sort=pushed")

    write_activity_calendar(cc)
    write_rhythm_svg(repos, cc)
    write_system_hud(user, repos, cc)


if __name__ == "__main__":
    main()


