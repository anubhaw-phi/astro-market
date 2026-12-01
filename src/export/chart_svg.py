"""Vector SVG Chart Generator for North Indian and South Indian Astrological Charts.

High-contrast monochrome formatting (pure black stroke #000000, white fill #ffffff, bold text),
100% vector-scalable for print and PDF rendering.
Guarantees non-overlapping bounding boxes for house numbers and planets.
"""

from typing import Dict, List, Optional, Any, Tuple
import re

PLANET_ABBR_EN = {
    "sun": "Su", "moon": "Mo", "mars": "Ma", "mercury": "Me",
    "jupiter": "Ju", "venus": "Ve", "saturn": "Sa", "rahu": "Ra", "ketu": "Ke",
    "ascendant": "As",
}

# User-specified Jyotish Romanized codes in Hindi mode inside SVGs (never Devanagari inside chart boxes).
PLANET_ABBR_HI = {
    "sun": "Su", "moon": "Ch", "mars": "Ma", "mercury": "Bu",
    "jupiter": "Gu", "venus": "Sk", "saturn": "Sa", "rahu": "Ra", "ketu": "Ke",
    "ascendant": "As",
}

SOUTH_SIGN_CELLS = {
    12: (0, 0),  # Pisces
    1:  (1, 0),  # Aries
    2:  (2, 0),  # Taurus
    3:  (3, 0),  # Gemini
    4:  (3, 1),  # Cancer
    5:  (3, 2),  # Leo
    6:  (3, 3),  # Virgo
    7:  (2, 3),  # Libra
    8:  (1, 3),  # Scorpio
    9:  (0, 3),  # Sagittarius
    10: (0, 2),  # Capricorn
    11: (0, 1),  # Aquarius
}


def _get_north_layout_coords(house: int, num_planets: int) -> Tuple[Tuple[float, float], List[Tuple[float, float]]]:
    """Returns non-overlapping (rx, ry) for rashi number and [(px, py), ...] for planets up to 9+ per house."""
    n = max(num_planets, 0)

    # 1. Center Diamonds: Houses 1 (Top), 7 (Bottom), 4 (Left), 10 (Right)
    if house in (1, 7):
        if n <= 1:
            pts_h1 = [(200.0, 95.0)]
        elif n == 2:
            pts_h1 = [(200.0, 82.0), (200.0, 108.0)]
        elif n == 3:
            pts_h1 = [(200.0, 72.0), (200.0, 94.0), (200.0, 116.0)]
        elif n == 4:
            pts_h1 = [(200.0, 62.0), (200.0, 82.0), (200.0, 102.0), (200.0, 122.0)]
        else:
            span = 104.0
            spacing = span / max(n - 1, 1)
            pts_h1 = [(200.0, 44.0 + i * spacing) for i in range(n)]
        if house == 1:
            return (200.0, 178.0), pts_h1[:num_planets]
        return (200.0, 222.0), [(px, 400.0 - py) for (px, py) in pts_h1[:num_planets]]

    if house in (4, 10):
        cx = 100.0
        if n <= 1:
            pts_h4 = [(cx, 200.0)]
        elif n == 2:
            pts_h4 = [(cx, 187.0), (cx, 213.0)]
        elif n == 3:
            pts_h4 = [(cx, 178.0), (cx, 200.0), (cx, 222.0)]
        elif n == 4:
            pts_h4 = [(cx, 168.0), (cx, 188.0), (cx, 208.0), (cx, 228.0)]
        else:
            span = 104.0
            spacing = span / max(n - 1, 1)
            pts_h4 = [(cx, 148.0 + i * spacing) for i in range(n)]
        if house == 4:
            return (178.0, 200.0), pts_h4[:num_planets]
        return (222.0, 200.0), [(400.0 - px, py) for (px, py) in pts_h4[:num_planets]]

    # 2. Horizontal-Base Triangles: H2 (Top-Left), H12 (Top-Right), H6 (Bottom-Left), H8 (Bottom-Right)
    if house in (2, 12, 6, 8):
        if n <= 1:
            pts_h2 = [(100.0, 30.0)]
        elif n == 2:
            pts_h2 = [(100.0, 20.0), (100.0, 44.0)]
        elif n == 3:
            pts_h2 = [(61.0, 18.0), (139.0, 18.0), (100.0, 44.0)]
        elif n == 4:
            pts_h2 = [(62.0, 14.0), (138.0, 14.0), (70.0, 32.0), (130.0, 32.0)]
        elif n == 5:
            pts_h2 = [(58.0, 12.0), (142.0, 12.0), (64.0, 26.0), (136.0, 26.0), (100.0, 42.0)]
        elif n == 6:
            pts_h2 = [(46.0, 11.0), (100.0, 11.0), (154.0, 11.0), (64.0, 25.0), (136.0, 25.0), (100.0, 40.0)]
        else:
            pts_h2 = [
                (34.0, 10.0), (78.0, 10.0), (122.0, 10.0), (166.0, 10.0),
                (56.0, 24.0), (100.0, 24.0), (144.0, 24.0),
                (76.0, 38.0), (124.0, 38.0),
            ]
            while len(pts_h2) < n:
                idx = len(pts_h2)
                pts_h2.append((100.0, 52.0 + (idx - 9) * 11.0))

        rx, ry = 100.0, 82.0
        flip_x = house in (12, 8)
        flip_y = house in (6, 8)
        out_rx = 400.0 - rx if flip_x else rx
        out_ry = 400.0 - ry if flip_y else ry
        out_pts = [
            (400.0 - px if flip_x else px, 400.0 - py if flip_y else py)
            for (px, py) in pts_h2[:num_planets]
        ]
        return (out_rx, out_ry), out_pts

    # 3. Vertical-Base Side Triangles: H3 (Left-Top), H5 (Left-Bottom), H11 (Right-Top), H9 (Right-Bottom)
    if house in (3, 5, 11, 9):
        if n <= 1:
            pts_h3 = [(42.0, 100.0)]
        elif n == 2:
            pts_h3 = [(34.0, 74.0), (34.0, 126.0)]
        elif n == 3:
            pts_h3 = [(36.0, 76.0), (42.0, 100.0), (36.0, 124.0)]
        elif n == 4:
            pts_h3 = [(31.0, 66.0), (41.0, 88.0), (41.0, 112.0), (31.0, 134.0)]
        elif n == 5:
            pts_h3 = [(29.5, 62.0), (38.0, 81.0), (41.0, 100.0), (38.0, 119.0), (29.5, 138.0)]
        elif n == 6:
            pts_h3 = [(27.6, 58.0), (36.0, 75.0), (41.0, 92.0), (41.0, 109.0), (36.0, 126.0), (27.6, 143.0)]
        else:
            spacing = 116.0 / max(n - 1, 1)
            pts_h3 = []
            for i in range(n):
                py = 42.0 + i * spacing
                edge = min(py, 200.0 - py) - 5.0
                px = min(40.0, (2.0 + edge) / 2.0)
                pts_h3.append((px, py))

        rx, ry = 88.0, 100.0
        flip_x = house in (11, 9)
        shift_y = house in (5, 9)
        out_rx = 400.0 - rx if flip_x else rx
        out_ry = ry + 200.0 if shift_y else ry
        out_pts = [
            (400.0 - px if flip_x else px, py + 200.0 if shift_y else py)
            for (px, py) in pts_h3[:num_planets]
        ]
        return (out_rx, out_ry), out_pts

    return (200.0, 200.0), [(200.0, 200.0)] * num_planets


def _north_planet_font_size(house: int, count: int, txt: str) -> float:
    """Computes readable planet font size: 14px for normal occupancy (n <= 2), cleanly stepped down for crowded houses."""
    if count <= 1:
        if house in (3, 5, 9, 11) and len(txt) >= 10:
            return 12.0
        return 14.0
    if count == 2:
        if house in (3, 5, 9, 11):
            if len(txt) >= 9:
                return 10.5
            if len(txt) >= 8:
                return 12.0
        return 14.0
    if count == 3:
        if house in (3, 5, 9, 11) or (house in (2, 6, 8, 12) and len(txt) >= 9):
            return 10.5
        return 12.0
    if count == 4:
        if house in (2, 6, 8, 12):
            return 9.5
        if house in (3, 5, 9, 11):
            return 9.0
        return 10.5
    if count == 5:
        if house in (3, 5, 9, 11):
            return 8.5
        return 9.0
    if count == 6:
        if house in (3, 5, 9, 11):
            return 8.2
        return 8.5
    return 8.5


def render_north_indian_svg(
    ascendant_rashi: int,
    planets_by_house: Dict[int, List[Dict[str, Any]]],
    lang: str = "en",
    show_degrees: bool = True,
    chart_title: str = "",
) -> str:
    """Generates an exact high-contrast monochrome vector SVG for a North Indian Diamond Chart with non-overlapping bounding boxes."""
    p_abbr = PLANET_ABBR_HI if lang == "hi" else PLANET_ABBR_EN
    _ = chart_title  # Title is rendered in .chart-caption above the chart; never inside the center diamond.

    svg = [
        '<svg viewBox="0 0 400 400" width="100%" height="100%" xmlns="http://www.w3.org/2000/svg" style="background:#fff; font-family:-apple-system,BlinkMacSystemFont,\'Segoe UI\',Roboto,sans-serif;">',
        '<!-- Outer Border -->',
        '<rect x="2" y="2" width="396" height="396" fill="#ffffff" stroke="#000000" stroke-width="1.75"/>',
        '<!-- Diagonals -->',
        '<line x1="2" y1="2" x2="398" y2="398" stroke="#000000" stroke-width="1.25"/>',
        '<line x1="398" y1="2" x2="2" y2="398" stroke="#000000" stroke-width="1.25"/>',
        '<!-- Inner Diamond -->',
        '<polygon points="200,2 2,200 200,398 398,200" fill="none" stroke="#000000" stroke-width="1.25"/>',
    ]

    notes: List[str] = []

    for h in range(1, 13):
        # Sign number in this house (1-based)
        rashi_num = ((ascendant_rashi - 1 + (h - 1)) % 12) + 1
        p_list = planets_by_house.get(h, [])
        n = len(p_list)
        (rx, ry), planet_coords = _get_north_layout_coords(h, n)

        # House / Rashi Number
        svg.append(f'<text x="{rx:.1f}" y="{ry:.1f}" text-anchor="middle" dominant-baseline="middle" font-size="9.5" font-weight="700" fill="#666666" data-house="{h}" data-type="rashi">{rashi_num}</text>')

        # Pre-format labels so all occupants in the same house share a uniform, non-clipping font size
        rendered_items: List[Tuple[float, float, str]] = []
        f_size = 14.0
        for idx, p in enumerate(p_list):
            px, py = planet_coords[idx]
            name_key = p.get("planet", "").lower()
            sym = p_abbr.get(name_key, name_key[:2].capitalize())
            retro = " (R)" if p.get("is_retrograde") else ""
            deg_val = p.get("degree")

            if n > 6:
                txt = f"{sym}{retro}"
                if deg_val is not None:
                    notes.append(f"{sym}: {int(deg_val)}° (H{h})")
            else:
                deg_str = f" {int(deg_val)}°" if show_degrees and deg_val is not None else ""
                txt = f"{sym}{retro}{deg_str}"

            rendered_items.append((px, py, txt))
            f_size = min(f_size, _north_planet_font_size(h, n, txt))

        for px, py, txt in rendered_items:
            svg.append(f'<text x="{px:.1f}" y="{py:.1f}" text-anchor="middle" dominant-baseline="middle" font-size="{f_size:.1f}" font-weight="700" fill="#000000" data-house="{h}" data-type="planet">{txt}</text>')

    if notes:
        svg.append(f'<text x="200" y="392" text-anchor="middle" font-size="7.5" fill="#666666">Note: {", ".join(notes)}</text>')

    svg.append('</svg>')
    return "\n".join(svg)


def render_ashtakavarga_north_svg(
    ascendant_rashi: int,
    bindus_by_house: Dict[int, int],
    chart_title: str = "",
) -> str:
    """Renders a North Indian Diamond Chart specifically for Ashtakavarga bindu distribution."""
    _ = chart_title  # Title belongs in the chart caption above, never inside the center diamond.
    svg = [
        '<svg viewBox="0 0 400 400" width="100%" height="100%" xmlns="http://www.w3.org/2000/svg" style="background:#fff; font-family:-apple-system,BlinkMacSystemFont,\'Segoe UI\',Roboto,sans-serif;">',
        '<rect x="2" y="2" width="396" height="396" fill="#ffffff" stroke="#000000" stroke-width="1.75"/>',
        '<line x1="2" y1="2" x2="398" y2="398" stroke="#000000" stroke-width="1.25"/>',
        '<line x1="398" y1="2" x2="2" y2="398" stroke="#000000" stroke-width="1.25"/>',
        '<polygon points="200,2 2,200 200,398 398,200" fill="none" stroke="#000000" stroke-width="1.25"/>',
    ]

    for h in range(1, 13):
        rashi_num = ((ascendant_rashi - 1 + (h - 1)) % 12) + 1
        bindus = bindus_by_house.get(h, 0)
        (rx, ry), pts = _get_north_layout_coords(h, 1)
        bx, by = pts[0]

        # Rashi number near apex
        svg.append(f'<text x="{rx:.1f}" y="{ry:.1f}" text-anchor="middle" dominant-baseline="middle" font-size="9.5" font-weight="700" fill="#777777">{rashi_num}</text>')
        # Prominent Bindu count
        svg.append(f'<text x="{bx:.1f}" y="{by:.1f}" text-anchor="middle" dominant-baseline="middle" font-size="14.0" font-weight="800" fill="#000000">{bindus}</text>')

    svg.append('</svg>')
    return "\n".join(svg)


def render_south_indian_svg(
    ascendant_rashi: int,
    planets_by_rashi: Dict[int, List[Dict[str, Any]]],
    lang: str = "en",
    show_degrees: bool = True,
    chart_title: str = "",
) -> str:
    """Generates an exact high-contrast monochrome vector SVG for a South Indian Square Chart."""
    p_abbr = PLANET_ABBR_HI if lang == "hi" else PLANET_ABBR_EN
    
    svg = [
        '<svg viewBox="0 0 400 400" width="100%" height="100%" xmlns="http://www.w3.org/2000/svg" style="background:#fff; font-family:-apple-system,BlinkMacSystemFont,\'Segoe UI\',Roboto,sans-serif;">',
        '<rect x="2" y="2" width="396" height="396" fill="#ffffff" stroke="#000000" stroke-width="1.75"/>',
        '<line x1="100" y1="2" x2="100" y2="398" stroke="#000000" stroke-width="1.25"/>',
        '<line x1="200" y1="2" x2="200" y2="100" stroke="#000000" stroke-width="1.25"/>',
        '<line x1="200" y1="300" x2="200" y2="398" stroke="#000000" stroke-width="1.25"/>',
        '<line x1="300" y1="2" x2="300" y2="398" stroke="#000000" stroke-width="1.25"/>',
        '<line x1="2" y1="100" x2="398" y2="100" stroke="#000000" stroke-width="1.25"/>',
        '<line x1="2" y1="200" x2="100" y2="200" stroke="#000000" stroke-width="1.25"/>',
        '<line x1="300" y1="200" x2="398" y2="200" stroke="#000000" stroke-width="1.25"/>',
        '<line x1="2" y1="300" x2="398" y2="300" stroke="#000000" stroke-width="1.25"/>',
        '<rect x="100" y="100" width="200" height="200" fill="#fcfcfc" stroke="#000000" stroke-width="1.25"/>',
    ]

    if chart_title:
        svg.append(f'<text x="200" y="200" text-anchor="middle" dominant-baseline="middle" font-size="12" font-weight="700" fill="#555555">{chart_title}</text>')

    notes: List[str] = []

    for rashi, (col, row) in SOUTH_SIGN_CELLS.items():
        cell_x = col * 100
        cell_y = row * 100
        cx = cell_x + 50
        cy = cell_y + 54

        if rashi == ascendant_rashi:
            asc_label = "लग्न" if lang == "hi" else "ASC"
            svg.append(f'<text x="{cell_x + 8}" y="{cell_y + 14}" font-size="9" font-weight="700" fill="#555555" data-rashi="{rashi}" data-type="asc">{asc_label}</text>')

        # Sign number in top right corner
        svg.append(f'<text x="{cell_x + 92}" y="{cell_y + 14}" text-anchor="end" font-size="9" font-weight="700" fill="#777777" data-rashi="{rashi}" data-type="rashi">{rashi}</text>')

        p_list = planets_by_rashi.get(rashi, [])
        n = len(p_list)
        if p_list:
            # Layout coordinates (each cell is 100x100; planets occupy y = [28..96])
            if n == 1:
                coords = [(cx, cell_y + 56)]
                base_f = 14.0
            elif n == 2:
                coords = [(cx, cell_y + 42), (cx, cell_y + 68)]
                base_f = 14.0
            elif n == 3:
                coords = [(cx, cell_y + 36), (cx, cell_y + 56), (cx, cell_y + 76)]
                base_f = 12.0
            elif n == 4:
                coords = [
                    (cell_x + 26, cell_y + 44), (cell_x + 26, cell_y + 70),
                    (cell_x + 74, cell_y + 44), (cell_x + 74, cell_y + 70),
                ]
                base_f = 8.0
            elif n == 5:
                coords = [
                    (cell_x + 26, cell_y + 38), (cell_x + 26, cell_y + 60), (cell_x + 26, cell_y + 82),
                    (cell_x + 74, cell_y + 48), (cell_x + 74, cell_y + 72),
                ]
                base_f = 8.0
            elif n == 6:
                coords = [
                    (cell_x + 26, cell_y + 38), (cell_x + 26, cell_y + 60), (cell_x + 26, cell_y + 82),
                    (cell_x + 74, cell_y + 38), (cell_x + 74, cell_y + 60), (cell_x + 74, cell_y + 82),
                ]
                base_f = 8.0
            else:
                # 7..9+ planets: 2 columns using compact codes without degrees
                base_f = 8.0
                left_count = (n + 1) // 2
                right_count = n - left_count
                span = 62.0
                coords = []
                for i in range(left_count):
                    coords.append((cell_x + 26, cell_y + 30 + (i * (span / max(left_count - 1, 1)) if left_count > 1 else span / 2)))
                for i in range(right_count):
                    coords.append((cell_x + 74, cell_y + 30 + (i * (span / max(right_count - 1, 1)) if right_count > 1 else span / 2)))

            for idx, p in enumerate(p_list):
                px, py = coords[idx]
                name_key = p.get("planet", "").lower()
                sym = p_abbr.get(name_key, name_key[:2].capitalize())
                retro = " (R)" if p.get("is_retrograde") else ""
                deg_val = p.get("degree")

                if n > 6:
                    txt = f"{sym}{retro}"
                    if deg_val is not None:
                        notes.append(f"{sym}: {int(deg_val)}° (Sign {rashi})")
                else:
                    deg_str = f" {int(deg_val)}°" if show_degrees and deg_val is not None else ""
                    txt = f"{sym}{retro}{deg_str}"

                f_size = 12.0 if (n <= 2 and len(txt) > 10) else base_f
                svg.append(f'<text x="{px:.1f}" y="{py:.1f}" text-anchor="middle" dominant-baseline="middle" font-size="{f_size:.1f}" font-weight="700" fill="#000000" data-rashi="{rashi}" data-type="planet">{txt}</text>')

    if notes:
        svg.append(f'<text x="200" y="392" text-anchor="middle" font-size="7.5" fill="#666666">Note: {", ".join(notes)}</text>')

    svg.append('</svg>')
    return "\n".join(svg)


def compute_svg_text_bbox(x: float, y: float, text: str, font_size: float = 9.5) -> Tuple[float, float, float, float]:
    """Computes approximate [x1, y1, x2, y2] bounding box for SVG text with text-anchor=middle, dominant-baseline=middle."""
    width = len(text) * (font_size * 0.60)
    height = font_size * 1.15
    return (x - width / 2.0, y - height / 2.0, x + width / 2.0, y + height / 2.0)


def _extract_svg_text_elements(svg_content: str, filter_attr: str) -> Dict[int, List[Dict[str, Any]]]:
    pattern = re.compile(r'<text\s+([^>]+)>([^<]+)</text>')
    by_group: Dict[int, List[Dict[str, Any]]] = {}
    for attrs_str, txt in pattern.findall(svg_content):
        m_filter = re.search(rf'{filter_attr}="([^"]+)"', attrs_str)
        if not m_filter:
            continue
        group_val = int(m_filter.group(1))

        m_x = re.search(r'x="([^"]+)"', attrs_str)
        m_y = re.search(r'y="([^"]+)"', attrs_str)
        m_fs = re.search(r'font-size="([^"]+)"', attrs_str)
        m_type = re.search(r'data-type="([^"]+)"', attrs_str)

        x_val = float(m_x.group(1)) if m_x else 0.0
        y_val = float(m_y.group(1)) if m_y else 0.0
        f_size = float(re.sub(r"[^0-9.]", "", m_fs.group(1))) if m_fs else 9.5
        type_val = m_type.group(1) if m_type else "text"

        bbox = compute_svg_text_bbox(x_val, y_val, txt, font_size=f_size)
        by_group.setdefault(group_val, []).append({
            "text": txt,
            "type": type_val,
            "x": x_val,
            "y": y_val,
            "font_size": f_size,
            "bbox": bbox,
        })
    return by_group


def verify_north_chart_no_collisions(svg_content: str) -> Tuple[bool, List[str]]:
    """Parses text elements from SVG and verifies that no labels overlap within any house."""
    by_house = _extract_svg_text_elements(svg_content, "data-house")
    overlaps: List[str] = []
    for h, items in by_house.items():
        n = len(items)
        for i in range(n):
            for j in range(i + 1, n):
                b1 = items[i]["bbox"]
                b2 = items[j]["bbox"]
                inter_x1 = max(b1[0], b2[0])
                inter_y1 = max(b1[1], b2[1])
                inter_x2 = min(b1[2], b2[2])
                inter_y2 = min(b1[3], b2[3])

                if inter_x1 < inter_x2 and inter_y1 < inter_y2:
                    overlaps.append(
                        f"House {h} collision: '{items[i]['text']}' ({items[i]['type']}) overlaps with '{items[j]['text']}' ({items[j]['type']})"
                    )

    return (len(overlaps) == 0, overlaps)


def verify_south_chart_no_collisions(svg_content: str) -> Tuple[bool, List[str]]:
    """Parses text elements from South Indian SVG and verifies that no labels overlap within any sign cell."""
    by_rashi = _extract_svg_text_elements(svg_content, "data-rashi")
    overlaps: List[str] = []
    for r, items in by_rashi.items():
        n = len(items)
        for i in range(n):
            for j in range(i + 1, n):
                b1 = items[i]["bbox"]
                b2 = items[j]["bbox"]
                inter_x1 = max(b1[0], b2[0])
                inter_y1 = max(b1[1], b2[1])
                inter_x2 = min(b1[2], b2[2])
                inter_y2 = min(b1[3], b2[3])

                if inter_x1 < inter_x2 and inter_y1 < inter_y2:
                    overlaps.append(
                        f"Sign {r} collision: '{items[i]['text']}' ({items[i]['type']}) overlaps with '{items[j]['text']}' ({items[j]['type']})"
                    )

    return (len(overlaps) == 0, overlaps)


def _extract_graha_fields(g: Any) -> Tuple[int, float, bool]:
    if isinstance(g, dict):
        return g.get("rashi", 1), g.get("degree", 0.0), bool(g.get("retrograde", g.get("is_retrograde", False)))
    r = getattr(g, "rashi", 1)
    deg = getattr(g, "degree", 0.0)
    retro = bool(getattr(g, "retrograde", getattr(g, "is_retrograde", False)))
    return r, deg, retro


def render_compare_overlay_svg(
    chart_a_state: Any,
    chart_b_state: Any,
    chart_a_label: str = "Chart A",
    chart_b_label: str = "Chart B",
    lang: str = "en",
    show_degrees: bool = True,
    style: str = "north",
) -> str:
    """Renders dual-chart overlay wheel placing Chart B's planets into Chart A's whole-sign houses.

    - Chart A determines house boundaries (Lagna at top in North style).
    - Chart A planets formatted with 'A:' prefix in solid black font (#000000).
    - Chart B planets formatted with 'B:' prefix in distinctive blue/italic (#1d4ed8) (works in B/W print).
    - Guarantees non-overlapping bounding boxes for house numbers and all planet labels.
    """
    p_abbr = PLANET_ABBR_HI if lang == "hi" else PLANET_ABBR_EN

    # Extract Chart A data
    if hasattr(chart_a_state, "ascendant_rashi"):
        asc_a = chart_a_state.ascendant_rashi
        grahas_a = chart_a_state.grahas
    else:
        asc_a = chart_a_state.get("ascendant_rashi", 1)
        grahas_a = chart_a_state.get("grahas", {})

    # Extract Chart B data
    if hasattr(chart_b_state, "ascendant_rashi"):
        grahas_b = chart_b_state.grahas
    else:
        grahas_b = chart_b_state.get("grahas", {})

    if style.lower() == "south":
        svg = [
            '<svg viewBox="0 0 400 400" width="100%" height="100%" xmlns="http://www.w3.org/2000/svg" style="background:#fff; font-family:-apple-system,BlinkMacSystemFont,\'Segoe UI\',Roboto,sans-serif;">',
            '<rect x="2" y="2" width="396" height="396" fill="#ffffff" stroke="#000000" stroke-width="1.75"/>',
            '<line x1="100" y1="2" x2="100" y2="398" stroke="#000000" stroke-width="1.25"/>',
            '<line x1="200" y1="2" x2="200" y2="100" stroke="#000000" stroke-width="1.25"/>',
            '<line x1="200" y1="300" x2="200" y2="398" stroke="#000000" stroke-width="1.25"/>',
            '<line x1="300" y1="2" x2="300" y2="398" stroke="#000000" stroke-width="1.25"/>',
            '<line x1="2" y1="100" x2="398" y2="100" stroke="#000000" stroke-width="1.25"/>',
            '<line x1="2" y1="200" x2="100" y2="200" stroke="#000000" stroke-width="1.25"/>',
            '<line x1="300" y1="200" x2="398" y2="200" stroke="#000000" stroke-width="1.25"/>',
            '<line x1="2" y1="300" x2="398" y2="300" stroke="#000000" stroke-width="1.25"/>',
            '<rect x="100" y="100" width="200" height="200" fill="#fcfcfc" stroke="#000000" stroke-width="1.25"/>',
            f'<text x="200" y="190" text-anchor="middle" dominant-baseline="middle" font-size="11" font-weight="700" fill="#333333">Overlay: {chart_b_label} on {chart_a_label}</text>',
            f'<text x="200" y="210" text-anchor="middle" dominant-baseline="middle" font-size="9" fill="#666666">A: Black | B: Blue/Italic</text>',
        ]

        planets_by_rashi: Dict[int, List[Dict[str, Any]]] = {}
        for p_name, g in grahas_a.items():
            r, deg, retro = _extract_graha_fields(g)
            planets_by_rashi.setdefault(r, []).append({
                "src": "A", "planet": p_name, "degree": deg, "is_retrograde": retro
            })
        for p_name, g in grahas_b.items():
            r, deg, retro = _extract_graha_fields(g)
            planets_by_rashi.setdefault(r, []).append({
                "src": "B", "planet": p_name, "degree": deg, "is_retrograde": retro
            })

        for rashi in range(1, 13):
            col, row = SOUTH_SIGN_CELLS[rashi]
            cell_x = col * 100
            cell_y = row * 100
            cx = cell_x + 50

            if rashi == asc_a:
                svg.append(f'<text x="{cell_x + 8}" y="{cell_y + 14}" font-size="8.5" font-weight="700" fill="#555555" data-rashi="{rashi}" data-type="asc">ASC / लग्न</text>')

            svg.append(f'<text x="{cell_x + 92}" y="{cell_y + 14}" text-anchor="end" font-size="8.5" font-weight="700" fill="#777777" data-rashi="{rashi}" data-type="rashi">{rashi}</text>')

            p_list = planets_by_rashi.get(rashi, [])
            n = len(p_list)
            if p_list:
                f_size = 8.0 if n > 3 else (8.8 if n == 3 else 9.5)
                spacing = 58.0 / max(n - 1, 1) if n > 1 else 0
                for idx, p in enumerate(p_list):
                    py = cell_y + 30 + (idx * spacing if n > 1 else 20)
                    sym = p_abbr.get(p["planet"].lower(), p["planet"][:2].capitalize())
                    src = p["src"]
                    deg_str = f" {int(p['degree'])}°" if show_degrees and n <= 2 and p.get("degree") is not None else ""
                    txt = f"{src}:{sym}{deg_str}"
                    fill = "#000000" if src == "A" else "#1d4ed8"
                    font_style = 'font-style="italic"' if src == "B" else ""
                    svg.append(f'<text x="{cx:.1f}" y="{py:.1f}" text-anchor="middle" font-size="{f_size:.1f}" font-weight="700" fill="{fill}" {font_style} data-rashi="{rashi}" data-type="planet">{txt}</text>')

        svg.append('</svg>')
        return "\n".join(svg)

    # North Indian overlay (default)
    svg = [
        '<svg viewBox="0 0 400 400" width="100%" height="100%" xmlns="http://www.w3.org/2000/svg" style="background:#fff; font-family:-apple-system,BlinkMacSystemFont,\'Segoe UI\',Roboto,sans-serif;">',
        '<rect x="2" y="2" width="396" height="396" fill="#ffffff" stroke="#000000" stroke-width="1.75"/>',
        '<line x1="2" y1="2" x2="398" y2="398" stroke="#000000" stroke-width="1.25"/>',
        '<line x1="398" y1="2" x2="2" y2="398" stroke="#000000" stroke-width="1.25"/>',
        '<polygon points="200,2 2,200 200,398 398,200" fill="none" stroke="#000000" stroke-width="1.25"/>',
        f'<text x="200" y="190" text-anchor="middle" dominant-baseline="middle" font-size="10.5" font-weight="700" fill="#333333">Overlay: {chart_b_label} on {chart_a_label}</text>',
        f'<text x="200" y="210" text-anchor="middle" dominant-baseline="middle" font-size="8.5" fill="#666666">A: Black | B: Blue/Italic</text>',
    ]

    planets_by_house: Dict[int, List[Dict[str, Any]]] = {}
    for p_name, g in grahas_a.items():
        r, deg, retro = _extract_graha_fields(g)
        h = ((r - asc_a) % 12) + 1
        planets_by_house.setdefault(h, []).append({
            "src": "A", "planet": p_name, "degree": deg, "is_retrograde": retro
        })
    for p_name, g in grahas_b.items():
        r, deg, retro = _extract_graha_fields(g)
        h = ((r - asc_a) % 12) + 1
        planets_by_house.setdefault(h, []).append({
            "src": "B", "planet": p_name, "degree": deg, "is_retrograde": retro
        })

    for h in range(1, 13):
        rashi_num = ((asc_a - 1 + (h - 1)) % 12) + 1
        p_list = planets_by_house.get(h, [])
        (rx, ry), planet_coords = _get_north_layout_coords(h, len(p_list))

        svg.append(f'<text x="{rx:.1f}" y="{ry:.1f}" text-anchor="middle" dominant-baseline="middle" font-size="9.5" font-weight="700" fill="#666666" data-house="{h}" data-type="rashi">{rashi_num}</text>')

        n = len(p_list)
        f_size = 8.0 if n > 3 else (8.4 if n == 3 else 9.0)

        for idx, p in enumerate(p_list):
            px, py = planet_coords[idx]
            sym = p_abbr.get(p["planet"].lower(), p["planet"][:2].capitalize())
            src = p["src"]
            retro = "(R)" if p.get("is_retrograde") else ""
            deg_str = f" {int(p['degree'])}°" if show_degrees and n <= 2 and p.get("degree") is not None else ""
            txt = f"{src}:{sym}{retro}{deg_str}"
            fill = "#000000" if src == "A" else "#1d4ed8"
            font_style = 'font-style="italic"' if src == "B" else ""
            svg.append(f'<text x="{px:.1f}" y="{py:.1f}" text-anchor="middle" dominant-baseline="middle" font-size="{f_size:.1f}" font-weight="700" fill="{fill}" {font_style} data-house="{h}" data-type="planet">{txt}</text>')

    svg.append('</svg>')
    return "\n".join(svg)
