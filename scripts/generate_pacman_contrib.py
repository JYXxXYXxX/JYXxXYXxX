#!/usr/bin/env python3
"""
Generates JYXxXYXxX's frameless dark & light Pac-Man contribution grid SVGs
(assets/contrib-dark.svg & assets/contrib-light.svg).

- Preserves the exact 53x7 GitHub contribution grid layout (Figure 1: 1,134 commits,
  111 active cells) via date-keyed baseline + live GitHub GraphQL overlay, so private
  contribution blocks never vanish even if anonymous GraphQL token lacks private scope.
- Renders 100% frameless on transparent background (like Platane/snk) so it blends
  seamlessly into GitHub's dark (#0d1117) and light (#ffffff) themes.
- Contrast Arcade Gold Pac-Man + 3 Colorful Ghosts (Coral, Cyan, Violet) physically
  route through every active green block and eat them cell-by-cell!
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

# Verified date-keyed snapshot of JYXxXYXxX's 1,134-contribution calendar (111 active days)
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
                "User-Agent": "JYXxXYXxX-Pacman-Contrib",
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


def build_pacman_svg(calendar: dict, dark: bool) -> str:
    weeks = calendar.get("weeks", [])[-53:]
    cols = len(weeks)

    # Exact GitHub native proportions scaled cleanly to 880px width:
    # 53 cols * 15px pitch = 795px -> centered at ox = 42.5
    ox, oy = 43.0, 22.0
    cell = 11.5
    gap = 3.5
    step = cell + gap  # 15.0px
    dur = 30.0         # Calm 30-second arcade clear + wave respawn
    EAT_END_K = 0.88

    empty_fill = "#161b22" if dark else "#ebedf0"
    empty_stroke = "#21262d" if dark else "#dfe2e5"
    # Authentic GitHub emerald contribution palette (matches Figure 1!)
    green_scale = (
        {1: "#0e4429", 2: "#006d32", 3: "#26a641", 4: "#39d353"}
        if dark
        else {1: "#9be9a8", 2: "#40c463", 3: "#30a14e", 4: "#216e39"}
    )

    valid_days = set()
    active_cells = {}  # (c, r) -> lvl 1..4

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

    # Plan an efficient left-to-right arcade sweep through ALL active green cells!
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
        # Slight leftward bias so Pac-Man clears clusters column-by-column left->right naturally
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

    # Compress collinear steps into corner points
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

    # 1. Empty base grid cells (exact calendar days only, matching Fig 1!)
    empty_rects = []
    for c in range(cols):
        for r in range(7):
            if (c, r) in valid_days:
                x, y = ox + c * step, oy + r * step
                empty_rects.append(
                    f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="2.5" fill="{empty_fill}" stroke="{empty_stroke}" stroke-width="0.6"/>'
                )

    # 2. Active green cells eaten cell-by-cell + subtle burst on high-commit cells
    green_rects = []
    sparks = []
    for (c, r), lvl in sorted(active_cells.items()):
        x, y = ox + c * step, oy + r * step
        cx, cy = cell_center(c, r)
        fill = green_scale[lvl]
        step_idx = eat_step_index.get((c, r), total_steps)
        k_eat = (step_idx / total_steps) * EAT_END_K
        k_pre = max(0.0001, k_eat - 0.0025)
        k_gone = min(0.90, k_eat + 0.0015)
        k_respawn = 0.91 + (c / max(1, cols - 1)) * 0.075
        k_back = min(0.996, k_respawn + 0.012)

        green_rects.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="2.5" fill="{fill}">'
            f'<animate attributeName="opacity" values="1;1;0;0;1;1" '
            f'keyTimes="0;{k_pre:.4f};{k_gone:.4f};{k_respawn:.4f};{k_back:.4f};1" '
            f'dur="{dur}s" repeatCount="indefinite"/></rect>'
        )

        if lvl >= 3:
            k_s1 = min(0.902, k_eat + 0.010)
            k_s2 = min(0.908, k_eat + 0.028)
            spark_col = "#FACC15" if lvl == 4 else "#38BDF8"
            sparks.append(
                f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="4" fill="none" stroke="{spark_col}" stroke-width="1.8" opacity="0">'
                f'<animate attributeName="opacity" values="0;0;0.95;0;0" keyTimes="0;{k_pre:.4f};{k_s1:.4f};{k_s2:.4f};1" dur="{dur}s" repeatCount="indefinite"/>'
                f'<animate attributeName="r" values="3;3;12;15;15" keyTimes="0;{k_pre:.4f};{k_s1:.4f};{k_s2:.4f};1" dur="{dur}s" repeatCount="indefinite"/>'
                f'</circle>'
            )

    def ghost_svg(color: str, kp: str, appear_k: str) -> str:
        return f"""
  <g>
    <animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{appear_k};{float(appear_k)+0.015:.3f};{EAT_END_K:.2f};0.905;1" dur="{dur}s" repeatCount="indefinite"/>
    <path d="M -6.8,6.8 L -6.8,-1 A 6.8,6.8 0 0,1 6.8,-1 L 6.8,6.8 L 4.2,4.4 L 1.5,6.8 L -1.5,4.4 L -4.2,6.8 Z" fill="{color}"/>
    <circle cx="-2.4" cy="-1.2" r="2.0" fill="#ffffff"/><circle cx="-1.8" cy="-1.2" r="0.95" fill="#0d1117"/>
    <circle cx="2.6" cy="-1.2" r="2.0" fill="#ffffff"/><circle cx="3.2" cy="-1.2" r="0.95" fill="#0d1117"/>
    <animateMotion dur="{dur}s" repeatCount="indefinite" calcMode="linear"
      keyPoints="{kp}" keyTimes="{kt_all}" path="{motion_path}"/>
  </g>"""

    mouth_cut = empty_fill if not dark else "#0d1117"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 148" width="880" height="148">
  <!-- Frameless 53x7 Contribution Grid (100% transparent background, blends natively into GitHub) -->
  <g>
    {''.join(empty_rects)}
  </g>
  <g>
    {''.join(green_rects)}
  </g>
  <g>
    {''.join(sparks)}
  </g>

  <!-- Contrast Arcade Gold Pac-Man (Symmetric 4-way rotation) -->
  <g>
    <animate attributeName="opacity" values="1;1;0;0;1" keyTimes="0;{EAT_END_K:.2f};0.905;0.988;1" dur="{dur}s" repeatCount="indefinite"/>
    <circle r="7.4" fill="#FACC15"/>
    <polygon points="0,0 8.5,-5.2 8.5,5.2" fill="{mouth_cut}">
      <animate attributeName="points" values="0,0 8.5,-5.5 8.5,5.5; 0,0 8.5,-0.5 8.5,0.5; 0,0 8.5,-5.5 8.5,5.5" dur="0.34s" repeatCount="indefinite"/>
    </polygon>
    <animateMotion dur="{dur}s" repeatCount="indefinite" rotate="auto" calcMode="linear"
      keyPoints="{kp_pac}" keyTimes="{kt_all}" path="{motion_path}"/>
  </g>

  <!-- 3 Contrast Ghosts chasing behind: Coral-Pink, Electric-Cyan, Neon-Violet -->
  {ghost_svg("#FF4D6D", kp_g1, "0.020")}
  {ghost_svg("#38BDF8", kp_g2, "0.040")}
  {ghost_svg("#C084FC", kp_g3, "0.060")}
</svg>
"""


def main():
    username = os.environ.get("GITHUB_REPOSITORY_OWNER", "JYXxXYXxX")
    cal = fetch_calendar(username)
    assets_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
    os.makedirs(assets_dir, exist_ok=True)

    for dark, fn in ((True, "contrib-dark.svg"), (False, "contrib-light.svg")):
        svg = build_pacman_svg(cal, dark=dark)
        ET.fromstring(svg.encode("utf-8"))
        out_p = os.path.join(assets_dir, fn)
        with open(out_p, "w", encoding="utf-8") as f:
            f.write(svg)
        print(f"Generated & XML-verified {out_p} ({len(svg)} bytes)")


if __name__ == "__main__":
    main()
