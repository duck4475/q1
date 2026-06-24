import csv
import html
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CSV_PATH = ROOT / "ocean_fisheries_sample_300_cp949 (1).csv"
OUT_PATH = ROOT / "outputs" / "correlation_heatmap_satisfaction.svg"

VARIABLES = [
    ("water_temp_c", "수온"),
    ("weather_risk_score", "기상위험점수"),
    ("catch_tons", "어획량"),
    ("fuel_cost_usd", "연료비"),
    ("public_satisfaction_score", "만족도"),
]


def esc(value):
    return html.escape(str(value), quote=True)


def text(x, y, content, size=18, weight="400", color="#111827", anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
        f'fill="{color}" text-anchor="{anchor}">{esc(content)}</text>'
    )


def rect(x, y, w, h, fill="#ffffff", stroke="#d9dee7", radius=10):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}"/>'


def pearson(xs, ys):
    n = len(xs)
    mean_x = sum(xs) / n
    mean_y = sum(ys) / n
    cov = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    sx = math.sqrt(sum((x - mean_x) ** 2 for x in xs))
    sy = math.sqrt(sum((y - mean_y) ** 2 for y in ys))
    if sx == 0 or sy == 0:
        return 0.0
    return cov / (sx * sy)


def color_for_corr(value):
    # Negative: warm red, positive: cool blue, near zero: pale neutral.
    value = max(-1.0, min(1.0, value))
    if value < 0:
        t = abs(value)
        r1, g1, b1 = (247, 248, 251)
        r2, g2, b2 = (198, 76, 68)
    else:
        t = value
        r1, g1, b1 = (247, 248, 251)
        r2, g2, b2 = (55, 111, 137)
    r = round(r1 + (r2 - r1) * t)
    g = round(g1 + (g2 - g1) * t)
    b = round(b1 + (b2 - b1) * t)
    return f"rgb({r},{g},{b})"


def main():
    columns = {name: [] for name, _ in VARIABLES}
    with CSV_PATH.open("r", encoding="cp949", newline="") as f:
        for row in csv.DictReader(f):
            for name, _ in VARIABLES:
                columns[name].append(float(row[name]))

    matrix = []
    for row_name, _ in VARIABLES:
        matrix_row = []
        for col_name, _ in VARIABLES:
            matrix_row.append(pearson(columns[row_name], columns[col_name]))
        matrix.append(matrix_row)

    satisfaction = "public_satisfaction_score"
    satisfaction_corrs = [
        (name, label, pearson(columns[name], columns[satisfaction]))
        for name, label in VARIABLES
        if name != satisfaction
    ]
    most_negative = min(satisfaction_corrs, key=lambda item: item[2])

    width, height = 1500, 980
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<style>text{font-family:"Malgun Gothic","Apple SD Gothic Neo",Arial,sans-serif;}</style>',
        '<rect width="1500" height="980" fill="#f6f8fb"/>',
        text(750, 62, "주요 변수 간 상관관계 분석", 34, "700", "#111827", "middle"),
        text(750, 100, "피어슨 상관계수 | -1에 가까울수록 음의 관계, +1에 가까울수록 양의 관계", 18, "400", "#4b5563", "middle"),
        rect(60, 140, 900, 760),
        rect(1000, 140, 420, 760),
    ]

    # Heatmap
    labels = [label for _, label in VARIABLES]
    cell = 120
    start_x = 285
    start_y = 265
    svg.append(text(100, 190, "상관계수 히트맵", 25, "700"))
    for idx, label in enumerate(labels):
        x = start_x + idx * cell + cell / 2
        svg.append(text(x, 235, label, 15, "700", "#374151", "middle"))
        y = start_y + idx * cell + cell / 2
        svg.append(text(250, y + 5, label, 15, "700", "#374151", "end"))

    for r, row in enumerate(matrix):
        for c, value in enumerate(row):
            x = start_x + c * cell
            y = start_y + r * cell
            color = color_for_corr(value)
            stroke = "#111827" if VARIABLES[r][0] == satisfaction or VARIABLES[c][0] == satisfaction else "#ffffff"
            stroke_w = 2 if stroke == "#111827" else 1
            svg.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="{color}" stroke="{stroke}" stroke-width="{stroke_w}"/>')
            label_color = "#ffffff" if abs(value) > 0.65 else "#111827"
            svg.append(text(x + cell / 2, y + cell / 2 + 7, f"{value:.3f}", 20, "700", label_color, "middle"))

    # Legend
    legend_x, legend_y = 170, 825
    svg.append(text(legend_x, legend_y - 18, "색상 범례", 16, "700", "#4b5563"))
    for i in range(101):
        value = -1 + i * 0.02
        svg.append(f'<rect x="{legend_x + i * 5}" y="{legend_y}" width="5" height="18" fill="{color_for_corr(value)}" stroke="none"/>')
    svg.append(text(legend_x, legend_y + 44, "-1", 14, "700", "#6b7280", "middle"))
    svg.append(text(legend_x + 250, legend_y + 44, "0", 14, "700", "#6b7280", "middle"))
    svg.append(text(legend_x + 500, legend_y + 44, "+1", 14, "700", "#6b7280", "middle"))

    # Satisfaction bars
    svg.append(text(1035, 190, "만족도와의 상관", 25, "700"))
    svg.append(text(1035, 222, "부정적 영향 후보를 보려면 0보다 작은 값을 확인", 15, "400", "#6b7280"))
    bar_x = 1190
    zero_x = bar_x + 95
    bar_w = 190
    y = 295
    for name, label, value in sorted(satisfaction_corrs, key=lambda item: item[2]):
        svg.append(text(1035, y + 5, label, 17, "700"))
        svg.append(f'<line x1="{zero_x}" y1="{y - 16}" x2="{zero_x}" y2="{y + 16}" stroke="#9ca3af" stroke-width="2"/>')
        if value < 0:
            w = abs(value) * bar_w
            svg.append(f'<rect x="{zero_x - w:.2f}" y="{y - 13}" width="{w:.2f}" height="26" rx="6" fill="#c64c44"/>')
            svg.append(text(zero_x - w - 10, y + 5, f"{value:.3f}", 16, "700", "#c64c44", "end"))
        else:
            w = value * bar_w
            svg.append(f'<rect x="{zero_x}" y="{y - 13}" width="{w:.2f}" height="26" rx="6" fill="#376f89"/>')
            svg.append(text(zero_x + w + 10, y + 5, f"{value:.3f}", 16, "700", "#376f89"))
        y += 72

    # Interpretation
    svg.append(text(1035, 620, "해석", 25, "700"))
    notes = [
        f"만족도와 가장 음의 상관이 큰 변수는",
        f"{most_negative[1]}입니다. (r={most_negative[2]:.3f})",
        "",
        "다만 절댓값이 0.1보다 작아",
        "관계는 매우 약합니다.",
        "",
        "즉, 이 데이터만으로는 만족도를",
        "강하게 낮추는 단일 변수라고 보기는 어렵습니다.",
    ]
    y = 660
    for note in notes:
        if note:
            weight = "700" if "가장" in note or "약합니다" in note else "400"
            color = "#111827" if weight == "700" else "#4b5563"
            svg.append(text(1035, y, note, 17, weight, color))
        y += 27

    OUT_PATH.parent.mkdir(exist_ok=True)
    OUT_PATH.write_text("\n".join(svg + ["</svg>"]), encoding="utf-8")

    print(OUT_PATH)
    print("correlation_matrix")
    print("," + ",".join(name for name, _ in VARIABLES))
    for (row_name, _), row in zip(VARIABLES, matrix):
        print(row_name + "," + ",".join(f"{value:.6f}" for value in row))
    print("satisfaction_correlations")
    for name, label, value in satisfaction_corrs:
        print(f"{name},{label},{value:.6f}")
    print(f"most_negative,{most_negative[0]},{most_negative[1]},{most_negative[2]:.6f}")


if __name__ == "__main__":
    main()
