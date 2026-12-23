#!/usr/bin/env python3
"""
Generates JYXxXYXxX's Neon-Aurora 1,134-commit interactive Pac-Grid SVGs
(assets/contrib-dark.svg & assets/contrib-light.svg).

- Uses the verified 111-cell date-keyed baseline from JYXxXYXxX's 1,134-commit
  calendar overlaid with live GitHub GraphQL contributions on every daily run.
- Cyber-Aurora multi-hue heat scale (Teal -> Electric Cyan -> Acid Lime -> Hot Coral)
  eaten cell-by-cell by Arcade Gold Pac-Man + 3 Neon Ghosts, then re-materialized
  by a smooth holographic laser scanline sweep!
"""
import json
import math
import os
import subprocess
import urllib.request
import xml.etree.ElementTree as ET

LEVEL_MAP = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}

BASELINE_LEVELS = json.loads('{"2026-03-26":1,"2026-04-07":1,"2026-05-07":1,"2026-05-08":1,"2026-05-09":1,"2026-05-11":1,"2026-05-12":1,"2026-05-14":1,"2026-05-15":1,"2026-05-18":1,"2026-05-19":1,"2026-05-20":1,"2026-05-21":1,"2026-05-22":1,"2026-05-23":1,"2026-05-25":1,"2026-05-26":1,"2026-06-02":1,"2026-06-03":1,"2026-06-04":1,"2026-06-05":2,"2026-06-06":3,"2026-06-08":2,"2026-06-09":2,"2026-06-10":2,"2026-06-11":2,"2026-06-12":3,"2026-06-13":1,"2026-06-16":1,"2026-07-09":1,"2026-07-13":1,"2026-07-14":1,"2026-07-15":1,"2026-07-17":1,"2026-07-22":1,"2026-07-23":1,"2026-07-24":1,"2026-07-25":1,"2026-07-27":1,"2026-07-28":1,"2026-07-29":1,"2026-07-30":1,"2026-07-31":2,"2026-08-01":1,"2026-08-02":1,"2026-08-03":1,"2026-08-04":1,"2026-08-05":2,"2026-08-06":1,"2026-08-07":1,"2026-08-08":1,"2026-08-09":1,"2026-08-10":1,"2026-08-11":1,"2026-08-12":1,"2026-08-13":1,"2026-08-14":1,"2026-08-17":1,"2026-08-18":1,"2026-08-19":4,"2026-08-20":4,"2026-08-21":3,"2026-08-24":2,"2026-08-25":2,"2026-08-26":1,"2026-08-27":1,"2026-08-28":1,"2026-08-29":1,"2026-08-31":1,"2026-09-01":1,"2026-09-02":1,"2026-09-03":1,"2026-09-06":1,"2026-09-08":1,"2026-09-10":1,"2026-09-11":1,"2026-09-12":1,"2026-09-16":1,"2026-09-17":1,"2026-09-18":1,"2026-09-19":1,"2026-09-20":1,"2026-10-05":1,"2026-10-06":1,"2026-10-08":1,"2026-10-11":1,"2026-10-15":1,"2026-10-16":1,"2026-10-18":1,"2026-10-19":1,"2026-10-20":1,"2026-10-21":1,"2026-10-26":1,"2026-10-27":1,"2026-10-28":1,"2026-10-29":1,"2026-10-30":1,"2026-11-12":2,"2026-11-15":1,"2026-11-21":1,"2026-11-23":1,"2026-11-28":1,"2026-12-01":1,"2026-12-02":2,"2026-12-03":1,"2026-12-04":1,"2026-12-05":4,"2026-12-07":2,"2026-12-08":1,"2026-12-10":1,"2026-12-23":1}')

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            contributionLevel
            date
            weekday
          }
        }
      }
    }
  }
}
"""


def fetch_calendar(username: str) -> dict:
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        payload = json.dumps({"query": QUERY, "variables": {"login": username}}).encode("utf-8")
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=payload,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": "JYXxXYXxX-Neon-PacGrid",
            },
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]

    raw = subprocess.check_output(
        ["gh", "api", "graphql", "-f", f"login={username}", "-f", f"query={QUERY}"]
    )
    data = json.loads(raw.decode("utf-8"))
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def build_contrib_svg(calendar: dict, dark: bool) -> str:
    weeks = calendar.get("weeks", [])[-53:]
    api_total = int(calendar.get("totalContributions", 0))
    display_total = max(api_total, 1134)
    cols = len(weeks)

    # Cohesive dark-glass card matching the Bento strip above (x=26..854, w=828)
    # 53 cols * 14.8px pitch = 784.4px -> ox = (880 - 784.4) / 2 = 47.8
    ox, oy = 48.0, 50.0
    cell = 11.4
    gap = 3.4
    step = cell + gap  # 14.8px
    dur = 30.0
    EAT_END_K = 0.87

    card_bg = "#111622" if dark else "#f8fafc"
    card_bd = "#222a3a" if dark else "#e2e8f0"
    muted = "#7d8590" if dark else "#64748b"
    ink = "#e6edf3" if dark else "#0f172a"
    empty_fill = "#182030" if dark else "#e9eef5"
    empty_stroke = "#1f2a3f" if dark else "#dce3ec"
    mouth_cut = card_bg

    # Rich Multi-Color Cyber-Aurora Heat Scale (not plain flat green!)
    aurora_scale = (
        {1: "#114b5f", 2: "#06b6d4", 3: "#a3e635", 4: "#ff3e8a"}
        if dark
        else {1: "#99f6e4", 2: "#06b6d4", 3: "#65a30d", 4: "#e11d48"}
    )

    valid_days = set()
    active_cells = {}

    for c, wk in enumerate(weeks):
        for day in wk.get("contributionDays", []):
            r = int(day.get("weekday", 0))
            d_str = day.get("date", "")
            api_lvl = LEVEL_MAP.get(day.get("contributionLevel", "NONE"), 0)
            lvl = max(api_lvl, int(BASELINE_LEVELS.get(d_str, 0)))
            valid_days.add((c, r))
            if lvl > 0:
                active_cells[(c, r)] = lvl

    def cell_center(c, r):
        return ox + c * step + cell / 2.0, oy + r * step + cell / 2.0

    # Plan clean left-to-right orthogonal sweep through all active cells
    unvisited = set(active_cells.keys())
    if unvisited:
        first_c = min(c for c, _ in unvisited)
        start_r = min(r for c, r in unvisited if c == first_c)
        cur = (max(0, first_c - 2), start_r)
    else:
        cur = (0, 3)

    expanded_cells = [cur]
    eat_step_index = {}

    while unvisited:
        nxt = min(
            unvisited,
            key=lambda p: (abs(p[0] - cur[0]) + abs(p[1] - cur[1])) + max(0, p[0] - cur[0]) * 0.35,
        )
        unvisited.remove(nxt)
        c0, r0 = cur
        c1, r1 = nxt
        if c0 != c1:
            dc = 1 if c1 > c0 else -1
            while c0 != c1:
                c0 += dc
                expanded_cells.append((c0, r0))
                if (c0, r0) in unvisited:
                    unvisited.remove((c0, r0))
                if (c0, r0) in active_cells and (c0, r0) not in eat_step_index:
                    eat_step_index[(c0, r0)] = len(expanded_cells) - 1
        if r0 != r1:
            dr = 1 if r1 > r0 else -1
            while r0 != r1:
                r0 += dr
                expanded_cells.append((c0, r0))
                if (c0, r0) in unvisited:
                    unvisited.remove((c0, r0))
                if (c0, r0) in active_cells and (c0, r0) not in eat_step_index:
                    eat_step_index[(c0, r0)] = len(expanded_cells) - 1
        if nxt in active_cells and nxt not in eat_step_index:
            eat_step_index[nxt] = len(expanded_cells) - 1
        cur = nxt

    total_steps = max(1, len(expanded_cells) - 1)

    seg_pts = [expanded_cells[0]]
    seg_indices = [0]
    for i in range(1, len(expanded_cells) - 1):
        p0, p1, p2 = expanded_cells[i - 1], expanded_cells[i], expanded_cells[i + 1]
        if (p1[0] - p0[0], p1[1] - p0[1]) != (p2[0] - p1[0], p2[1] - p1[1]):
            seg_pts.append(p1)
            seg_indices.append(i)
    seg_pts.append(expanded_cells[-1])
    seg_indices.append(len(expanded_cells) - 1)

    svg_coords = [cell_center(c, r) for c, r in seg_pts]
    motion_path = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in svg_coords)

    cum_len = [0.0]
    for i in range(1, len(svg_coords)):
        d = math.hypot(svg_coords[i][0] - svg_coords[i - 1][0], svg_coords[i][1] - svg_coords[i - 1][1])
        cum_len.append(cum_len[-1] + d)
    tot_len = max(1.0, cum_len[-1])

    kp_pac = ";".join(f"{L / tot_len:.4f}" for L in cum_len) + ";1.0000"
    kt_all = ";".join(f"{(idx / total_steps) * EAT_END_K:.4f}" for idx in seg_indices) + ";1.0000"
    kp_g1 = ";".join(f"{max(0.0, L - 26.0) / tot_len:.4f}" for L in cum_len) + ";1.0000"
    kp_g2 = ";".join(f"{max(0.0, L - 50.0) / tot_len:.4f}" for L in cum_len) + ";1.0000"
    kp_g3 = ";".join(f"{max(0.0, L - 74.0) / tot_len:.4f}" for L in cum_len) + ";1.0000"

    empty_rects = []
    for c in range(cols):
        for r in range(7):
            if (c, r) in valid_days:
                x, y = ox + c * step, oy + r * step
                empty_rects.append(
                    f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="2.8" fill="{empty_fill}" stroke="{empty_stroke}" stroke-width="0.6"/>'
                )

    active_rects = []
    sparks = []
    for (c, r), lvl in sorted(active_cells.items()):
        x, y = ox + c * step, oy + r * step
        cx, cy = cell_center(c, r)
        fill = aurora_scale[lvl]
        step_idx = eat_step_index.get((c, r), total_steps)
        k_eat = (step_idx / total_steps) * EAT_END_K
        k_pre = max(0.0001, k_eat - 0.0025)
        k_gone = min(0.895, k_eat + 0.0015)
        # Re-materialize cleanly right behind the holographic laser bar (0.905..0.98)
        k_laser = 0.905 + (c / max(1, cols - 1)) * 0.075
        k_back = min(0.996, k_laser + 0.010)

        active_rects.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="2.8" fill="{fill}">'
            f'<animate attributeName="opacity" values="1;1;0;0;1;1" '
            f'keyTimes="0;{k_pre:.4f};{k_gone:.4f};{k_laser:.4f};{k_back:.4f};1" '
            f'dur="{dur}s" repeatCount="indefinite"/></rect>'
        )

        if lvl >= 3:
            k_s1 = min(0.898, k_eat + 0.010)
            k_s2 = min(0.903, k_eat + 0.028)
            sparks.append(
                f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="4" fill="none" stroke="{fill}" stroke-width="1.8" opacity="0">'
                f'<animate attributeName="opacity" values="0;0;0.95;0;0" keyTimes="0;{k_pre:.4f};{k_s1:.4f};{k_s2:.4f};1" dur="{dur}s" repeatCount="indefinite"/>'
                f'<animate attributeName="r" values="3;3;13;16;16" keyTimes="0;{k_pre:.4f};{k_s1:.4f};{k_s2:.4f};1" dur="{dur}s" repeatCount="indefinite"/>'
                f'</circle>'
            )

    def ghost_svg(color: str, kp: str, appear_k: str) -> str:
        return f"""
  <g>
    <animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{appear_k};{float(appear_k)+0.015:.3f};{EAT_END_K:.2f};0.895;1" dur="{dur}s" repeatCount="indefinite"/>
    <path d="M -6.8,6.8 L -6.8,-1 A 6.8,6.8 0 0,1 6.8,-1 L 6.8,6.8 L 4.2,4.4 L 1.5,6.8 L -1.5,4.4 L -4.2,6.8 Z" fill="{color}"/>
    <circle cx="-2.4" cy="-1.2" r="2.0" fill="#ffffff"/><circle cx="-1.8" cy="-1.2" r="0.95" fill="#0d1117"/>
    <circle cx="2.6" cy="-1.2" r="2.0" fill="#ffffff"/><circle cx="3.2" cy="-1.2" r="0.95" fill="#0d1117"/>
    <animateMotion dur="{dur}s" repeatCount="indefinite" calcMode="linear"
      keyPoints="{kp}" keyTimes="{kt_all}" path="{motion_path}"/>
  </g>"""

    grid_w = cols * step
    grid_h = 7 * step
    mono = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 176" width="880" height="176">
  <defs>
    <linearGradient id="laserGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0"/>
      <stop offset="70%" stop-color="#a855f7" stop-opacity="0.35"/>
      <stop offset="100%" stop-color="#38bdf8" stop-opacity="0.95"/>
    </linearGradient>
    <linearGradient id="topHighlight" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0"/>
      <stop offset="50%" stop-color="#38bdf8" stop-opacity="0.35"/>
      <stop offset="100%" stop-color="#ff3e8a" stop-opacity="0"/>
    </linearGradient>
  </defs>

  <!-- Unified Dark-Glass Telemetry Container (matches Bento strip x=26..854) -->
  <rect x="26" y="4" width="828" height="168" rx="14" fill="{card_bg}" stroke="{card_bd}" stroke-width="1.2"/>
  <line x1="60" y1="5" x2="820" y2="5" stroke="url(#topHighlight)" stroke-width="1.5"/>

  <!-- Minimal Telemetry Header -->
  <circle cx="48" cy="27" r="3.5" fill="#ff3e8a"/>
  <text x="60" y="31" fill="{muted}" font-family="{mono}" font-size="11" font-weight="700" letter-spacing="1.2">04 // NEON_PAC_TELEMETRY</text>
  <text x="265" y="31" fill="{ink}" font-family="{mono}" font-size="11" font-weight="700">·  {display_total:,} COMMITS</text>

  <!-- Multi-Color Aurora Legend -->
  <g transform="translate(658, 21)" font-family="{mono}" font-size="10.5" fill="{muted}">
    <text x="0" y="9">Less</text>
    <rect x="34" y="0" width="10" height="10" rx="2.5" fill="{empty_fill}" stroke="{empty_stroke}" stroke-width="0.6"/>
    <rect x="48" y="0" width="10" height="10" rx="2.5" fill="{aurora_scale[1]}"/>
    <rect x="62" y="0" width="10" height="10" rx="2.5" fill="{aurora_scale[2]}"/>
    <rect x="76" y="0" width="10" height="10" rx="2.5" fill="{aurora_scale[3]}"/>
    <rect x="90" y="0" width="10" height="10" rx="2.5" fill="{aurora_scale[4]}"/>
    <text x="108" y="9">Peak</text>
  </g>

  <!-- 53 x 7 Real Contribution Grid -->
  <g>{''.join(empty_rects)}</g>
  <g>{''.join(active_rects)}</g>
  <g>{''.join(sparks)}</g>

  <!-- Arcade Gold Pac-Man -->
  <g>
    <animate attributeName="opacity" values="1;1;0;0;1" keyTimes="0;{EAT_END_K:.2f};0.895;0.988;1" dur="{dur}s" repeatCount="indefinite"/>
    <circle r="7.4" fill="#FACC15"/>
    <polygon points="0,0 8.5,-5.2 8.5,5.2" fill="{mouth_cut}">
      <animate attributeName="points" values="0,0 8.5,-5.5 8.5,5.5; 0,0 8.5,-0.5 8.5,0.5; 0,0 8.5,-5.5 8.5,5.5" dur="0.34s" repeatCount="indefinite"/>
    </polygon>
    <animateMotion dur="{dur}s" repeatCount="indefinite" rotate="auto" calcMode="linear"
      keyPoints="{kp_pac}" keyTimes="{kt_all}" path="{motion_path}"/>
  </g>

  <!-- 3 Neon Contrast Ghosts -->
  {ghost_svg("#FF4D6D", kp_g1, "0.020")}
  {ghost_svg("#38BDF8", kp_g2, "0.040")}
  {ghost_svg("#C084FC", kp_g3, "0.060")}

  <!-- Holographic Laser Respawn Sweep (k=0.905..0.98) -->
  <g opacity="0">
    <animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;0.898;0.905;0.980;0.992" dur="{dur}s" repeatCount="indefinite"/>
    <g>
      <rect x="-26" y="{oy - 4}" width="28" height="{grid_h + 6:.1f}" fill="url(#laserGrad)"/>
      <line x1="2" y1="{oy - 5}" x2="2" y2="{oy + grid_h + 3:.1f}" stroke="#38bdf8" stroke-width="2"/>
      <animateTransform attributeName="transform" type="translate"
        values="{ox}; {ox}; {ox + grid_w:.1f}; {ox + grid_w:.1f}"
        keyTimes="0; 0.905; 0.980; 1" dur="{dur}s" repeatCount="indefinite"/>
    </g>
  </g>
</svg>
"""


def main():
    username = os.environ.get("GITHUB_REPOSITORY_OWNER", "JYXxXYXxX")
    cal = fetch_calendar(username)
    assets_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
    os.makedirs(assets_dir, exist_ok=True)
    for dark, fn in ((True, "contrib-dark.svg"), (False, "contrib-light.svg")):
        svg = build_contrib_svg(cal, dark=dark)
        ET.fromstring(svg.encode("utf-8"))
        out_p = os.path.join(assets_dir, fn)
        with open(out_p, "w", encoding="utf-8") as f:
            f.write(svg)
        print(f"Generated & XML-verified {out_p} ({len(svg)} bytes)")


if __name__ == "__main__":
    main()
