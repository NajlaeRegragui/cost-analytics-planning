from __future__ import annotations

import csv
import html
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
ASSET_DIR = ROOT / "assets"


def read_csv(name: str) -> list[dict[str, str]]:
    with (DATA_DIR / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def ensure_dirs() -> None:
    for subdir in ["charts", "diagrams", "screenshots"]:
        (ASSET_DIR / subdir).mkdir(parents=True, exist_ok=True)


def svg_text(x: int, y: int, text: str, size: int = 14, weight: str = "400", color: str = "#243042", anchor: str = "start") -> str:
    return (
        f'<text x="{x}" y="{y}" font-family="Inter,Segoe UI,Arial,sans-serif" '
        f'font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{html.escape(text)}</text>'
    )


def write(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def fmt_m(value: float) -> str:
    return f"EUR {value / 1_000_000:.1f}M"


def chart_frame(width: int, height: int, title: str, subtitle: str = "") -> list[str]:
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#F8FAFC"/>',
        '<rect x="24" y="24" width="' + str(width - 48) + '" height="' + str(height - 48) + '" rx="8" fill="#FFFFFF" stroke="#D8DEE8"/>',
        svg_text(48, 62, title, 24, "700", "#172033"),
    ]
    if subtitle:
        parts.append(svg_text(48, 88, subtitle, 13, "400", "#64748B"))
    return parts


def generate_data_model() -> None:
    nodes = {
        "DimDate": (72, 78),
        "DimMarket": (72, 202),
        "DimProduct": (72, 326),
        "DimCostCategory": (72, 450),
        "FactSales": (430, 142),
        "FactCOGS": (430, 318),
        "FactCostDrivers": (430, 494),
    }
    fields = {
        "DimDate": ["Date", "YearMonth", "Quarter"],
        "DimMarket": ["MarketKey", "Region", "Currency"],
        "DimProduct": ["ProductKey", "BusinessLine"],
        "DimCostCategory": ["CostCategoryKey", "CostBehavior"],
        "FactSales": ["MonthStartDate", "UnitsSold", "RevenueEUR"],
        "FactCOGS": ["MonthStartDate", "CostCategoryKey", "CostAmountEUR"],
        "FactCostDrivers": ["MonthStartDate", "DriverType", "EstimatedImpactEUR"],
    }
    links = [
        ("DimDate", "FactSales"),
        ("DimDate", "FactCOGS"),
        ("DimDate", "FactCostDrivers"),
        ("DimMarket", "FactSales"),
        ("DimMarket", "FactCOGS"),
        ("DimMarket", "FactCostDrivers"),
        ("DimProduct", "FactSales"),
        ("DimProduct", "FactCOGS"),
        ("DimCostCategory", "FactCOGS"),
    ]
    parts = chart_frame(860, 650, "Power BI Semantic Model", "Star schema for cost analytics and planning")
    parts.append('<defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L8,3 L0,6 Z" fill="#94A3B8"/></marker></defs>')
    for left, right in links:
        x1, y1 = nodes[left]
        x2, y2 = nodes[right]
        parts.append(f'<line x1="{x1 + 250}" y1="{y1 + 46}" x2="{x2}" y2="{y2 + 46}" stroke="#94A3B8" stroke-width="2" marker-end="url(#arrow)"/>')
    for name, (x, y) in nodes.items():
        fill = "#EEF6FF" if name.startswith("Dim") else "#ECFDF5"
        stroke = "#60A5FA" if name.startswith("Dim") else "#34D399"
        parts.append(f'<rect x="{x}" y="{y}" width="250" height="92" rx="8" fill="{fill}" stroke="{stroke}"/>')
        parts.append(svg_text(x + 16, y + 28, name, 16, "700", "#172033"))
        for idx, field in enumerate(fields[name]):
            parts.append(svg_text(x + 16, y + 52 + idx * 17, field, 12, "400", "#475569"))
    parts.append("</svg>")
    write(ASSET_DIR / "diagrams" / "data-model.svg", "\n".join(parts))


def generate_category_chart(cogs: list[dict[str, str]], categories: dict[str, str]) -> None:
    totals: dict[str, float] = defaultdict(float)
    for row in cogs:
        if row["Scenario"] == "Actual":
            totals[categories[row["CostCategoryKey"]]] += float(row["CostAmountEUR"])
    items = sorted(totals.items(), key=lambda item: item[1], reverse=True)
    max_value = max(v for _, v in items)
    parts = chart_frame(900, 520, "Actual COGS by Cost Category", "Synthetic actuals through May 2026")
    x0, y0, bar_w, gap = 280, 130, 520, 38
    for idx, (name, value) in enumerate(items):
        y = y0 + idx * gap
        width = int((value / max_value) * bar_w)
        parts.append(svg_text(60, y + 18, name, 13, "600", "#334155"))
        parts.append(f'<rect x="{x0}" y="{y}" width="{bar_w}" height="22" rx="4" fill="#E2E8F0"/>')
        parts.append(f'<rect x="{x0}" y="{y}" width="{width}" height="22" rx="4" fill="#2563EB"/>')
        parts.append(svg_text(x0 + bar_w + 18, y + 17, fmt_m(value), 13, "600", "#172033"))
    parts.append("</svg>")
    write(ASSET_DIR / "charts" / "cogs-by-category.svg", "\n".join(parts))


def generate_trend_chart(cogs: list[dict[str, str]]) -> None:
    totals: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for row in cogs:
        totals[row["Scenario"]][row["MonthStartDate"][:7]] += float(row["CostAmountEUR"])
    months = sorted({month for scenario in totals.values() for month in scenario})
    months = [m for m in months if m <= "2026-05"]
    scenarios = [("Actual", "#DC2626"), ("Plan", "#2563EB"), ("Forecast", "#059669")]
    all_values = [totals[s][m] for s, _ in scenarios for m in months if totals[s][m]]
    min_v, max_v = min(all_values), max(all_values)
    parts = chart_frame(980, 540, "COGS Scenario Trend", "Monthly EUR COGS by scenario")
    left, top, width, height = 82, 120, 820, 330
    parts.append(f'<line x1="{left}" y1="{top + height}" x2="{left + width}" y2="{top + height}" stroke="#CBD5E1"/>')
    parts.append(f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top + height}" stroke="#CBD5E1"/>')
    for i in range(5):
        y = top + int(height * i / 4)
        value = max_v - (max_v - min_v) * i / 4
        parts.append(f'<line x1="{left}" y1="{y}" x2="{left + width}" y2="{y}" stroke="#EEF2F7"/>')
        parts.append(svg_text(left - 12, y + 4, fmt_m(value), 11, "400", "#64748B", "end"))
    for scenario, color in scenarios:
        points = []
        for idx, month in enumerate(months):
            x = left + int(width * idx / (len(months) - 1))
            value = totals[scenario][month]
            y = top + height - int((value - min_v) / (max_v - min_v) * height)
            points.append((x, y))
        d = " ".join(f"{x},{y}" for x, y in points)
        parts.append(f'<polyline points="{d}" fill="none" stroke="{color}" stroke-width="3"/>')
        for x, y in points[::4]:
            parts.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{color}"/>')
    for idx, month in enumerate(months[::3]):
        x = left + int(width * (idx * 3) / (len(months) - 1))
        parts.append(svg_text(x, top + height + 28, month, 11, "400", "#64748B", "middle"))
    for idx, (scenario, color) in enumerate(scenarios):
        x = 660 + idx * 100
        parts.append(f'<circle cx="{x}" cy="78" r="5" fill="{color}"/>')
        parts.append(svg_text(x + 12, 82, scenario, 12, "600", "#334155"))
    parts.append("</svg>")
    write(ASSET_DIR / "charts" / "cogs-scenario-trend.svg", "\n".join(parts))


def generate_market_variance(cogs: list[dict[str, str]], markets: dict[str, str]) -> dict[str, float]:
    scenario_totals: dict[tuple[str, str], float] = defaultdict(float)
    for row in cogs:
        month = row["MonthStartDate"][:7]
        if month <= "2026-05" and row["Scenario"] in {"Actual", "Plan"}:
            scenario_totals[(row["MarketKey"], row["Scenario"])] += float(row["CostAmountEUR"])
    variance = {
        markets[market]: scenario_totals[(market, "Actual")] - scenario_totals[(market, "Plan")]
        for market in markets
    }
    items = sorted(variance.items(), key=lambda item: item[1], reverse=True)
    max_abs = max(abs(v) for _, v in items)
    parts = chart_frame(900, 490, "COGS Variance by Market", "Actual minus plan through May 2026")
    center, y0, scale = 450, 132, 300 / max_abs
    parts.append(f'<line x1="{center}" y1="112" x2="{center}" y2="398" stroke="#94A3B8" stroke-width="2"/>')
    for idx, (name, value) in enumerate(items):
        y = y0 + idx * 42
        width = int(abs(value) * scale)
        x = center if value >= 0 else center - width
        color = "#DC2626" if value >= 0 else "#059669"
        parts.append(svg_text(64, y + 16, name, 13, "600", "#334155"))
        parts.append(f'<rect x="{x}" y="{y}" width="{width}" height="24" rx="4" fill="{color}"/>')
        label_x = x + width + 12 if value >= 0 else x - 12
        anchor = "start" if value >= 0 else "end"
        sign = "+" if value >= 0 else "-"
        parts.append(svg_text(label_x, y + 17, f"{sign}{fmt_m(abs(value))}", 13, "600", "#172033", anchor))
    parts.append("</svg>")
    write(ASSET_DIR / "charts" / "market-variance.svg", "\n".join(parts))
    return variance


def generate_dashboard(cogs: list[dict[str, str]], sales: list[dict[str, str]], drivers: list[dict[str, str]]) -> None:
    actual_cogs = sum(float(r["CostAmountEUR"]) for r in cogs if r["Scenario"] == "Actual")
    actual_revenue = sum(float(r["RevenueEUR"]) for r in sales if r["Scenario"] == "Actual")
    actual_units = sum(float(r["UnitsSold"]) for r in sales if r["Scenario"] == "Actual")
    plan_cogs = sum(float(r["CostAmountEUR"]) for r in cogs if r["Scenario"] == "Plan" and r["MonthStartDate"][:7] <= "2026-05")
    variance = actual_cogs - plan_cogs
    driver_impact = sum(float(r["EstimatedImpactEUR"]) for r in drivers)
    margin = (actual_revenue - actual_cogs) / actual_revenue
    kpis = [
        ("Revenue", fmt_m(actual_revenue), "Actual scenario"),
        ("COGS", fmt_m(actual_cogs), "Actual scenario"),
        ("Gross Margin", f"{margin:.1%}", "Revenue less COGS"),
        ("Units", f"{actual_units:,.0f}", "Devices and services"),
        ("COGS vs Plan", f"{variance / 1_000_000:+.1f}M", "Through May 2026"),
        ("Driver Impact", fmt_m(driver_impact), "Management comments"),
    ]
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="720" viewBox="0 0 1200 720">',
        '<rect width="1200" height="720" fill="#F8FAFC"/>',
        svg_text(48, 64, "Cost Analytics & Planning", 30, "800", "#111827"),
        svg_text(48, 92, "Power BI dashboard preview generated from repository CSV data", 14, "400", "#64748B"),
    ]
    for idx, (label, value, note) in enumerate(kpis):
        col, row = idx % 3, idx // 3
        x, y = 48 + col * 368, 124 + row * 132
        parts.append(f'<rect x="{x}" y="{y}" width="330" height="104" rx="8" fill="#FFFFFF" stroke="#D8DEE8"/>')
        parts.append(svg_text(x + 22, y + 30, label, 13, "700", "#64748B"))
        parts.append(svg_text(x + 22, y + 66, value, 28, "800", "#172033"))
        parts.append(svg_text(x + 22, y + 88, note, 12, "400", "#94A3B8"))
    parts.append('<rect x="48" y="414" width="512" height="238" rx="8" fill="#FFFFFF" stroke="#D8DEE8"/>')
    parts.append(svg_text(72, 450, "Cost Driver Themes", 18, "700", "#172033"))
    themes: dict[str, float] = defaultdict(float)
    for row in drivers:
        themes[row["DriverType"]] += float(row["EstimatedImpactEUR"])
    for idx, (theme, value) in enumerate(sorted(themes.items(), key=lambda item: item[1], reverse=True)):
        y = 490 + idx * 44
        parts.append(f'<circle cx="82" cy="{y - 5}" r="5" fill="#2563EB"/>')
        parts.append(svg_text(100, y, theme, 14, "600", "#334155"))
        parts.append(svg_text(520, y, fmt_m(value), 14, "700", "#172033", "end"))
    parts.append('<rect x="600" y="414" width="552" height="238" rx="8" fill="#FFFFFF" stroke="#D8DEE8"/>')
    parts.append(svg_text(624, 450, "Executive Readout", 18, "700", "#172033"))
    notes = [
        "Actual COGS runs above plan in selected emerging markets.",
        "Materials and direct labor represent the largest cost pools.",
        "Supplier price increases and freight surcharges explain major drivers.",
        "Scenario comparison supports monthly planning and variance reviews.",
    ]
    for idx, note in enumerate(notes):
        y = 490 + idx * 38
        parts.append(svg_text(624, y, f"- {note}", 14, "400", "#334155"))
    parts.append("</svg>")
    write(ASSET_DIR / "screenshots" / "power-cost-dashboard-overview.svg", "\n".join(parts))


def main() -> None:
    ensure_dirs()
    cogs = read_csv("FactCOGS.csv")
    sales = read_csv("FactSales.csv")
    drivers = read_csv("FactCostDrivers.csv")
    markets = {row["MarketKey"]: row["Market"] for row in read_csv("DimMarket.csv")}
    categories = {row["CostCategoryKey"]: row["CostCategory"] for row in read_csv("DimCostCategory.csv")}
    generate_data_model()
    generate_category_chart(cogs, categories)
    generate_trend_chart(cogs)
    generate_market_variance(cogs, markets)
    generate_dashboard(cogs, sales, drivers)


if __name__ == "__main__":
    main()
