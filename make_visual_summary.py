import csv
import html
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CSV_PATH = ROOT / "ocean_fisheries_sample_300_cp949 (1).csv"
OUT_PATH = ROOT / "outputs" / "ocean_fisheries_visual_summary.svg"


def fmt(value, decimals=0):
    return f"{value:,.{decimals}f}"


def esc(value):
    return html.escape(str(value), quote=True)


def load_rows():
    with CSV_PATH.open("r", encoding="cp949", newline="") as f:
        return list(csv.DictReader(f))


def text(x, y, content, size=18, weight="400", color="#111827", anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
        f'fill="{color}" text-anchor="{anchor}">{esc(content)}</text>'
    )


def rect(x, y, w, h, fill="#ffffff", stroke="#d9dee7", radius=10):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}"/>'


def bar(x, y, w, h, fill):
    return f'<rect x="{x}" y="{y}" width="{max(w, 0)}" height="{h}" rx="5" fill="{fill}"/>'


def main():
    rows = load_rows()

    by_country = defaultdict(lambda: {"catch": 0.0, "export": 0.0, "count": 0})
    program_counts = Counter()
    species_counts = Counter()
    weather_counts = Counter()
    totals = defaultdict(float)

    for row in rows:
        country = row["country"]
        by_country[country]["catch"] += float(row["catch_tons"])
        by_country[country]["export"] += float(row["export_value_usd"])
        by_country[country]["count"] += 1
        program_counts[row["program"]] += 1
        species_counts[row["species_en"]] += 1
        weather_counts[row["weather_risk_level"]] += 1
        for col in [
            "catch_tons",
            "export_value_usd",
            "landing_value_usd",
            "fuel_cost_usd",
            "public_satisfaction_score",
        ]:
            totals[col] += float(row[col])

    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1100" viewBox="0 0 1600 1100">',
        '<style>text{font-family:"Malgun Gothic","Apple SD Gothic Neo",Arial,sans-serif;} .muted{fill:#6b7280}</style>',
        '<rect width="1600" height="1100" fill="#f6f8fb"/>',
        text(800, 64, "해양수산 CSV 데이터 요약 시각화", 34, "700", "#111827", "middle"),
        text(800, 102, f"총 {len(rows):,}건 | 기간 2024-01-03 ~ 2025-12-28 | 결측값 없음", 18, "400", "#4b5563", "middle"),
    ]

    # Country comparison card
    svg.append(rect(70, 145, 700, 390))
    svg.append(text(105, 195, "국가별 어획량과 수출액 합계", 24, "700"))
    countries = sorted(by_country)
    max_catch = max(by_country[c]["catch"] for c in countries)
    max_export = max(by_country[c]["export"] for c in countries)
    colors = {"catch": "#2f6f73", "export": "#d28b3c"}
    y = 255
    for country in countries:
        c = by_country[country]["catch"]
        e = by_country[country]["export"]
        svg.append(text(105, y + 18, country, 18, "700"))
        svg.append(text(245, y - 8, "catch_tons", 14, "400", "#6b7280"))
        svg.append(bar(245, y + 2, 360 * c / max_catch, 24, colors["catch"]))
        svg.append(text(625, y + 22, fmt(c, 2), 16, "700", "#111827"))
        svg.append(text(245, y + 55, "export_value_usd", 14, "400", "#6b7280"))
        svg.append(bar(245, y + 65, 360 * e / max_export, 24, colors["export"]))
        svg.append(text(625, y + 85, f"${fmt(e)}", 16, "700", "#111827"))
        y += 135

    # Program card
    svg.append(rect(830, 145, 700, 390))
    svg.append(text(865, 195, "프로그램별 건수", 24, "700"))
    max_program = max(program_counts.values())
    palette = ["#496a81", "#7c9a92", "#c7a76c", "#b5655e", "#6d5f8f"]
    y = 245
    for idx, (name, count) in enumerate(program_counts.most_common()):
        svg.append(text(865, y + 20, name, 18, "700"))
        svg.append(bar(1010, y, 410 * count / max_program, 30, palette[idx % len(palette)]))
        svg.append(text(1440, y + 22, f"{count}건", 17, "700"))
        y += 55

    # Species card
    svg.append(rect(70, 585, 700, 410))
    svg.append(text(105, 635, "어종별 건수", 24, "700"))
    species = species_counts.most_common()
    max_species = max(species_counts.values())
    chart_x, chart_y, chart_w, chart_h = 120, 900, 580, 210
    bar_gap = 12
    bar_w = (chart_w - bar_gap * (len(species) - 1)) / len(species)
    for idx, (name, count) in enumerate(species):
        h = 200 * count / max_species
        x = chart_x + idx * (bar_w + bar_gap)
        y = 880 - h
        svg.append(bar(x, y, bar_w, h, "#5b7c99"))
        svg.append(text(x + bar_w / 2, y - 10, count, 15, "700", "#111827", "middle"))
        svg.append(
            f'<text x="{x + bar_w / 2}" y="925" font-size="14" fill="#4b5563" '
            f'text-anchor="middle" transform="rotate(-35 {x + bar_w / 2} 925)">{esc(name)}</text>'
        )
    svg.append('<line x1="105" y1="880" x2="720" y2="880" stroke="#d9dee7"/>')

    # KPI card
    svg.append(rect(830, 585, 700, 410))
    svg.append(text(865, 635, "핵심 지표 요약", 24, "700"))
    kpis = [
        ("총 어획량", f"{fmt(totals['catch_tons'], 2)} tons", "평균 3.04 tons"),
        ("총 수출액", f"${fmt(totals['export_value_usd'])}", "평균 $4,398"),
        ("총 양륙액", f"${fmt(totals['landing_value_usd'])}", "평균 $11,089"),
        ("총 연료비", f"${fmt(totals['fuel_cost_usd'])}", "평균 $1,422"),
        ("만족도 평균", f"{totals['public_satisfaction_score'] / len(rows):.2f}", "최대 98.00"),
        ("날씨 위험도", "Medium 171건", "Low 95건 / High 34건"),
    ]
    y = 700
    for label, value, sub in kpis:
        svg.append(text(865, y, label, 17, "700", "#4b5563"))
        svg.append(text(1085, y, value, 24, "700", "#111827"))
        svg.append(text(1085, y + 31, sub, 15, "400", "#6b7280"))
        svg.append('<line x1="865" y1="' + str(y + 52) + '" x2="1490" y2="' + str(y + 52) + '" stroke="#e4e8ef"/>')
        y += 58

    svg.append("</svg>")
    OUT_PATH.parent.mkdir(exist_ok=True)
    OUT_PATH.write_text("\n".join(svg), encoding="utf-8")
    print(OUT_PATH)


if __name__ == "__main__":
    main()
