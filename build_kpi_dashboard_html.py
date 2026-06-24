import csv
import html
import json
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CSV_PATH = ROOT / "ocean_fisheries_sample_300_cp949 (1).csv"
OUT_DIR = ROOT / "outputs" / "csv_kpi_dashboard"
OUT_PATH = OUT_DIR / "index.html"


def fmt_num(value, decimals=0):
    return f"{value:,.{decimals}f}"


def money(value):
    if value >= 1_000_000:
        return f"${value / 1_000_000:.2f}M"
    return f"${value:,.0f}"


def esc(value):
    return html.escape(str(value), quote=True)


def point_list(points):
    return " ".join(f"{x:.2f},{y:.2f}" for x, y in points)


def read_rows():
    with CSV_PATH.open("r", encoding="cp949", newline="") as f:
        return list(csv.DictReader(f))


def build_metrics(rows):
    total_catch = sum(float(row["catch_tons"]) for row in rows)
    total_export = sum(float(row["export_value_usd"]) for row in rows)
    avg_satisfaction = (
        sum(float(row["public_satisfaction_score"]) for row in rows) / len(rows)
    )
    total_safety = sum(int(row["safety_incident_count"]) for row in rows)

    port_landing = defaultdict(lambda: {"landing": 0.0, "records": 0})
    monthly_export = defaultdict(float)
    weather_incidents = defaultdict(lambda: {"incidents": 0, "records": 0})

    for row in rows:
        port_landing[row["port_ko"]]["landing"] += float(row["landing_value_usd"])
        port_landing[row["port_ko"]]["records"] += 1
        monthly_export[(int(row["year"]), int(row["month"]))] += float(
            row["export_value_usd"]
        )
        weather_incidents[row["weather_risk_level"]]["incidents"] += int(
            row["safety_incident_count"]
        )
        weather_incidents[row["weather_risk_level"]]["records"] += 1

    top_ports = sorted(
        port_landing.items(), key=lambda item: item[1]["landing"], reverse=True
    )[:5]

    weather_order = ["Low", "Medium", "High"]
    weather = [
        {
            "level": level,
            "label": {"Low": "낮음", "Medium": "보통", "High": "높음"}[level],
            "incidents": weather_incidents[level]["incidents"],
            "records": weather_incidents[level]["records"],
            "rate": weather_incidents[level]["incidents"]
            / max(weather_incidents[level]["records"], 1),
        }
        for level in weather_order
    ]

    years = sorted({int(row["year"]) for row in rows})
    monthly = {
        year: [monthly_export[(year, month)] for month in range(1, 13)]
        for year in years
    }

    dates = sorted(row["date"] for row in rows)
    return {
        "total_catch": total_catch,
        "total_export": total_export,
        "avg_satisfaction": avg_satisfaction,
        "total_safety": total_safety,
        "top_ports": top_ports,
        "monthly": monthly,
        "weather": weather,
        "date_min": dates[0],
        "date_max": dates[-1],
        "record_count": len(rows),
    }


def svg_top_ports(top_ports):
    max_value = max(data["landing"] for _, data in top_ports)
    colors = ["#166c6b", "#2f6b9a", "#728b38", "#bc7b28", "#b84e45"]
    rows = []
    for idx, (port, data) in enumerate(top_ports, start=1):
        y = 76 + (idx - 1) * 48
        width = data["landing"] / max_value * 430
        rows.append(
            f"""
            <text x="0" y="{y + 20}" class="axis label">{idx}. {esc(port)}</text>
            <rect x="142" y="{y}" width="430" height="25" rx="5" class="track"/>
            <rect x="142" y="{y}" width="{width:.2f}" height="25" rx="5" fill="{colors[idx - 1]}"/>
            <text x="588" y="{y + 19}" class="value">{money(data["landing"])}</text>
            <text x="715" y="{y + 19}" class="axis" text-anchor="end">{data["records"]}건</text>
            """
        )

    return f"""
      <svg viewBox="0 0 720 330" role="img" aria-label="항만별 위판금액 상위 5개 막대 차트">
        <text x="0" y="24" class="chart-title">항만별 위판금액 TOP 5</text>
        <text x="0" y="48" class="chart-subtitle">landing_value_usd 합계</text>
        {"".join(rows)}
      </svg>
    """


def svg_monthly(monthly):
    chart_x, chart_y, chart_w, chart_h = 56, 54, 598, 210
    all_values = [value for values in monthly.values() for value in values]
    y_min = max(0, min(all_values) * 0.86)
    y_max = max(all_values) * 1.12
    span = y_max - y_min

    def x_pos(month_index):
        return chart_x + month_index * chart_w / 11

    def y_pos(value):
        return chart_y + chart_h - ((value - y_min) / span * chart_h)

    ticks = [y_min + span * i / 4 for i in range(5)]
    grid = []
    for tick in ticks:
        y = y_pos(tick)
        grid.append(
            f"""
            <line x1="{chart_x}" y1="{y:.2f}" x2="{chart_x + chart_w}" y2="{y:.2f}" class="grid"/>
            <text x="{chart_x - 10}" y="{y + 4:.2f}" class="axis" text-anchor="end">${tick / 1000:.0f}k</text>
            """
        )

    months = []
    for month in range(1, 13):
        x = x_pos(month - 1)
        if month in (1, 3, 5, 7, 9, 11):
            months.append(
                f'<text x="{x:.2f}" y="{chart_y + chart_h + 26}" class="axis" text-anchor="middle">{month}월</text>'
            )

    palette = ["#166c6b", "#bc7b28", "#2f6b9a"]
    lines = []
    legends = []
    for idx, (year, values) in enumerate(sorted(monthly.items())):
        color = palette[idx % len(palette)]
        points = [(x_pos(month), y_pos(value)) for month, value in enumerate(values)]
        dots = "".join(
            f'<circle cx="{x:.2f}" cy="{y:.2f}" r="4" fill="#fff" stroke="{color}" stroke-width="2.5"/>'
            for x, y in points
        )
        lines.append(
            f'<polyline points="{point_list(points)}" fill="none" stroke="{color}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>{dots}'
        )
        legends.append(
            f"""
            <g transform="translate({470 + idx * 82}, 20)">
              <line x1="0" y1="0" x2="28" y2="0" stroke="{color}" stroke-width="4" stroke-linecap="round"/>
              <text x="36" y="5" class="legend">{year}</text>
            </g>
            """
        )

    totals = " / ".join(
        f"{year} {money(sum(values))}" for year, values in sorted(monthly.items())
    )

    return f"""
      <svg viewBox="0 0 720 330" role="img" aria-label="월별 수출액 추이 라인 차트">
        <text x="0" y="24" class="chart-title">월별 수출액 추이</text>
        <text x="0" y="48" class="chart-subtitle">export_value_usd 월별 합계</text>
        {"".join(legends)}
        <g>
          {"".join(grid)}
          <line x1="{chart_x}" y1="{chart_y + chart_h}" x2="{chart_x + chart_w}" y2="{chart_y + chart_h}" class="axis-line"/>
          <line x1="{chart_x}" y1="{chart_y}" x2="{chart_x}" y2="{chart_y + chart_h}" class="axis-line"/>
          {"".join(months)}
          {"".join(lines)}
        </g>
        <text x="{chart_x}" y="314" class="footnote">{esc(totals)}</text>
      </svg>
    """


def svg_weather(weather):
    max_incidents = max(item["incidents"] for item in weather)
    colors = {"Low": "#728b38", "Medium": "#bc7b28", "High": "#b84e45"}
    bars = []
    for idx, item in enumerate(weather):
        x = 146 + idx * 168
        height = item["incidents"] / max_incidents * 174
        y = 236 - height
        bars.append(
            f"""
            <rect x="{x}" y="{y:.2f}" width="82" height="{height:.2f}" rx="7" fill="{colors[item["level"]]}"/>
            <text x="{x + 41}" y="{y - 11:.2f}" class="value" text-anchor="middle">{item["incidents"]}건</text>
            <text x="{x + 41}" y="266" class="label" text-anchor="middle">{item["label"]}</text>
            <text x="{x + 41}" y="289" class="axis" text-anchor="middle">표본 {item["records"]}건</text>
            <text x="{x + 41}" y="310" class="axis" text-anchor="middle">평균 {item["rate"]:.2f}</text>
            """
        )

    return f"""
      <svg viewBox="0 0 720 330" role="img" aria-label="기상위험도별 사고 건수 비교 막대 차트">
        <text x="0" y="24" class="chart-title">기상위험도별 사고 건수 비교</text>
        <text x="0" y="48" class="chart-subtitle">safety_incident_count 합계와 표본당 평균</text>
        <line x1="82" y1="236" x2="642" y2="236" class="axis-line"/>
        <line x1="82" y1="62" x2="82" y2="236" class="axis-line"/>
        {"".join(bars)}
      </svg>
    """


def render_html(metrics):
    kpis = [
        (
            "총 어획량",
            f"{fmt_num(metrics['total_catch'], 2)} tons",
            "catch",
            metrics["total_catch"],
            "tons",
        ),
        (
            "총 수출액",
            money(metrics["total_export"]),
            "export",
            metrics["total_export"],
            "money",
        ),
        (
            "평균 만족도",
            f"{metrics['avg_satisfaction']:.2f}점",
            "satisfaction",
            metrics["avg_satisfaction"],
            "score",
        ),
        (
            "총 안전사고 건수",
            f"{metrics['total_safety']:,}건",
            "safety",
            metrics["total_safety"],
            "count",
        ),
    ]
    kpi_html = "\n".join(
        f"""
        <section class="kpi-card {css_class}">
          <p>{esc(label)}</p>
          <strong data-target="{raw_value:.4f}" data-format="{value_format}">{esc(value)}</strong>
        </section>
        """
        for label, value, css_class, raw_value, value_format in kpis
    )

    top_weather = max(metrics["weather"], key=lambda item: item["rate"])
    summary = (
        f"{top_weather['label']} 위험 구간의 표본당 사고 평균이 "
        f"{top_weather['rate']:.2f}건으로 가장 높습니다."
    )

    return f"""<!doctype html>
<html lang="ko">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>해양수산 KPI 대시보드</title>
    <style>
      :root {{
        color-scheme: light;
        --bg: #edf1f5;
        --panel: #ffffff;
        --text: #17202a;
        --muted: #667382;
        --line: #d8e0e8;
        --soft: #f7f9fb;
        --teal: #166c6b;
        --gold: #bc7b28;
        --blue: #2f6b9a;
        --coral: #b84e45;
        --green: #728b38;
      }}

      * {{ box-sizing: border-box; }}

      body {{
        margin: 0;
        min-height: 100vh;
        background: var(--bg);
        color: var(--text);
        font-family: "Malgun Gothic", "Apple SD Gothic Neo", Arial, sans-serif;
      }}

      .sheet {{
        width: min(1440px, calc(100vw - 32px));
        min-height: 900px;
        margin: 0 auto;
        padding: 26px 0 28px;
      }}

      header {{
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        gap: 28px;
        margin-bottom: 18px;
      }}

      h1 {{
        margin: 0;
        font-size: 38px;
        line-height: 1.14;
        letter-spacing: 0;
      }}

      .eyebrow {{
        margin: 0 0 7px;
        color: var(--teal);
        font-size: 13px;
        font-weight: 800;
      }}

      .subtitle, .source, .panel p, .chart-subtitle, .axis, .footnote {{
        color: var(--muted);
      }}

      .subtitle {{
        margin: 9px 0 0;
        font-size: 15px;
      }}

      .source {{
        width: 250px;
        padding: 13px 15px;
        border: 1px solid var(--line);
        border-radius: 8px;
        background: rgba(255, 255, 255, 0.7);
        font-size: 13px;
        line-height: 1.45;
      }}

      .source strong {{
        display: block;
        margin-bottom: 3px;
        color: var(--text);
        font-size: 18px;
      }}

      .kpis {{
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 14px;
        margin-bottom: 14px;
      }}

      .kpi-card, .panel {{
        border: 1px solid var(--line);
        border-radius: 8px;
        background: var(--panel);
        box-shadow: 0 16px 36px rgba(31, 42, 55, 0.07);
      }}

      .kpi-card {{
        min-height: 122px;
        padding: 20px 22px 18px;
        border-top-width: 5px;
      }}

      .kpi-card p {{
        margin: 0 0 18px;
        color: var(--muted);
        font-size: 15px;
        font-weight: 800;
      }}

      .kpi-card strong {{
        display: block;
        font-size: 31px;
        line-height: 1;
      }}

      .kpi-card {{
        transition: transform 180ms ease, box-shadow 180ms ease;
      }}

      .kpi-card.is-ready:hover {{
        transform: translateY(-3px);
        box-shadow: 0 20px 42px rgba(31, 42, 55, 0.12);
      }}

      .catch {{ border-top-color: var(--teal); }}
      .export {{ border-top-color: var(--gold); }}
      .satisfaction {{ border-top-color: var(--blue); }}
      .safety {{ border-top-color: var(--coral); }}

      .grid {{
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 14px;
      }}

      .panel {{
        min-height: 360px;
        padding: 22px 24px 18px;
        transition: border-color 180ms ease, box-shadow 180ms ease;
      }}

      .panel.is-focused {{
        border-color: #8aa6b8;
        box-shadow: 0 18px 42px rgba(47, 107, 154, 0.15);
      }}

      .panel svg {{
        display: block;
        width: 100%;
        height: auto;
      }}

      .weather-panel {{
        grid-column: 1 / -1;
        min-height: 270px;
      }}

      .weather-layout {{
        display: grid;
        grid-template-columns: 1fr 360px;
        gap: 26px;
        align-items: center;
      }}

      .summary {{
        padding: 20px 22px;
        border-left: 5px solid var(--coral);
        border-radius: 8px;
        background: var(--soft);
      }}

      .summary h2 {{
        margin: 0 0 10px;
        font-size: 20px;
      }}

      .summary p {{
        margin: 0;
        font-size: 17px;
        line-height: 1.55;
      }}

      .chart-title {{
        fill: var(--text);
        font-size: 23px;
        font-weight: 800;
      }}

      .chart-subtitle, .footnote {{
        fill: var(--muted);
        font-size: 13px;
      }}

      .label {{
        fill: var(--text);
        font-size: 16px;
        font-weight: 800;
      }}

      .value {{
        fill: var(--text);
        font-size: 15px;
        font-weight: 800;
      }}

      .axis {{
        fill: var(--muted);
        font-size: 12px;
      }}

      .legend {{
        fill: var(--text);
        font-size: 13px;
        font-weight: 800;
      }}

      .grid {{
        stroke: #e4e9ef;
        stroke-width: 1;
      }}

      .axis-line {{
        stroke: #a7b1bd;
        stroke-width: 1.2;
      }}

      .track {{
        fill: #edf1f5;
      }}

      .generated-at {{
        margin-top: 8px;
        color: var(--muted);
        font-size: 12px;
      }}

      @media (max-width: 980px) {{
        .sheet {{ width: min(760px, calc(100vw - 24px)); }}
        header, .weather-layout {{ grid-template-columns: 1fr; display: grid; }}
        .source {{ width: 100%; }}
        .kpis, .grid {{ grid-template-columns: 1fr; }}
        .weather-panel {{ grid-column: auto; }}
        h1 {{ font-size: 30px; }}
      }}

      @media print {{
        @page {{ size: A4 landscape; margin: 9mm; }}
        body {{ background: #fff; }}
        .sheet {{ width: 100%; min-height: auto; padding: 0; }}
        .kpi-card, .panel {{ box-shadow: none; }}
      }}
    </style>
  </head>
  <body>
    <main class="sheet">
      <header>
        <div>
          <p class="eyebrow">OCEAN &amp; FISHERIES DATA</p>
          <h1>해양수산 KPI 대시보드</h1>
          <p class="subtitle">총 {metrics['record_count']:,}건 · {esc(metrics['date_min'])} ~ {esc(metrics['date_max'])} · CSV 기반 1페이지 요약</p>
        </div>
        <aside class="source">
          <strong>{metrics['record_count']:,} records</strong>
          ocean_fisheries_sample_300_cp949 (1).csv
          <div class="generated-at" id="generated-at">HTML · CSS · JS 통합 파일</div>
        </aside>
      </header>

      <section class="kpis">
        {kpi_html}
      </section>

      <section class="grid">
        <article class="panel">
          {svg_top_ports(metrics["top_ports"])}
        </article>
        <article class="panel">
          {svg_monthly(metrics["monthly"])}
        </article>
        <article class="panel weather-panel">
          <div class="weather-layout">
            {svg_weather(metrics["weather"])}
            <aside class="summary">
              <h2>기상 위험 요약</h2>
              <p>{esc(summary)}</p>
            </aside>
          </div>
        </article>
      </section>
    </main>
    <script type="application/json" id="dashboard-data">{esc(json.dumps(metrics, ensure_ascii=False, default=str))}</script>
    <script>
      const dashboardData = JSON.parse(document.getElementById("dashboard-data").textContent);

      const formatValue = (value, format) => {{
        if (format === "money") {{
          return value >= 1000000 ? `$${{(value / 1000000).toFixed(2)}}M` : `$${{Math.round(value).toLocaleString("en-US")}}`;
        }}
        if (format === "tons") return `${{value.toLocaleString("en-US", {{ minimumFractionDigits: 2, maximumFractionDigits: 2 }})}} tons`;
        if (format === "score") return `${{value.toFixed(2)}}점`;
        return `${{Math.round(value).toLocaleString("ko-KR")}}건`;
      }};

      document.querySelectorAll(".kpi-card strong").forEach((node) => {{
        const target = Number(node.dataset.target);
        const format = node.dataset.format;
        const duration = 900;
        const start = performance.now();

        const tick = (now) => {{
          const progress = Math.min((now - start) / duration, 1);
          const eased = 1 - Math.pow(1 - progress, 3);
          node.textContent = formatValue(target * eased, format);
          if (progress < 1) requestAnimationFrame(tick);
        }};

        requestAnimationFrame(tick);
        node.closest(".kpi-card").classList.add("is-ready");
      }});

      document.querySelectorAll(".panel").forEach((panel) => {{
        panel.addEventListener("pointerenter", () => panel.classList.add("is-focused"));
        panel.addEventListener("pointerleave", () => panel.classList.remove("is-focused"));
      }});

      const generatedAt = document.getElementById("generated-at");
      generatedAt.textContent = `HTML · CSS · JS 통합 파일 · ${{dashboardData.record_count.toLocaleString("ko-KR")}}건 분석`;
    </script>
  </body>
</html>
"""


def main():
    rows = read_rows()
    metrics = build_metrics(rows)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(render_html(metrics), encoding="utf-8")
    print(OUT_PATH)
    print(f"total_catch={metrics['total_catch']:.2f}")
    print(f"total_export={metrics['total_export']:.0f}")
    print(f"avg_satisfaction={metrics['avg_satisfaction']:.2f}")
    print(f"total_safety={metrics['total_safety']}")


if __name__ == "__main__":
    main()
