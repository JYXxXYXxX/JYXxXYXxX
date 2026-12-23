#!/usr/bin/env python3
"""
Generates JYXxXYXxX's custom Risograph Pop-Zine interactive contribution SVG
(assets/zine-contrib.svg) using 100% native SVG SMIL keyTimes animations.
Zero third-party dependencies — runs in <2s on GitHub Actions python3.
"""
import json
import math
import os
import subprocess
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

LEVEL_MAP = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}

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
                "User-Agent": "JYXxXYXxX-Zine-Generator",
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


def build_chomper_svg(calendar: dict, username: str) -> str:
    weeks = calendar.get("weeks", [])[-52:]
    total = int(calendar.get("totalContributions", 0))
    cols = len(weeks)

    real_set = {}
    for c, wk in enumerate(weeks):
        for day in wk.get("contributionDays", []):
            r = int(day.get("weekday", 0))
            lvl = LEVEL_MAP.get(day.get("contributionLevel", "NONE"), 0)
            if lvl > 0:
                real_set[(c, r)] = lvl

    ox, oy = 44.0, 74.0
    step = 15.2
    cell = 11.4
    dur = 22.0  # Calm 22-second loop: 0..86% chomp feast, 90..98% ink-roller reprint!
    EAT_END_K = 0.86

    # If real active commit days are still sparse (< 24), scatter colorful mini
    # Risograph ink-cubes across the 52-week sheet so the full board has lively
    # multi-color block-eating action right from day one!
    pellets = {}
    if len(real_set) < 24:
        seed_coords = [
            (2, 1, "#0038ff"), (5, 4, "#ff2a6d"), (8, 2, "#c8ff00"),
            (11, 5, "#0038ff"), (14, 1, "#ff2a6d"), (17, 3, "#c8ff00"),
            (20, 5, "#0038ff"), (23, 2, "#ff2a6d"), (26, 4, "#c8ff00"),
            (29, 1, "#0038ff"), (32, 5, "#ff2a6d"), (35, 2, "#c8ff00"),
            (38, 4, "#0038ff"), (41, 1, "#ff2a6d"), (44, 3, "#c8ff00"),
            (49, 2, "#0038ff"), (50, 5, "#ff2a6d"),
        ]
        for pc, pr, pcol in seed_coords:
            if pc < cols and (pc, pr) not in real_set:
                pellets[(pc, pr)] = pcol

    # Cap total targets to ~48 highest/most spread if user has hundreds of active days,
    # keeping path clean and pacing relaxed
    if len(real_set) > 48:
        sorted_real = sorted(real_set.items(), key=lambda kv: (-kv[1], kv[0][0]))[:48]
        target_real = {k for k, _ in sorted_real}
    else:
        target_real = set(real_set.keys())

    unvisited = set(target_real) | set(pellets.keys())
    cur = (0, 1)
    expanded_cells = [cur]
    eat_step_index = {}

    while unvisited:
        nxt = min(unvisited, key=lambda p: abs(p[0] - cur[0]) + abs(p[1] - cur[1]))
        unvisited.remove(nxt)
        c0, r0 = cur
        c1, r1 = nxt
        dc = 1 if c1 > c0 else -1
        while c0 != c1:
            c0 += dc
            expanded_cells.append((c0, r0))
            if (c0, r0) in unvisited:
                unvisited.remove((c0, r0))
            if ((c0, r0) in real_set or (c0, r0) in pellets) and (c0, r0) not in eat_step_index:
                eat_step_index[(c0, r0)] = len(expanded_cells) - 1
        dr = 1 if r1 > r0 else -1
        while r0 != r1:
            r0 += dr
            expanded_cells.append((c0, r0))
            if (c0, r0) in unvisited:
                unvisited.remove((c0, r0))
            if ((c0, r0) in real_set or (c0, r0) in pellets) and (c0, r0) not in eat_step_index:
                eat_step_index[(c0, r0)] = len(expanded_cells) - 1
        if nxt not in eat_step_index:
            eat_step_index[nxt] = len(expanded_cells) - 1
        cur = nxt

    total_steps = max(1, len(expanded_cells) - 1)

    def cell_center(c, r):
        return ox + c * step + cell / 2.0, oy + r * step + cell / 2.0

    # Compress collinear grid steps into corner vertices
    seg_pts = [expanded_cells[0]]
    seg_indices = [0]
    for i in range(1, len(expanded_cells) - 1):
        p_prev, p_cur, p_next = expanded_cells[i - 1], expanded_cells[i], expanded_cells[i + 1]
        if (p_cur[0] - p_prev[0], p_cur[1] - p_prev[1]) != (p_next[0] - p_cur[0], p_next[1] - p_cur[1]):
            seg_pts.append(p_cur)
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

    key_points = ";".join(f"{L / tot_len:.4f}" for L in cum_len) + ";1.0000"
    key_times = ";".join(f"{(idx / total_steps) * EAT_END_K:.4f}" for idx in seg_indices) + ";1.0000"
    lag_px = 36.0
    ghost_key_points = ";".join(f"{max(0.0, L - lag_px) / tot_len:.4f}" for L in cum_len) + ";1.0000"
    ghost2_key_points = ";".join(f"{max(0.0, L - lag_px * 1.9) / tot_len:.4f}" for L in cum_len) + ";1.0000"

    static_blocks_svg = []
    edibles_svg = []
    bursts_svg = []
    grid_w = cols * step

    # Any real commit cells not on the capped tour still render permanently
    for (c, r), lvl in sorted(real_set.items()):
        if (c, r) not in eat_step_index:
            x, y = ox + c * step, oy + r * step
            fill = {1: "#ffffff", 2: "#0038ff", 3: "#c8ff00", 4: "#ff2a6d"}[lvl]
            static_blocks_svg.append(
                f'<rect x="{x+2.0:.1f}" y="{y+2.0:.1f}" width="{cell}" height="{cell}" fill="#111111"/>'
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" fill="{fill}" stroke="#111111" stroke-width="1.8"/>'
            )

    for (c, r), step_idx in sorted(eat_step_index.items()):
        x, y = ox + c * step, oy + r * step
        cx, cy = cell_center(c, r)
        k_eat = (step_idx / total_steps) * EAT_END_K
        k_pre = max(0.0001, k_eat - 0.003)
        k_gone = min(0.89, k_eat + 0.002)
        roller_k = 0.90 + (c / max(1, cols - 1)) * 0.075
        roller_done = min(0.995, roller_k + 0.012)

        anim_op = (
            f'<animate attributeName="opacity" values="1;1;0;0;1;1" '
            f'keyTimes="0;{k_pre:.4f};{k_gone:.4f};{roller_k:.4f};{roller_done:.4f};1" '
            f'dur="{dur}s" repeatCount="indefinite"/>'
        )

        if (c, r) in real_set:
            lvl = real_set[(c, r)]
            fill = {1: "#ffffff", 2: "#0038ff", 3: "#c8ff00", 4: "#ff2a6d"}[lvl]
            edibles_svg.append(
                f'<g>{anim_op}'
                f'<rect x="{x+2.2:.1f}" y="{y+2.2:.1f}" width="{cell}" height="{cell}" fill="#111111"/>'
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" fill="{fill}" stroke="#111111" stroke-width="1.8"/>'
                f'</g>'
            )
            burst_col = fill if fill != "#ffffff" else "#0038ff"
            max_r = 16
        else:
            pcol = pellets[(c, r)]
            ps = 8.4
            px0, py0 = cx - ps / 2.0, cy - ps / 2.0
            edibles_svg.append(
                f'<g>{anim_op}'
                f'<rect x="{px0+1.8:.1f}" y="{py0+1.8:.1f}" width="{ps}" height="{ps}" fill="#111111"/>'
                f'<rect x="{px0:.1f}" y="{py0:.1f}" width="{ps}" height="{ps}" fill="{pcol}" stroke="#111111" stroke-width="1.6"/>'
                f'</g>'
            )
            burst_col = pcol
            max_r = 12

        k_b1 = min(0.895, k_eat + 0.013)
        k_b2 = min(0.900, k_eat + 0.036)
        bursts_svg.append(f"""
        <g transform="translate({cx:.1f},{cy:.1f})" opacity="0">
          <animate attributeName="opacity" values="0;0;1;0;0" keyTimes="0;{k_pre:.4f};{k_b1:.4f};{k_b2:.4f};1" dur="{dur}s" repeatCount="indefinite"/>
          <circle r="{max_r}" fill="none" stroke="{burst_col}" stroke-width="2.2">
            <animate attributeName="r" values="3;3;{max_r};{max_r+3};{max_r+3}" keyTimes="0;{k_pre:.4f};{k_b1:.4f};{k_b2:.4f};1" dur="{dur}s" repeatCount="indefinite"/>
          </circle>
          <line x1="-11" y1="-11" x2="-6" y2="-6" stroke="#111111" stroke-width="2"/>
          <line x1="11" y1="-11" x2="6" y2="-6" stroke="#111111" stroke-width="2"/>
          <line x1="-11" y1="11" x2="-6" y2="6" stroke="#111111" stroke-width="2"/>
          <line x1="11" y1="11" x2="6" y2="6" stroke="#111111" stroke-width="2"/>
        </g>""")

    stamp_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 262" width="880" height="262" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace">
  <defs>
    <pattern id="risoDotsC" width="10" height="10" patternUnits="userSpaceOnUse">
      <rect width="10" height="10" fill="#f3efe6"/>
      <circle cx="2" cy="2" r="0.8" fill="#111111" opacity="0.08"/>
    </pattern>
    <pattern id="emptyTiles" x="{ox}" y="{oy}" width="{step}" height="{step}" patternUnits="userSpaceOnUse">
      <rect x="0" y="0" width="{cell}" height="{cell}" fill="#e6e0d4" stroke="#d5cec0" stroke-width="0.8"/>
    </pattern>
  </defs>

  <rect width="880" height="262" fill="url(#risoDotsC)"/>
  <rect x="16" y="10" width="848" height="202" fill="#f3efe6" stroke="#111111" stroke-width="3.5"/>

  <!-- Header + Risograph Color Calibration Bars -->
  <rect x="16" y="10" width="320" height="28" fill="#111111"/>
  <text x="176" y="29" fill="#c8ff00" font-size="12.5" font-weight="900" text-anchor="middle" letter-spacing="1.2">02 // RISO-CHOMP COMMIT PRESS</text>

  <g transform="translate(352, 16)">
    <rect x="0" width="16" height="16" fill="#e6e0d4" stroke="#111111" stroke-width="1.8"/>
    <rect x="22" width="16" height="16" fill="#ffffff" stroke="#111111" stroke-width="1.8"/>
    <rect x="44" width="16" height="16" fill="#0038ff" stroke="#111111" stroke-width="1.8"/>
    <rect x="66" width="16" height="16" fill="#c8ff00" stroke="#111111" stroke-width="1.8"/>
    <rect x="88" width="16" height="16" fill="#ff2a6d" stroke="#111111" stroke-width="1.8"/>
    <text x="114" y="12.5" fill="#111111" font-size="10.5" font-weight="900">EATS &amp; REPRINTS</text>
  </g>

  <!-- Live Eaten Progress Meter -->
  <rect x="646" y="15" width="204" height="20" fill="#ffffff" stroke="#111111" stroke-width="2"/>
  <rect x="648" y="17" width="0" height="16" fill="#c8ff00">
    <animate attributeName="width" values="0;200;200;0" keyTimes="0;{EAT_END_K:.2f};0.91;0.98" dur="{dur}s" repeatCount="indefinite"/>
  </rect>
  <text x="748" y="29" fill="#111111" font-size="10.5" font-weight="900" text-anchor="middle">HARVEST: {total} COMMITS</text>

  <!-- Empty Paper Matrix Base -->
  <rect x="{ox}" y="{oy}" width="{grid_w:.1f}" height="{7 * step:.1f}" fill="url(#emptyTiles)"/>
  <g>{''.join(static_blocks_svg)}</g>
  <g>{''.join(edibles_svg)}</g>
  <g>{''.join(bursts_svg)}</g>

  <!-- Acid-Lime Brutalist Pac-Chomper -->
  <g>
    <animate attributeName="opacity" values="1;1;0;0;1" keyTimes="0;{EAT_END_K:.2f};0.89;0.985;1" dur="{dur}s" repeatCount="indefinite"/>
    <circle r="10" fill="#c8ff00" stroke="#111111" stroke-width="2.6"/>
    <polygon points="0,0 11,-6.5 11,6.5" fill="#111111">
      <animate attributeName="points" values="0,0 11,-7 11,7; 0,0 11,-0.8 11,0.8; 0,0 11,-7 11,7" dur="0.42s" repeatCount="indefinite"/>
    </polygon>
    <circle cx="-1.5" cy="-4.5" r="2" fill="#111111"/>
    <animateMotion dur="{dur}s" repeatCount="indefinite" rotate="auto" calcMode="linear"
      keyPoints="{key_points}" keyTimes="{key_times}" path="{motion_path}"/>
  </g>

  <!-- Chasing Klein-Blue & Hot-Pink Pop Ghosts -->
  <g>
    <animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;0.03;0.05;{EAT_END_K:.2f};0.89;1" dur="{dur}s" repeatCount="indefinite"/>
    <path d="M -8.5,8.5 L -8.5,-1 A 8.5,8.5 0 0,1 8.5,-1 L 8.5,8.5 L 5,5.5 L 1.8,8.5 L -1.8,5.5 L -5,8.5 Z" fill="#0038ff" stroke="#111111" stroke-width="2.3"/>
    <circle cx="-3" cy="-1.5" r="2.4" fill="#ffffff"/><circle cx="-2.2" cy="-1.5" r="1.1" fill="#111111"/>
    <circle cx="3.2" cy="-1.5" r="2.4" fill="#ffffff"/><circle cx="4.0" cy="-1.5" r="1.1" fill="#111111"/>
    <animateMotion dur="{dur}s" repeatCount="indefinite" calcMode="linear"
      keyPoints="{ghost_key_points}" keyTimes="{key_times}" path="{motion_path}"/>
  </g>
  <g>
    <animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;0.06;0.08;{EAT_END_K:.2f};0.89;1" dur="{dur}s" repeatCount="indefinite"/>
    <path d="M -8.5,8.5 L -8.5,-1 A 8.5,8.5 0 0,1 8.5,-1 L 8.5,8.5 L 5,5.5 L 1.8,8.5 L -1.8,5.5 L -5,8.5 Z" fill="#ff2a6d" stroke="#111111" stroke-width="2.3"/>
    <circle cx="-3" cy="-1.5" r="2.4" fill="#ffffff"/><circle cx="-2.2" cy="-1.5" r="1.1" fill="#111111"/>
    <circle cx="3.2" cy="-1.5" r="2.4" fill="#ffffff"/><circle cx="4.0" cy="-1.5" r="1.1" fill="#111111"/>
    <animateMotion dur="{dur}s" repeatCount="indefinite" calcMode="linear"
      keyPoints="{ghost2_key_points}" keyTimes="{key_times}" path="{motion_path}"/>
  </g>

  <!-- RISOGRAPH INK ROLLER BAR: Sweeps across at 0.90..0.98 to reprint all eaten blocks! -->
  <g opacity="0">
    <animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;0.89;0.90;0.98;0.995" dur="{dur}s" repeatCount="indefinite"/>
    <g>
      <rect x="-8" y="{oy - 8}" width="16" height="{7 * step + 12:.1f}" fill="#ff2a6d" stroke="#111111" stroke-width="2.6"/>
      <rect x="-3" y="{oy - 4}" width="6" height="{7 * step + 4:.1f}" fill="#c8ff00"/>
      <animateTransform attributeName="transform" type="translate"
        values="{ox}; {ox}; {ox + grid_w:.1f}; {ox + grid_w:.1f}"
        keyTimes="0; 0.90; 0.98; 1" dur="{dur}s" repeatCount="indefinite"/>
    </g>
  </g>

  <!-- Bottom Zine Colophon -->
  <rect x="16" y="222" width="848" height="30" fill="#111111"/>
  <text x="32" y="241" fill="#c8ff00" font-size="11.5" font-weight="900" letter-spacing="1">COLOPHON // PRINTED AT 127.0.0.1</text>
  <text x="440" y="241" fill="#f3efe6" font-size="11.5" font-weight="bold" text-anchor="middle">ALL PERSONAL RECORDS SHREDDED · {username}</text>
  <text x="848" y="241" fill="#ff2a6d" font-size="11.5" font-weight="900" text-anchor="end">SYNC: {stamp_date}</text>
</svg>
"""


def main():
    username = os.environ.get("GITHUB_REPOSITORY_OWNER", "JYXxXYXxX")
    cal = fetch_calendar(username)
    assets_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
    os.makedirs(assets_dir, exist_ok=True)
    out_path = os.path.join(assets_dir, "zine-contrib.svg")
    svg = build_chomper_svg(cal, username)
    ET.fromstring(svg.encode("utf-8"))  # Verify valid XML before saving!
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Generated & XML-verified {out_path} ({len(svg)} bytes)")


if __name__ == "__main__":
    main()
