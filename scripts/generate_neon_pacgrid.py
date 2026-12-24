#!/usr/bin/env python3
"""
Generates JYXxXYXxX's Cyber-Prism Neon-Aurora 1,134+-commit interactive Pac-Grid SVGs
(assets/telemetry-dark.svg & assets/telemetry-light.svg) with a real-time synchronized
segmented neon harvest progress bar and live percentage readout.
"""
from collections import deque
import heapq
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

# Preserve date-keyed baseline (loaded from existing script or inline snapshot)
BASELINE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "baseline_dates.json")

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


def load_baseline() -> dict:
    if os.path.exists(BASELINE_PATH):
        with open(BASELINE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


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
                "User-Agent": "JYXxXYXxX-CyberPrism-PacGrid",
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


def build_contrib_svg(calendar: dict, dark: bool, baseline_levels: dict) -> str:
    weeks = calendar.get("weeks", [])[-53:]
    api_total = int(calendar.get("totalContributions", 0))
    display_total = max(api_total, 1134)
    cols = len(weeks)

    ox, oy = 58.0, 56.0
    cell = 11.2
    gap = 3.4
    step = cell + gap
    dur = 36.0
    EAT_END_K = 0.87

    card_bg = "#111622" if dark else "#f8fafc"
    card_bd = "#222a3a" if dark else "#cbd5e1"
    c_cyan = "#38bdf8" if dark else "#0284c7"
    c_lime = "#a3e635" if dark else "#4d7c0f"
    c_coral = "#ff3e8a" if dark else "#e11d48"
    c_violet = "#a855f7" if dark else "#7c3aed"
    pac_stroke = "none" if dark else "#b45309"
    muted = "#7d8590" if dark else "#64748b"
    ink = "#e6edf3" if dark else "#0f172a"
    empty_fill = "#182030" if dark else "#e9eef5"
    empty_stroke = "#1f2a3f" if dark else "#dce3ec"
    track_bg = "#161d2d" if dark else "#e2e8f0"
    track_bd = "#25314a" if dark else "#cbd5e1"
    mouth_cut = card_bg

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
            lvl = max(api_lvl, int(baseline_levels.get(d_str, 0)))
            valid_days.add((c, r))
            if lvl > 0:
                active_cells[(c, r)] = lvl

    def cell_center(c, r):
        return ox + c * step + cell / 2.0, oy + r * step + cell / 2.0

    # --------------------------------------------------------------------------
    # STRICT TIER-BY-TIER OBSTACLE-AVOIDING PATHFINDING (L1 -> L2 -> L3 -> L4)
    # Eats lightest cells first, dodging darker/higher-tier cells until their turn!
    # --------------------------------------------------------------------------
    def find_path(start, target, blocked):
        """Shortest grid path avoiding blocked higher-tier cells (fallback: min crossings)."""
        # Fast unweighted BFS avoiding blocked cells
        q = deque([start])
        prev = {start: None}
        while q:
            u = q.popleft()
            if u == target:
                path = []
                while u is not None:
                    path.append(u)
                    u = prev[u]
                return list(reversed(path))[1:]
            uc, ur = u
            for nc, nr in ((uc + 1, ur), (uc - 1, ur), (uc, ur + 1), (uc, ur - 1)):
                if 0 <= nc < cols and 0 <= nr < 7 and (nc, nr) not in prev:
                    if (nc, nr) not in blocked or (nc, nr) == target:
                        prev[(nc, nr)] = u
                        q.append((nc, nr))

        # Fallback Dijkstra if target is completely walled in by higher-tier cells
        pq = [(0, 0, start)]
        best = {start: (0, 0)}
        prev = {start: None}
        while pq:
            cross, dist, u = heapq.heappop(pq)
            if u == target:
                path = []
                while u is not None:
                    path.append(u)
                    u = prev[u]
                return list(reversed(path))[1:]
            if (cross, dist) > best.get(u, (10**9, 10**9)):
                continue
            uc, ur = u
            for nc, nr in ((uc + 1, ur), (uc - 1, ur), (uc, ur + 1), (uc, ur - 1)):
                if 0 <= nc < cols and 0 <= nr < 7:
                    v = (nc, nr)
                    ncross = cross + (1 if (v in blocked and v != target) else 0)
                    cand = (ncross, dist + 1)
                    if cand < best.get(v, (10**9, 10**9)):
                        best[v] = cand
                        prev[v] = u
                        heapq.heappush(pq, (ncross, dist + 1, v))
        return []

    tier_buckets = {1: set(), 2: set(), 3: set(), 4: set()}
    for pos, lvl in active_cells.items():
        tier_buckets[lvl].add(pos)

    # Start near the leftmost Level-1 cell (or earliest active cell)
    first_tier = next((t for t in (1, 2, 3, 4) if tier_buckets[t]), None)
    if first_tier is not None:
        first_c = min(c for c, _ in tier_buckets[first_tier])
        start_r = min(r for c, r in tier_buckets[first_tier] if c == first_c)
        cur = (max(0, first_c - 2), start_r)
    else:
        cur = (0, 3)

    expanded_cells = [cur]
    eat_step_index = {}

    for tier in (1, 2, 3, 4):
        remaining_in_tier = set(tier_buckets[tier])
        # Higher tiers remain untouched obstacles until their own stage!
        higher_obstacles = set()
        for ht in range(tier + 1, 5):
            higher_obstacles |= tier_buckets[ht]

        while remaining_in_tier:
            # Pick nearest unvisited cell in current tier (slight L->R flow)
            nxt = min(
                remaining_in_tier,
                key=lambda p: (abs(p[0] - cur[0]) + abs(p[1] - cur[1])) + max(0, p[0] - cur[0]) * 0.25,
            )
            step_path = find_path(cur, nxt, higher_obstacles)
            for cell_pos in step_path:
                expanded_cells.append(cell_pos)
                if cell_pos in remaining_in_tier:
                    remaining_in_tier.remove(cell_pos)
                    eat_step_index[cell_pos] = len(expanded_cells) - 1
            if nxt in remaining_in_tier:
                remaining_in_tier.remove(nxt)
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
                    f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="2.4" fill="{empty_fill}" stroke="{empty_stroke}" stroke-width="0.6"/>'
                )

    active_rects = []
    sparks = []
    eat_times_sorted = []
    for (c, r), lvl in sorted(active_cells.items()):
        x, y = ox + c * step, oy + r * step
        cx, cy = cell_center(c, r)
        fill = aurora_scale[lvl]
        step_idx = eat_step_index.get((c, r), total_steps)
        k_eat = (step_idx / total_steps) * EAT_END_K
        eat_times_sorted.append(k_eat)
        k_pre = max(0.0001, k_eat - 0.0025)
        k_gone = min(0.895, k_eat + 0.0015)
        k_laser = 0.905 + (c / max(1, cols - 1)) * 0.075
        k_back = min(0.996, k_laser + 0.010)

        active_rects.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="2.4" fill="{fill}">'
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

    # --------------------------------------------------------------------------
    # REAL-TIME SYNCHRONIZED PROGRESS BAR (tracks actual eaten blocks!)
    # --------------------------------------------------------------------------
    eat_times_sorted.sort()
    n_eat = max(1, len(eat_times_sorted))
    bar_x = 108.0
    bar_y = 174.0
    bar_w = 620.0
    bar_h = 8.0

    # Sample ~28 monotonically increasing keyTimes from actual eaten block milestones
    pb_kt = [0.0]
    pb_w = [0.0]
    pb_tip = [bar_x]
    sample_count = min(28, n_eat)
    for s in range(1, sample_count + 1):
        idx = int(round((s / sample_count) * (n_eat - 1)))
        k_val = eat_times_sorted[idx]
        frac = (idx + 1) / n_eat
        if k_val > pb_kt[-1] + 0.004:
            pb_kt.append(k_val)
            w_cur = bar_w * frac
            pb_w.append(w_cur)
            pb_tip.append(bar_x + w_cur)

    # Hold 100% until laser starts at 0.905, then smoothly drain back to 0% by 0.980!
    if pb_kt[-1] < 0.895:
        pb_kt.append(0.905)
        pb_w.append(bar_w)
        pb_tip.append(bar_x + bar_w)
    pb_kt.extend([0.980, 1.0])
    pb_w.extend([0.0, 0.0])
    pb_tip.extend([bar_x, bar_x])

    pb_kt_str = ";".join(f"{k:.4f}" for k in pb_kt)
    pb_w_str = ";".join(f"{w:.1f}" for w in pb_w)
    pb_tip_str = ";".join(f"{x:.1f}" for x in pb_tip)

    # Discrete live percentage readout synced to actual 10% eaten milestones (0% -> 100%)
    pct_milestones = []
    pct_labels = [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
    milestone_ks = [0.0]
    for p in pct_labels[1:]:
        idx = min(n_eat - 1, max(0, int(round((p / 100.0) * n_eat)) - 1))
        k_val = eat_times_sorted[idx]
        if k_val <= milestone_ks[-1]:
            k_val = min(0.895, milestone_ks[-1] + 0.005)
        milestone_ks.append(k_val)

    for i, pct in enumerate(pct_labels):
        k_on = milestone_ks[i]
        k_off = milestone_ks[i + 1] if i + 1 < len(pct_labels) else 0.905
        col_txt = c_lime if pct == 100 else (c_cyan if pct >= 50 else muted)
        if i == 0:
            vals = "1;0;0"
            kts = f"0;{k_off:.4f};1"
        else:
            vals = "0;1;0;0"
            kts = f"0;{k_on:.4f};{k_off:.4f};1"
        pct_milestones.append(
            f'<text x="768" y="182" fill="{col_txt}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" '
            f'font-size="10.5" font-weight="800" text-anchor="end" opacity="0">'
            f'<animate attributeName="opacity" calcMode="discrete" values="{vals}" keyTimes="{kts}" dur="{dur}s" repeatCount="indefinite"/>'
            f'{pct:02d}%</text>'
        )

    # Subtle segmented gauge dividers across the 602px bar (every 20px)
    seg_ticks = "".join(
        f'<line x1="{bar_x + dx:.1f}" y1="{bar_y}" x2="{bar_x + dx:.1f}" y2="{bar_y + bar_h}" stroke="{card_bg}" stroke-width="1.4" opacity="0.85"/>'
        for dx in range(20, int(bar_w), 20)
    )

    # Compute subtle month markers along top of the 53-week grid
    MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    month_labels_svg = []
    last_m = None
    last_x = -999.0
    for c, wk in enumerate(weeks):
        days_in_wk = wk.get("contributionDays", [])
        if not days_in_wk:
            continue
        d_str = days_in_wk[0].get("date", "")
        if len(d_str) >= 7:
            m_idx = int(d_str[5:7]) - 1
            mx = ox + c * step
            if m_idx != last_m and (mx - last_x) >= 34:
                month_labels_svg.append(
                    f'<text x="{mx:.1f}" y="{oy - 7:.1f}" fill="{muted}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="8.6" opacity="0.78">{MONTH_NAMES[m_idx]}</text>'
                )
                last_m = m_idx
                last_x = mx

    # Compute live tier-stage badge transitions synced to actual L1->L2->L3->L4 eat windows!
    tier_ks = {}
    for lvl_i in (1, 2, 3, 4):
        lks = [
            (eat_step_index[pos] / total_steps) * EAT_END_K
            for pos, lv in active_cells.items()
            if lv == lvl_i and pos in eat_step_index
        ]
        if lks:
            tier_ks[lvl_i] = (min(lks), max(lks))

    tier_badge_specs = [
        (1, "STAGE 1/4 · TEAL", c_cyan),
        (2, "STAGE 2/4 · CYAN", "#06b6d4" if dark else "#0284c7"),
        (3, "STAGE 3/4 · LIME", c_lime),
        (4, "STAGE 4/4 · PEAK", c_coral),
    ]
    tier_badges_svg = []
    present_tiers = [t for t in tier_badge_specs if t[0] in tier_ks]
    for idx_t, (lv, label_t, col_t) in enumerate(present_tiers):
        k_start = 0.0 if idx_t == 0 else tier_ks[lv][0]
        k_end = tier_ks[present_tiers[idx_t + 1][0]][0] if idx_t + 1 < len(present_tiers) else 0.905
        if idx_t == 0:
            vals, kts = "1;0;0", f"0;{k_end:.4f};1"
        else:
            vals, kts = "0;1;0;0", f"0;{k_start:.4f};{k_end:.4f};1"
        tier_badges_svg.append(
            f'<g opacity="0"><animate attributeName="opacity" calcMode="discrete" values="{vals}" keyTimes="{kts}" dur="{dur}s" repeatCount="indefinite"/>'
            f'<rect x="412" y="16" width="138" height="17" rx="4" fill="{empty_fill}" stroke="{col_t}" stroke-width="0.85"/>'
            f'<text x="481" y="27.5" fill="{col_t}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="8.8" font-weight="800" text-anchor="middle" letter-spacing="0.6">{label_t}</text></g>'
        )
    tier_badges_svg.append(
        f'<g opacity="0"><animate attributeName="opacity" calcMode="discrete" values="0;1;0" keyTimes="0;0.905;0.99" dur="{dur}s" repeatCount="indefinite"/>'
        f'<rect x="412" y="16" width="138" height="17" rx="4" fill="{empty_fill}" stroke="#38bdf8" stroke-width="0.85"/>'
        f'<text x="481" y="27.5" fill="#38bdf8" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="8.8" font-weight="800" text-anchor="middle" letter-spacing="0.6">LASER // REPRINT</text></g>'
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

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 206" width="880" height="206">
  <defs>
    <linearGradient id="laserGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0"/>
      <stop offset="70%" stop-color="#a855f7" stop-opacity="0.35"/>
      <stop offset="100%" stop-color="#38bdf8" stop-opacity="0.95"/>
    </linearGradient>
    <linearGradient id="topHighlight" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0"/>
      <stop offset="50%" stop-color="#38bdf8" stop-opacity="0.4"/>
      <stop offset="100%" stop-color="#ff3e8a" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="progGrad" gradientUnits="userSpaceOnUse" x1="{bar_x}" y1="0" x2="{bar_x + bar_w}" y2="0">
      <stop offset="0%" stop-color="#06b6d4"/>
      <stop offset="38%" stop-color="#a855f7"/>
      <stop offset="72%" stop-color="#a3e635"/>
      <stop offset="100%" stop-color="#ff3e8a"/>
    </linearGradient>
    <clipPath id="barClip">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="3"/>
    </clipPath>
  </defs>

  <!-- Micro-Chamfered Dark-Glass Telemetry Frame (x=26..854, y=4..194) -->
  <polygon points="36,4 844,4 854,14 854,192 844,202 36,202 26,192 26,14" fill="{card_bg}" stroke="{card_bd}" stroke-width="1.2"/>
  <line x1="60" y1="5" x2="820" y2="5" stroke="url(#topHighlight)" stroke-width="1.4"/>
  <!-- Corner accent brackets -->
  <g fill="none" stroke-width="1.5" stroke-linecap="square">
    <path d="M 26,24 L 26,14 L 36,4 L 46,4" stroke="#38bdf8"/>
    <path d="M 834,4 L 844,4 L 854,14 L 854,24" stroke="#ff3e8a"/>
    <path d="M 26,182 L 26,192 L 36,202 L 46,202" stroke="#a855f7"/>
    <path d="M 834,202 L 844,202 L 854,192 L 854,182" stroke="#a3e635"/>
  </g>

  <circle cx="48" cy="26" r="3.5" fill="#ff3e8a"/>
  <text x="60" y="30" fill="{muted}" font-family="{mono}" font-size="11" font-weight="700" letter-spacing="1.2">05 // NEON_PAC_TELEMETRY</text>
  <text x="265" y="30" fill="{ink}" font-family="{mono}" font-size="11" font-weight="700">·  {display_total:,} COMMITS</text>
  {"".join(tier_badges_svg)}
  <g>{"".join(month_labels_svg)}</g>
  <g font-family="{mono}" font-size="8.2" fill="{muted}" opacity="0.72" text-anchor="end">
    <text x="{ox - 7:.1f}" y="{oy + 1*step + 9:.1f}">Mon</text>
    <text x="{ox - 7:.1f}" y="{oy + 3*step + 9:.1f}">Wed</text>
    <text x="{ox - 7:.1f}" y="{oy + 5*step + 9:.1f}">Fri</text>
  </g>

  <g transform="translate(658, 20)" font-family="{mono}" font-size="10.5" fill="{muted}">
    <text x="0" y="9">Less</text>
    <rect x="34" y="0" width="10" height="10" rx="2.2" fill="{empty_fill}" stroke="{empty_stroke}" stroke-width="0.6"/>
    <rect x="48" y="0" width="10" height="10" rx="2.2" fill="{aurora_scale[1]}"/>
    <rect x="62" y="0" width="10" height="10" rx="2.2" fill="{aurora_scale[2]}"/>
    <rect x="76" y="0" width="10" height="10" rx="2.2" fill="{aurora_scale[3]}"/>
    <rect x="90" y="0" width="10" height="10" rx="2.2" fill="{aurora_scale[4]}"/>
    <text x="108" y="9">Peak</text>
  </g>

  <g>{''.join(empty_rects)}</g>
  <g>{''.join(active_rects)}</g>
  <g>{''.join(sparks)}</g>

  <!-- Arcade Gold Pac-Man -->
  <g>
    <animate attributeName="opacity" values="1;1;0;0;1" keyTimes="0;{EAT_END_K:.2f};0.895;0.988;1" dur="{dur}s" repeatCount="indefinite"/>
    <circle r="7.4" fill="#FACC15" stroke="{pac_stroke}" stroke-width="1"/>
    <polygon points="0,0 8.5,-5.2 8.5,5.2" fill="{mouth_cut}">
      <animate attributeName="points" values="0,0 8.5,-5.5 8.5,5.5; 0,0 8.5,-0.5 8.5,0.5; 0,0 8.5,-5.5 8.5,5.5" dur="0.34s" repeatCount="indefinite"/>
    </polygon>
    <animateMotion dur="{dur}s" repeatCount="indefinite" rotate="auto" calcMode="linear"
      keyPoints="{kp_pac}" keyTimes="{kt_all}" path="{motion_path}"/>
  </g>

  {ghost_svg("#FF4D6D", kp_g1, "0.020")}
  {ghost_svg("#38BDF8", kp_g2, "0.040")}
  {ghost_svg("#C084FC", kp_g3, "0.060")}

  <!-- Holographic Laser Respawn Sweep -->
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

  <!-- ================= REAL-TIME HARVEST PROGRESS BAR ================= -->
  <g>
    <text x="48" y="182" fill="{muted}" font-family="{mono}" font-size="10.2" font-weight="700" letter-spacing="1">HARVEST</text>

    <!-- Recessed Dark Gauge Track -->
    <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="3" fill="{track_bg}" stroke="{track_bd}" stroke-width="0.9"/>

    <!-- Animated Neon Aurora Progress Fill + Segmented Ticks -->
    <g clip-path="url(#barClip)">
      <rect x="{bar_x}" y="{bar_y}" width="0" height="{bar_h}" fill="url(#progGrad)">
        <animate attributeName="width" values="{pb_w_str}" keyTimes="{pb_kt_str}" dur="{dur}s" repeatCount="indefinite"/>
      </rect>
      {seg_ticks}
    </g>

    <!-- Glowing Leading Head Cursor riding front tip of bar -->
    <rect x="{bar_x}" y="{bar_y - 1.5}" width="3" height="{bar_h + 3}" rx="1.5" fill="#ffffff">
      <animate attributeName="x" values="{pb_tip_str}" keyTimes="{pb_kt_str}" dur="{dur}s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;0.01;0.90;0.98;1" dur="{dur}s" repeatCount="indefinite"/>
    </rect>

    <!-- Live Discrete Percentage Counter (00% -> 100%) -->
    {''.join(pct_milestones)}

    <!-- Live Mode Phase Pill (ACTIVE vs SYNCING) -->
    <text x="832" y="182" fill="{c_lime}" font-family="{mono}" font-size="10" font-weight="800" text-anchor="end" letter-spacing="0.8">
      <animate attributeName="opacity" calcMode="discrete" values="1;0;1" keyTimes="0;0.905;0.985" dur="{dur}s" repeatCount="indefinite"/>
      ● EATING
    </text>
    <text x="832" y="182" fill="{c_cyan}" font-family="{mono}" font-size="10" font-weight="800" text-anchor="end" letter-spacing="0.8" opacity="0">
      <animate attributeName="opacity" calcMode="discrete" values="0;1;0" keyTimes="0;0.905;0.985" dur="{dur}s" repeatCount="indefinite"/>
      ↻ RELOAD
    </text>
  </g>
</svg>
"""


def main():
    username = os.environ.get("GITHUB_REPOSITORY_OWNER", "JYXxXYXxX")
    baseline = load_baseline()
    cal = fetch_calendar(username)
    assets_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
    os.makedirs(assets_dir, exist_ok=True)
    for dark, fn in ((True, "telemetry-v2-dark.svg"), (False, "telemetry-v2-light.svg")):
        svg = build_contrib_svg(cal, dark=dark, baseline_levels=baseline)
        ET.fromstring(svg.encode("utf-8"))
        out_p = os.path.join(assets_dir, fn)
        with open(out_p, "w", encoding="utf-8") as f:
            f.write(svg)
        print(f"Generated & XML-verified {out_p} ({len(svg)} bytes)")


if __name__ == "__main__":
    main()
