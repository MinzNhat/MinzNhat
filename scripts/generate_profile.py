"""Generate a single unified dark-glass Dashboard SVG for MinzNhat's GitHub Profile.

Fetches real live GitHub telemetry (avatar, stars, contributions, repositories,
followers, 52-week heatmap, language weights, and featured repo metadata) via
GitHub GraphQL API using pure stdlib urllib (zero third-party dependencies).
"""

from __future__ import annotations

import base64
import html
import json
import os
import socket
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

USERNAME = "MinzNhat"
ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"

QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    login
    avatarUrl(size: 240)
    followers { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        name
        description
        stargazerCount
        forkCount
        updatedAt
        primaryLanguage { name color }
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name color }
          }
        }
      }
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            date
          }
        }
      }
    }
  }
}
"""

LANG_COLORS = {
    "Rust": "#f97316",
    "Python": "#38bdf8",
    "TypeScript": "#3b82f6",
    "JavaScript": "#eab308",
    "C++": "#ec4899",
    "C": "#60a5fa",
    "MQL5": "#10b981",
    "Kotlin": "#a855f7",
    "Shell": "#22c55e",
}


def _enable_ipv4() -> None:
    orig = socket.getaddrinfo
    socket.getaddrinfo = lambda h, p, f=0, t=0, pr=0, fl=0: orig(h, p, socket.AF_INET, t, pr, fl)


def fetch_github_data(token: str) -> dict:
    payload = json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "MinzNhat-Dashboard-Generator",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GraphQL errors: {data['errors']}")
    return data["data"]["user"]


def fetch_avatar_data_uri(url: str) -> str:
    if not url:
        return ""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "MinzNhat-Dashboard-Generator"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            ctype = resp.headers.get("Content-Type", "image/jpeg").split(";")[0].strip()
            raw = resp.read()
        return f"data:{ctype};base64,{base64.b64encode(raw).decode('ascii')}"
    except Exception:
        return ""


def fmt_num(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 10_000:
        return f"{n / 1_000:.1f}K"
    return f"{n:,}"


def rel_updated(iso_str: str) -> str:
    if not iso_str:
        return "Active"
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        delta = datetime.now(timezone.utc) - dt
        days = max(0, delta.days)
        if days == 0:
            hrs = max(1, delta.seconds // 3600)
            return f"Updated {hrs}h ago"
        if days < 30:
            return f"Updated {days}d ago"
        months = days // 30
        return f"Updated {months}mo ago"
    except Exception:
        return "Active"


def sparkline_paths(values: list[float], x0: float, y0: float, w: float, h: float) -> tuple[str, str]:
    if not values or max(values) <= 0:
        values = [2, 2.8, 2.3, 3.6, 3.3, 4.5, 4.2, 5.4, 6.2, 5.9, 7.1, 8.2]
    lo = min(values)
    hi = max(values)
    span = (hi - lo) if hi > lo else 1.0
    step = w / max(1, len(values) - 1)
    pts = []
    for i, v in enumerate(values):
        x = x0 + i * step
        y = y0 + h - ((v - lo) / span) * (h - 4) - 2
        pts.append((x, y))
    # Smooth cubic bezier curve
    d = [f"M {pts[0][0]:.1f} {pts[0][1]:.1f}"]
    for i in range(1, len(pts)):
        x1, y1 = pts[i - 1]
        x2, y2 = pts[i]
        cx = (x1 + x2) / 2.0
        d.append(f"C {cx:.1f} {y1:.1f}, {cx:.1f} {y2:.1f}, {x2:.1f} {y2:.1f}")
    line = " ".join(d)
    area = line + f" L {x0 + w:.1f} {y0 + h:.1f} L {x0:.1f} {y0 + h:.1f} Z"
    return line, area


def build_dashboard_svg(
    avatar_uri: str,
    stars: int,
    contributions: int,
    repos: int,
    followers: int,
    weeks: list[dict],
    weekly_totals: list[int],
    top_langs: list[tuple[str, float, str]],
    zt_repo: dict,
    qr_repo: dict,
) -> str:
    # --- 1. HERO SECTION (y=20..216) ---
    # Twinkling stars in hero sky
    star_coords = [
        (330, 38, 1.2, 0.7), (410, 26, 0.9, 0.5), (495, 42, 1.4, 0.8), (580, 24, 1.0, 0.5),
        (670, 36, 1.5, 0.75), (745, 22, 1.1, 0.6), (825, 44, 1.3, 0.8), (875, 28, 0.9, 0.5),
        (260, 52, 1.0, 0.6), (170, 32, 1.3, 0.7), (95, 46, 0.9, 0.5), (840, 88, 1.1, 0.5),
        (790, 62, 0.8, 0.4), (620, 56, 1.0, 0.45), (380, 68, 0.9, 0.4),
    ]
    stars_svg = "".join(
        f'<circle cx="{sx}" cy="{sy}" r="{sr}" fill="#e2e8f0" fill-opacity="{so}"/>'
        for sx, sy, sr, so in star_coords
    )

    pills = [
        ("#10b981", "Developer"),
        ("#a855f7", "Open Source"),
        ("#38bdf8", "Building"),
        ("#f59e0b", "Learning"),
        ("#22d3ee", "Shipping"),
    ]
    pill_parts = []
    px = 342
    for color, label in pills:
        pw = len(label) * 6.5 + 30
        pill_parts.append(
            f'<g transform="translate({px:.0f}, 148)">'
            f'<rect width="{pw:.0f}" height="24" rx="12" fill="#0b1222" fill-opacity="0.88" stroke="#24324a" stroke-width="1"/>'
            f'<circle cx="12" cy="12" r="3.2" fill="{color}"/>'
            f'<text x="22" y="15.5" fill="#cbd5e1" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="10.5" font-weight="500">{label}</text>'
            f"</g>"
        )
        px += pw + 8

    if avatar_uri:
        avatar_block = f"""
      <g transform="translate(196, 98)">
        <circle r="64" fill="#38bdf8" fill-opacity="0.16" filter="url(#softGlow)"/>
        <circle r="58" fill="#091020" stroke="url(#avatarRing)" stroke-width="2.2"/>
        <image href="{avatar_uri}" x="-54" y="-54" width="108" height="108" clip-path="url(#avatarClip)" preserveAspectRatio="xMidYMid slice"/>
      </g>"""
    else:
        avatar_block = """
      <g transform="translate(196, 98)">
        <circle r="58" fill="#091020" stroke="url(#avatarRing)" stroke-width="2.2"/>
        <text x="0" y="8" text-anchor="middle" fill="#e2e8f0" font-family="Segoe UI, sans-serif" font-size="26" font-weight="700">MN</text>
      </g>"""

    # --- 2. PROFILE SIGNAL (y=236..386) ---
    if len(weekly_totals) >= 12:
        chunk = max(1, len(weekly_totals) // 12)
        contrib_series = [
            float(sum(weekly_totals[i : i + chunk])) for i in range(0, len(weekly_totals), chunk)
        ][:12]
    else:
        contrib_series = [float(x) for x in weekly_totals] or [1, 3, 2, 5, 4, 7]

    stat_cards = [
        ("Stars", fmt_num(stars), "#10b981", "#062b1f", "★", [1, 1.5, 1.3, 2.2, 2.6, 3.1, 3.8, 4.4, 5.2, 6.0, 6.8, 7.6]),
        ("Contributions", fmt_num(contributions), "#a855f7", "#231042", "⚡", contrib_series),
        ("Repositories", fmt_num(repos), "#3b82f6", "#0b1f44", "◫", [2, 2.4, 2.8, 3.0, 3.6, 4.1, 4.5, 5.0, 5.4, 5.8, 6.2, 6.6]),
        ("Followers", fmt_num(followers), "#06b6d4", "#082c38", "◉", [1, 1.3, 1.2, 1.8, 2.1, 2.4, 2.9, 3.3, 3.8, 4.1, 4.6, 5.0]),
    ]

    stat_parts = []
    cw = 220
    cgap = 13.3
    cx = 20.0
    for idx, (label, val, col, bg, glyph, series) in enumerate(stat_cards):
        line_d, area_d = sparkline_paths(series, 14, 72, cw - 28, 24)
        stat_parts.append(
            f"""    <g transform="translate({cx:.1f}, 272)">
      <defs>
        <linearGradient id="sp{idx}" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="{col}" stop-opacity="0.34"/>
          <stop offset="100%" stop-color="{col}" stop-opacity="0"/>
        </linearGradient>
      </defs>
      <rect width="{cw}" height="106" rx="12" fill="#0b1120" stroke="#1b263b" stroke-width="1"/>
      <rect x="14" y="14" width="34" height="34" rx="9" fill="{bg}" stroke="{col}" stroke-opacity="0.45" stroke-width="1"/>
      <text x="31" y="36" text-anchor="middle" fill="{col}" font-family="Segoe UI, system-ui, sans-serif" font-size="14">{glyph}</text>
      <text x="58" y="25" fill="#94a3b8" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="11" font-weight="500">{label}</text>
      <text x="58" y="48" fill="#f8fafc" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="22" font-weight="700">{val}</text>
      <path d="{area_d}" fill="url(#sp{idx})"/>
      <path d="{line_d}" fill="none" stroke="{col}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    </g>"""
        )
        cx += cw + cgap

    # --- 3. CONTRIBUTION ACTIVITY + LANGUAGE STACK (y=396..584) ---
    recent_weeks = weeks[-46:] if len(weeks) > 46 else weeks
    max_day = max(
        (d["contributionCount"] for w in recent_weeks for d in w["contributionDays"]),
        default=1,
    )
    max_day = max(max_day, 1)

    def cell_fill(c: int) -> str:
        if c == 0:
            return "#10192b"
        r = c / max_day
        if r <= 0.25:
            return "#065f46"
        if r <= 0.50:
            return "#059669"
        if r <= 0.75:
            return "#10b981"
        return "#34d399"

    cells = []
    months_svg = []
    seen_m = set()
    sz = 9.8
    gap = 2.4
    gx0 = 18.0
    gy0 = 60.0
    for wi, w in enumerate(recent_weeks):
        wx = gx0 + wi * (sz + gap)
        days = w["contributionDays"]
        if days:
            dt = days[0]["date"]
            ym = dt[:7]
            if ym not in seen_m and wi % 3 == 0:
                seen_m.add(ym)
                mon = datetime.strptime(dt, "%Y-%m-%d").strftime("%b")
                months_svg.append(
                    f'<text x="{wx:.1f}" y="160" fill="#64748b" font-family="Segoe UI, system-ui, sans-serif" font-size="9.5">{mon}</text>'
                )
        for di, d in enumerate(days[:7]):
            wy = gy0 + di * (sz + gap)
            c = d["contributionCount"]
            fill = cell_fill(c)
            cells.append(
                f'<rect x="{wx:.1f}" y="{wy:.1f}" width="{sz}" height="{sz}" rx="2.4" fill="{fill}"/>'
            )

    legend_cols = ["#10192b", "#065f46", "#059669", "#10b981", "#34d399"]
    legend_svg = ['<text x="466" y="34" fill="#64748b" font-family="Segoe UI, system-ui, sans-serif" font-size="9.5">Less</text>']
    for i, lc in enumerate(legend_cols):
        legend_svg.append(f'<rect x="{492 + i * 12}" y="25.5" width="9" height="9" rx="2" fill="{lc}"/>')
    legend_svg.append('<text x="556" y="34" fill="#64748b" font-family="Segoe UI, system-ui, sans-serif" font-size="9.5">More</text>')

    lang_rows = []
    ly = 62
    for name, pct, color in top_langs[:5]:
        bar_w = max(8.0, (pct / 100.0) * 126.0)
        lang_rows.append(
            f'<g transform="translate(18, {ly})">'
            f'<circle cx="5" cy="7" r="4" fill="none" stroke="{color}" stroke-width="2"/>'
            f'<text x="16" y="11" fill="#e2e8f0" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="11.5" font-weight="500">{html.escape(name)}</text>'
            f'<text x="148" y="11" text-anchor="end" fill="#94a3b8" font-family="Consolas, monospace" font-size="10.5">{pct:.1f}%</text>'
            f'<rect x="158" y="4" width="126" height="6" rx="3" fill="#10192b"/>'
            f'<rect x="158" y="4" width="{bar_w:.1f}" height="6" rx="3" fill="{color}"/>'
            f"</g>"
        )
        ly += 24

    # --- 4. FEATURED REPOSITORIES (y=600..736) ---
    featured = [
        (
            "ZoneTrading",
            "GPU charting & MT5 trading in Rust",
            "Windows · Android · WASM · Pine v4-v6",
            "#10b981",
            "#062b1f",
            "◈",
            f"★ {zt_repo.get('stargazerCount', 0)} · Rust",
            rel_updated(zt_repo.get("updatedAt", "")),
        ),
        (
            "ZoneTrading Web",
            "Live WebAssembly terminal on Edge",
            "Footprint · Heatmap · Voronoi Map · News",
            "#38bdf8",
            "#082f49",
            "⚡",
            "Cloudflare Workers",
            "v1.0.0 Live",
        ),
        (
            "Protected_QR",
            "Copy-sensitive QR microservice",
            "Deterministic 34-byte binary · Level H",
            "#a855f7",
            "#231042",
            "⊞",
            f"★ {qr_repo.get('stargazerCount', 0)} · Python",
            rel_updated(qr_repo.get("updatedAt", "")),
        ),
    ]
    feat_parts = []
    fw = 298
    fgap = 13
    fx = 20
    for title, d1, d2, acc, bg, glyph, m_left, m_right in featured:
        feat_parts.append(
            f"""    <g transform="translate({fx}, 630)">
      <rect width="{fw}" height="106" rx="12" fill="#0b1120" stroke="#1b263b" stroke-width="1"/>
      <rect x="14" y="14" width="30" height="30" rx="8" fill="{bg}" stroke="{acc}" stroke-opacity="0.5" stroke-width="1"/>
      <text x="29" y="34" text-anchor="middle" fill="{acc}" font-family="Segoe UI, system-ui, sans-serif" font-size="13">{glyph}</text>
      <text x="54" y="27" fill="#f8fafc" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="13" font-weight="600">{html.escape(title)}</text>
      <text x="54" y="42" fill="#94a3b8" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="10.2">{html.escape(d1)}</text>
      <text x="16" y="66" fill="#64748b" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="10.2">{html.escape(d2)}</text>
      <line x1="14" y1="78" x2="{fw - 14}" y2="78" stroke="#172235" stroke-width="1"/>
      <circle cx="20" cy="92" r="3" fill="{acc}"/>
      <text x="29" y="95.5" fill="#cbd5e1" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="10.2" font-weight="500">{html.escape(m_left)}</text>
      <text x="{fw - 14}" y="95.5" text-anchor="end" fill="#64748b" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="9.8">{html.escape(m_right)}</text>
    </g>"""
        )
        fx += fw + fgap

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="960" height="756" viewBox="0 0 960 756" fill="none">
  <defs>
    <linearGradient id="frameBg" x1="0" y1="0" x2="960" y2="756" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#060a13"/>
      <stop offset="50%" stop-color="#080d1a"/>
      <stop offset="100%" stop-color="#060a13"/>
    </linearGradient>
    <linearGradient id="heroSky" x1="0" y1="0" x2="870" y2="196" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#0a1632"/>
      <stop offset="45%" stop-color="#111d3f"/>
      <stop offset="100%" stop-color="#0b1024"/>
    </linearGradient>
    <radialGradient id="auroraBlue" cx="0.22" cy="0.45" r="0.38">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.35"/>
      <stop offset="55%" stop-color="#6366f1" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#0a1632" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="auroraPurple" cx="0.82" cy="0.28" r="0.44">
      <stop offset="0%" stop-color="#8b5cf6" stop-opacity="0.26"/>
      <stop offset="60%" stop-color="#06b6d4" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#0b1024" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="avatarRing" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#38bdf8"/>
      <stop offset="50%" stop-color="#818cf8"/>
      <stop offset="100%" stop-color="#10b981"/>
    </linearGradient>
    <filter id="softGlow" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="14"/>
    </filter>
    <clipPath id="heroClip">
      <rect x="0" y="0" width="874" height="196" rx="14"/>
    </clipPath>
    <clipPath id="avatarClip">
      <circle cx="0" cy="0" r="54"/>
    </clipPath>
  </defs>

  <!-- Unified Outer Dashboard Frame -->
  <rect x="0.5" y="0.5" width="959" height="755" rx="18" fill="url(#frameBg)" stroke="#1a2438" stroke-width="1"/>

  <!-- Left Social Icon Rail -->
  <g transform="translate(20, 20)">
    <rect width="36" height="196" rx="12" fill="#0b1120" stroke="#1b263b" stroke-width="1"/>
    <!-- GitHub glyph -->
    <circle cx="18" cy="36" r="11" fill="#111b30"/>
    <path d="M18 28.5c-4.1 0-7.5 3.4-7.5 7.5 0 3.3 2.1 6.1 5.1 7.1.4.1.5-.2.5-.4v-1.4c-2.1.5-2.5-1-2.5-1-.3-.9-.8-1.1-.8-1.1-.7-.5.1-.5.1-.5.8.1 1.2.8 1.2.8.7 1.2 1.8.8 2.2.6.1-.5.3-.8.5-1-1.7-.2-3.4-.8-3.4-3.7 0-.8.3-1.5.8-2-.1-.2-.3-1 .1-2 0 0 .6-.2 2.1.8.6-.2 1.3-.3 1.9-.3s1.3.1 1.9.3c1.5-1 2.1-.8 2.1-.8.4 1 .2 1.8.1 2 .5.5.8 1.2.8 2 0 2.9-1.7 3.5-3.4 3.7.3.2.5.7.5 1.4v2.1c0 .2.1.5.5.4 3-1 5.1-3.8 5.1-7.1 0-4.1-3.4-7.5-7.5-7.5z" fill="#cbd5e1"/>
    <!-- Globe / Web glyph -->
    <circle cx="18" cy="78" r="11" fill="#111b30"/>
    <circle cx="18" cy="78" r="6" stroke="#38bdf8" stroke-width="1.3" fill="none"/>
    <ellipse cx="18" cy="78" rx="2.8" ry="6" stroke="#38bdf8" stroke-width="1.1" fill="none"/>
    <line x1="12" y1="78" x2="24" y2="78" stroke="#38bdf8" stroke-width="1.1"/>
    <!-- Mail glyph -->
    <circle cx="18" cy="120" r="11" fill="#111b30"/>
    <rect x="12" y="115.5" width="12" height="9" rx="1.6" stroke="#a855f7" stroke-width="1.3" fill="none"/>
    <path d="M12.5 116.5 L18 120.8 L23.5 116.5" stroke="#a855f7" stroke-width="1.2" fill="none"/>
    <!-- Link glyph -->
    <circle cx="18" cy="162" r="11" fill="#111b30"/>
    <path d="M15.5 164.5 L20.5 159.5 M14.2 161.2 L16.2 159.2 A2.8 2.8 0 0 1 20.2 163.2 L18.2 165.2 M21.8 162.8 L19.8 164.8 A2.8 2.8 0 0 1 15.8 160.8 L17.8 158.8" stroke="#10b981" stroke-width="1.3" stroke-linecap="round" fill="none"/>
  </g>

  <!-- Hero Banner Card -->
  <g transform="translate(66, 20)">
    <g clip-path="url(#heroClip)">
      <rect width="874" height="196" rx="14" fill="url(#heroSky)"/>
      <rect width="874" height="196" fill="url(#auroraBlue)"/>
      <rect width="874" height="196" fill="url(#auroraPurple)"/>
      {stars_svg}
      <!-- Layered atmospheric night mountain silhouettes -->
      <path d="M 0 196 L 0 148 L 65 116 L 135 142 L 220 98 L 315 144 L 420 120 L 540 152 L 665 128 L 785 154 L 874 136 L 874 196 Z" fill="#070e1f" fill-opacity="0.62"/>
      <path d="M 0 196 L 0 166 L 90 140 L 180 164 L 280 132 L 390 166 L 510 146 L 640 172 L 760 150 L 874 168 L 874 196 Z" fill="#050914" fill-opacity="0.82"/>
      {avatar_block}

      <!-- Hero Copy -->
      <circle cx="347" cy="40" r="3.8" fill="#10b981"/>
      <text x="358" y="44" fill="#94a3b8" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="11.5" font-weight="500">Hey, I'm Đặng Minh Nhật · Ho Chi Minh City</text>

      <text x="342" y="80" fill="#f8fafc" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="26" font-weight="700" letter-spacing="-0.4">A developer who builds in public.</text>

      <text x="342" y="108" fill="#cbd5e1" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="12.5" fill-opacity="0.85">CS @ HCMUT · Turning ideas into fast GPU-accelerated Rust &amp; WebAssembly</text>
      <text x="342" y="127" fill="#cbd5e1" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="12.5" fill-opacity="0.85">software, fail-closed backends, and open-source tools for traders.</text>

      {''.join(pill_parts)}
    </g>
    <rect x="0.5" y="0.5" width="873" height="195" rx="14" fill="none" stroke="#1e2d48" stroke-width="1"/>
  </g>

  <!-- Profile Signal Section -->
  <text x="22" y="246" fill="#f1f5f9" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="14" font-weight="600">Profile Signal</text>
  <text x="22" y="261" fill="#64748b" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="10.8">Live GitHub stats · refreshed automatically every day</text>
{''.join(stat_parts)}

  <!-- Contribution Activity + Language Stack -->
  <g transform="translate(20, 396)">
    <!-- Left Heatmap Panel -->
    <rect x="0.5" y="0.5" width="592" height="190" rx="14" fill="#0b1120" stroke="#1b263b" stroke-width="1"/>
    <text x="18" y="28" fill="#f1f5f9" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="13.5" font-weight="600">Contribution Activity</text>
    <text x="18" y="44" fill="#64748b" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="10.8">{fmt_num(contributions)} contributions in the last year</text>
    {''.join(legend_svg)}
    {''.join(cells)}
    {''.join(months_svg)}

    <!-- Right Language Stack Panel -->
    <g transform="translate(606, 0)">
      <rect x="0.5" y="0.5" width="313" height="190" rx="14" fill="#0b1120" stroke="#1b263b" stroke-width="1"/>
      <text x="18" y="28" fill="#f1f5f9" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="13.5" font-weight="600">Language Stack</text>
      <text x="18" y="44" fill="#64748b" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="10.8">Repository-weighted technologies</text>
      {''.join(lang_rows)}
    </g>
  </g>

  <!-- Featured Repositories Section -->
  <text x="22" y="616" fill="#f1f5f9" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="14" font-weight="600">Featured Repositories</text>
{''.join(feat_parts)}
</svg>
"""


def main() -> None:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    if not token:
        sys.exit("GITHUB_TOKEN or GH_TOKEN is required.")

    _enable_ipv4()
    user = fetch_github_data(token)
    avatar_uri = fetch_avatar_data_uri(user.get("avatarUrl", ""))
    repos = user["repositories"]["nodes"]
    total_stars = sum(r["stargazerCount"] for r in repos)
    repo_count = user["repositories"]["totalCount"]
    followers = user["followers"]["totalCount"]
    cal = user["contributionsCollection"]["contributionCalendar"]
    total_contributions = cal["totalContributions"]
    weeks = cal["weeks"]
    weekly_totals = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]

    lang_bytes: dict[str, int] = {}
    lang_colors: dict[str, str] = {}
    for r in repos:
        for edge in r["languages"]["edges"]:
            name = edge["node"]["name"]
            lang_bytes[name] = lang_bytes.get(name, 0) + edge["size"]
            if edge["node"].get("color"):
                lang_colors[name] = edge["node"]["color"]

    total_bytes = sum(lang_bytes.values()) or 1
    top_langs = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)[:5]
    weighted_langs = [
        (name, (size / total_bytes) * 100.0, LANG_COLORS.get(name, lang_colors.get(name, "#38bdf8")))
        for name, size in top_langs
    ]

    by_name = {r["name"]: r for r in repos}
    zt = by_name.get("ZoneTrading", {})
    qr = by_name.get("Protected_QR", {})

    ASSETS.mkdir(parents=True, exist_ok=True)
    svg = build_dashboard_svg(
        avatar_uri=avatar_uri,
        stars=total_stars,
        contributions=total_contributions,
        repos=repo_count,
        followers=followers,
        weeks=weeks,
        weekly_totals=weekly_totals,
        top_langs=weighted_langs,
        zt_repo=zt,
        qr_repo=qr,
    )
    (ASSETS / "dashboard.svg").write_text(svg, encoding="utf-8")
    print(
        f"Generated unified assets/dashboard.svg ({len(svg) // 1024} KB): "
        f"stars={total_stars}, contributions={total_contributions}, repos={repo_count}, "
        f"followers={followers}, avatar={'yes' if avatar_uri else 'no'}"
    )


if __name__ == "__main__":
    main()
