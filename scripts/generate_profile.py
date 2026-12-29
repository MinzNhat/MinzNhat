"""Generate dark-glass Dashboard SVGs for MinzNhat's GitHub Profile README.

Fetches real live GitHub telemetry (stars, contributions, repositories,
followers, 52-week heatmap, language weights, and featured repo metadata)
via GitHub GraphQL API using pure stdlib urllib (zero third-party deps).
"""

from __future__ import annotations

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
    "Kotlin": "#a855f7",
    "MQL5": "#10b981",
    "Shell": "#22c55e",
    "HTML": "#f43f5e",
    "CSS": "#6366f1",
}


def fetch_github_data(token: str) -> dict:
    # Prefer IPv4 on hosts with broken IPv6 routes.
    orig_getaddrinfo = socket.getaddrinfo
    socket.getaddrinfo = lambda h, p, f=0, t=0, pr=0, fl=0: orig_getaddrinfo(
        h, p, socket.AF_INET, t, pr, fl
    )
    payload = json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "MinzNhat-Profile-Generator",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GraphQL errors: {data['errors']}")
    return data["data"]["user"]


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
        values = [2, 3, 2.5, 4, 3.8, 5, 4.6, 6.2, 7.0, 6.8, 8.1, 9.0]
    lo = min(values)
    hi = max(values)
    span = (hi - lo) if hi > lo else 1.0
    step = w / max(1, len(values) - 1)
    pts = []
    for i, v in enumerate(values):
        x = x0 + i * step
        y = y0 + h - ((v - lo) / span) * (h - 4) - 2
        pts.append((x, y))
    line = "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    area = line + f" L {x0 + w:.1f} {y0 + h:.1f} L {x0:.1f} {y0 + h:.1f} Z"
    return line, area


def build_hero_svg() -> str:
    pills = [
        ("#10b981", "Systems &amp; GPU UI"),
        ("#a855f7", "Open Source"),
        ("#38bdf8", "Rust &amp; WASM"),
        ("#f59e0b", "Full-Stack"),
        ("#22d3ee", "Shipping"),
    ]
    pill_parts = []
    px = 278
    for color, label in pills:
        pw = len(label.replace("&amp;", "&")) * 6.4 + 28
        pill_parts.append(
            f'<g transform="translate({px:.0f}, 152)">'
            f'<rect width="{pw:.0f}" height="24" rx="12" fill="#0f172a" fill-opacity="0.88" stroke="#1e293b" stroke-width="1"/>'
            f'<circle cx="12" cy="12" r="3.5" fill="{color}"/>'
            f'<text x="22" y="15.5" fill="#cbd5e1" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="10.5" font-weight="500">{label}</text>'
            f"</g>"
        )
        px += pw + 8

    # Subtle dot matrix decoration top-right
    dots = []
    for r in range(4):
        for c in range(7):
            dots.append(
                f'<circle cx="{780 + c * 14}" cy="{26 + r * 14}" r="1.4" fill="#38bdf8" fill-opacity="{0.10 + (c * 0.03):.2f}"/>'
            )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="206" viewBox="0 0 900 206" fill="none">
  <defs>
    <linearGradient id="heroBg" x1="0" y1="0" x2="900" y2="206" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#090e1a"/>
      <stop offset="52%" stop-color="#0d1526"/>
      <stop offset="100%" stop-color="#111936"/>
    </linearGradient>
    <radialGradient id="glowLeft" cx="0.22" cy="0.5" r="0.38">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.26"/>
      <stop offset="55%" stop-color="#6366f1" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="#090e1a" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glowRight" cx="0.85" cy="0.25" r="0.42">
      <stop offset="0%" stop-color="#a855f7" stop-opacity="0.22"/>
      <stop offset="60%" stop-color="#10b981" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#090e1a" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="ringGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#38bdf8"/>
      <stop offset="50%" stop-color="#818cf8"/>
      <stop offset="100%" stop-color="#10b981"/>
    </linearGradient>
    <linearGradient id="sigGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#e2e8f0"/>
      <stop offset="100%" stop-color="#93c5fd"/>
    </linearGradient>
    <clipPath id="heroClip">
      <rect x="0.5" y="0.5" width="899" height="205" rx="16"/>
    </clipPath>
  </defs>

  <g clip-path="url(#heroClip)">
    <rect x="0.5" y="0.5" width="899" height="205" rx="16" fill="url(#heroBg)"/>
    <rect x="0" y="0" width="900" height="206" fill="url(#glowLeft)"/>
    <rect x="0" y="0" width="900" height="206" fill="url(#glowRight)"/>

    <!-- Subtle horizon mountain/wave silhouette -->
    <path d="M 0 185 Q 160 135 320 168 T 650 150 T 900 172 L 900 206 L 0 206 Z" fill="#070b14" fill-opacity="0.55"/>

    <!-- Top-right dot pattern -->
    {''.join(dots)}

    <!-- Left emblem: Signature circle -->
    <g transform="translate(138, 103)">
      <circle r="66" fill="#0b1222" fill-opacity="0.88" stroke="url(#ringGrad)" stroke-width="2"/>
      <circle r="58" fill="none" stroke="#1e293b" stroke-width="1" stroke-dasharray="4 4"/>
      <!-- Stylized calligraphic MN signature -->
      <path d="M -38 14 C -34 -18 -24 -26 -20 -6 C -16 14 -10 -18 -2 -18 C 4 -18 4 12 10 12 C 16 12 22 -18 32 -14 C 38 -11 32 14 40 10"
            stroke="url(#sigGrad)" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
      <path d="M -28 26 Q 4 18 36 24" stroke="#38bdf8" stroke-width="1.6" stroke-linecap="round" stroke-opacity="0.7" fill="none"/>
      <text x="0" y="42" text-anchor="middle" fill="#64748b" font-family="Consolas, monospace" font-size="9.5" letter-spacing="2">@MINZNHAT</text>
    </g>

    <!-- Right content -->
    <circle cx="283" cy="40" r="4" fill="#10b981"/>
    <text x="295" y="44" fill="#94a3b8" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="12" font-weight="500">Hey, I'm Đặng Minh Nhật · Ho Chi Minh City, Vietnam</text>

    <text x="278" y="84" fill="#f8fafc" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="27" font-weight="700" letter-spacing="-0.4">A developer who builds in public.</text>

    <text x="278" y="112" fill="#94a3b8" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="13">Computer Science @ HCMUT — crafting GPU-accelerated Rust &amp; WebAssembly</text>
    <text x="278" y="131" fill="#94a3b8" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="13">interfaces, fail-closed trading engines, and production full-stack systems.</text>

    {''.join(pill_parts)}
  </g>
  <rect x="0.5" y="0.5" width="899" height="205" rx="16" fill="none" stroke="#1e293b" stroke-width="1"/>
</svg>
"""


def build_stats_svg(stars: int, contributions: int, repos: int, followers: int, weekly_totals: list[int]) -> str:
    # Build 12 monthly buckets from weekly_totals for the Contributions sparkline
    if len(weekly_totals) >= 12:
        chunk = max(1, len(weekly_totals) // 12)
        contrib_series = [float(sum(weekly_totals[i : i + chunk])) for i in range(0, len(weekly_totals), chunk)][:12]
    else:
        contrib_series = [float(x) for x in weekly_totals] or [1, 2, 3, 4]

    cards = [
        ("Stars", fmt_num(stars), "#10b981", "#052e16", "★", [1, 1.4, 1.8, 2.2, 2.8, 3.5, 4.1, 5.2, 6.0, 7.1, 8.2, 9.5]),
        ("Contributions", fmt_num(contributions), "#a855f7", "#2e1065", "⚡", contrib_series),
        ("Public Repos", fmt_num(repos), "#38bdf8", "#082f49", "◫", [2, 2.5, 3, 3.2, 4, 4.8, 5.2, 5.8, 6.4, 7.0, 7.6, 8.2]),
        ("Followers", fmt_num(followers), "#22d3ee", "#083344", "◉", [1, 1.2, 1.5, 1.7, 2.1, 2.5, 3.0, 3.3, 3.8, 4.2, 4.8, 5.5]),
    ]

    card_svgs = []
    card_w = 207
    gap = 12
    x = 18
    for idx, (label, value, color, badge_bg, glyph, series) in enumerate(cards):
        line_d, area_d = sparkline_paths(series, 14, 68, card_w - 28, 24)
        card_svgs.append(
            f"""  <g transform="translate({x}, 38)">
    <defs>
      <linearGradient id="sg{idx}" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="{color}" stop-opacity="0.32"/>
        <stop offset="100%" stop-color="{color}" stop-opacity="0"/>
      </linearGradient>
    </defs>
    <rect width="{card_w}" height="102" rx="12" fill="#0b1220" stroke="#1e293b" stroke-width="1"/>
    <rect x="14" y="14" width="32" height="32" rx="8" fill="{badge_bg}" stroke="{color}" stroke-opacity="0.45" stroke-width="1"/>
    <text x="30" y="35" text-anchor="middle" fill="{color}" font-family="Segoe UI, system-ui, sans-serif" font-size="14">{glyph}</text>
    <text x="56" y="25" fill="#94a3b8" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="11" font-weight="500">{label}</text>
    <text x="56" y="48" fill="#f8fafc" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="22" font-weight="700">{value}</text>
    <path d="{area_d}" fill="url(#sg{idx})"/>
    <path d="{line_d}" fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
  </g>"""
        )
        x += card_w + gap

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="156" viewBox="0 0 900 156" fill="none">
  <rect x="0.5" y="0.5" width="899" height="155" rx="16" fill="#090e1a" stroke="#1e293b" stroke-width="1"/>
  <text x="20" y="24" fill="#f1f5f9" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="13" font-weight="600">Profile Signal</text>
  <text x="116" y="24" fill="#64748b" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="11">Live GitHub stats · refreshed daily via Actions</text>
{''.join(card_svgs)}
</svg>
"""


def build_activity_svg(weeks: list[dict], total_contributions: int, top_langs: list[tuple[str, float, str]]) -> str:
    # Take last 44 weeks so cells are crisp and readable inside 560px panel
    recent_weeks = weeks[-44:] if len(weeks) > 44 else weeks
    max_day = max(
        (d["contributionCount"] for w in recent_weeks for d in w["contributionDays"]),
        default=1,
    )
    max_day = max(max_day, 1)

    def cell_color(c: int) -> str:
        if c == 0:
            return "#111a2e"
        ratio = c / max_day
        if ratio <= 0.25:
            return "#064e3b"
        if ratio <= 0.50:
            return "#059669"
        if ratio <= 0.75:
            return "#10b981"
        return "#34d399"

    cells = []
    month_labels = []
    seen_months = set()
    cell_size = 9.5
    cell_gap = 2.4
    start_x = 18.0
    start_y = 60.0

    for wi, w in enumerate(recent_weeks):
        wx = start_x + wi * (cell_size + cell_gap)
        days = w["contributionDays"]
        if days:
            dt = days[0]["date"]
            ym = dt[:7]
            if ym not in seen_months and wi % 3 == 0:
                seen_months.add(ym)
                mon = datetime.strptime(dt, "%Y-%m-%d").strftime("%b")
                month_labels.append(
                    f'<text x="{wx:.1f}" y="158" fill="#64748b" font-family="Segoe UI, system-ui, sans-serif" font-size="9.5">{mon}</text>'
                )
        for di, d in enumerate(days[:7]):
            wy = start_y + di * (cell_size + cell_gap)
            fill = cell_color(d["contributionCount"])
            cells.append(
                f'<rect x="{wx:.1f}" y="{wy:.1f}" width="{cell_size}" height="{cell_size}" rx="2.2" fill="{fill}"/>'
            )

    legend_colors = ["#111a2e", "#064e3b", "#059669", "#10b981", "#34d399"]
    legend = [
        '<text x="438" y="34" fill="#64748b" font-family="Segoe UI, system-ui, sans-serif" font-size="9.5">Less</text>'
    ]
    for i, lc in enumerate(legend_colors):
        legend.append(
            f'<rect x="{464 + i * 12}" y="25.5" width="9" height="9" rx="2" fill="{lc}"/>'
        )
    legend.append(
        '<text x="528" y="34" fill="#64748b" font-family="Segoe UI, system-ui, sans-serif" font-size="9.5">More</text>'
    )

    # Language Stack right panel (x=582, w=318)
    lang_rows = []
    ly = 62
    for name, pct, color in top_langs[:5]:
        bar_w = max(8.0, (pct / 100.0) * 126.0)
        safe_name = html.escape(name)
        lang_rows.append(
            f'<g transform="translate(18, {ly})">'
            f'<circle cx="5" cy="7" r="4" fill="none" stroke="{color}" stroke-width="2"/>'
            f'<text x="16" y="11" fill="#e2e8f0" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="11.5" font-weight="500">{safe_name}</text>'
            f'<text x="148" y="11" text-anchor="end" fill="#94a3b8" font-family="Consolas, monospace" font-size="10.5">{pct:.1f}%</text>'
            f'<rect x="158" y="4" width="126" height="6" rx="3" fill="#111a2e"/>'
            f'<rect x="158" y="4" width="{bar_w:.1f}" height="6" rx="3" fill="{color}"/>'
            f"</g>"
        )
        ly += 24

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="196" viewBox="0 0 900 196" fill="none">
  <!-- Left: Contribution Activity -->
  <g>
    <rect x="0.5" y="0.5" width="567" height="195" rx="16" fill="#090e1a" stroke="#1e293b" stroke-width="1"/>
    <text x="18" y="28" fill="#f1f5f9" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="13.5" font-weight="600">Contribution Activity</text>
    <text x="18" y="45" fill="#64748b" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="11">{fmt_num(total_contributions)} contributions in the last year</text>
    {''.join(legend)}
    {''.join(cells)}
    {''.join(month_labels)}
  </g>

  <!-- Right: Language Stack -->
  <g transform="translate(580, 0)">
    <rect x="0.5" y="0.5" width="319" height="195" rx="16" fill="#090e1a" stroke="#1e293b" stroke-width="1"/>
    <text x="18" y="28" fill="#f1f5f9" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="13.5" font-weight="600">Language Stack</text>
    <text x="18" y="45" fill="#64748b" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="11">Repository-weighted technologies</text>
    {''.join(lang_rows)}
  </g>
</svg>
"""


def build_repo_card_svg(
    title: str,
    desc1: str,
    desc2: str,
    accent: str,
    badge_bg: str,
    glyph: str,
    meta_left: str,
    meta_right: str,
) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="292" height="122" viewBox="0 0 292 122" fill="none">
  <rect x="0.5" y="0.5" width="291" height="121" rx="14" fill="#090e1a" stroke="#1e293b" stroke-width="1"/>
  <rect x="14" y="14" width="32" height="32" rx="8" fill="{badge_bg}" stroke="{accent}" stroke-opacity="0.5" stroke-width="1"/>
  <text x="30" y="35" text-anchor="middle" fill="{accent}" font-family="Segoe UI, system-ui, sans-serif" font-size="14">{glyph}</text>
  <text x="56" y="28" fill="#f8fafc" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="13.5" font-weight="600">{html.escape(title)}</text>
  <text x="56" y="45" fill="#94a3b8" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="10.8">{html.escape(desc1)}</text>
  <text x="16" y="72" fill="#94a3b8" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="10.8">{html.escape(desc2)}</text>
  <line x1="16" y1="88" x2="276" y2="88" stroke="#1e293b" stroke-width="1"/>
  <circle cx="21" cy="104" r="3.5" fill="{accent}"/>
  <text x="30" y="107.5" fill="#cbd5e1" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="10.5" font-weight="500">{html.escape(meta_left)}</text>
  <text x="276" y="107.5" text-anchor="end" fill="#64748b" font-family="Segoe UI, Inter, system-ui, sans-serif" font-size="10">{html.escape(meta_right)}</text>
</svg>
"""


def main() -> None:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    if not token:
        sys.exit("GITHUB_TOKEN or GH_TOKEN is required.")

    user = fetch_github_data(token)
    repos = user["repositories"]["nodes"]
    total_stars = sum(r["stargazerCount"] for r in repos)
    repo_count = user["repositories"]["totalCount"]
    followers = user["followers"]["totalCount"]
    cal = user["contributionsCollection"]["contributionCalendar"]
    total_contributions = cal["totalContributions"]
    weeks = cal["weeks"]
    weekly_totals = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]

    # Aggregate repository-weighted languages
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
    (ASSETS / "hero.svg").write_text(build_hero_svg(), encoding="utf-8")
    (ASSETS / "stats.svg").write_text(
        build_stats_svg(total_stars, total_contributions, repo_count, followers, weekly_totals),
        encoding="utf-8",
    )
    (ASSETS / "activity.svg").write_text(
        build_activity_svg(weeks, total_contributions, weighted_langs),
        encoding="utf-8",
    )
    (ASSETS / "card-zonetrading.svg").write_text(
        build_repo_card_svg(
            title="ZoneTrading",
            desc1="GPU charting & MT5 trading in Rust",
            desc2="Windows, Android, WASM · Pine v4-v6 · Zoni AI",
            accent="#10b981",
            badge_bg="#052e16",
            glyph="◈",
            meta_left=f"Rust · ★ {zt.get('stargazerCount', 0)}",
            meta_right=rel_updated(zt.get("updatedAt", "")),
        ),
        encoding="utf-8",
    )
    (ASSETS / "card-live.svg").write_text(
        build_repo_card_svg(
            title="ZoneTrading Web",
            desc1="Live WebAssembly app on Cloudflare",
            desc2="Footprint, Heatmap, Market Map & News",
            accent="#38bdf8",
            badge_bg="#082f49",
            glyph="⚡",
            meta_left="Cloudflare Workers · WASM",
            meta_right="v1.0.0 Live",
        ),
        encoding="utf-8",
    )
    (ASSETS / "card-secureqr.svg").write_text(
        build_repo_card_svg(
            title="Protected_QR",
            desc1="Copy-sensitive QR microservice",
            desc2="Deterministic 34-byte protocol · Level H",
            accent="#a855f7",
            badge_bg="#2e1065",
            glyph="⊞",
            meta_left=f"Python · ★ {qr.get('stargazerCount', 0)}",
            meta_right=rel_updated(qr.get("updatedAt", "")),
        ),
        encoding="utf-8",
    )
    print(
        f"Generated dashboard SVGs: stars={total_stars}, contributions={total_contributions}, "
        f"repos={repo_count}, followers={followers}, top_langs={[n for n, _, _ in weighted_langs]}"
    )


if __name__ == "__main__":
    main()
