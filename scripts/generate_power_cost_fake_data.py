from __future__ import annotations

import csv
import math
import random
from datetime import date, timedelta
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"


MARKETS = [
    ("DE", "Germany", "DACH", "Mature", "EUR", 1.00, "Anna Keller"),
    ("NL", "Netherlands", "Western Europe", "Mature", "EUR", 1.00, "Sven de Vries"),
    ("PL", "Poland", "Emerging Europe", "Emerging", "PLN", 4.35, "Marta Nowak"),
    ("TR", "Turkey", "Emerging EMEA", "Emerging", "TRY", 35.80, "Emre Yilmaz"),
    ("SA", "Saudi Arabia", "Emerging MEA", "Emerging", "SAR", 4.05, "Noura Al Saud"),
    ("ZA", "South Africa", "Emerging Africa", "Emerging", "ZAR", 19.60, "Thabo Mokoena"),
]

PRODUCTS = [
    ("P100", "LifeVest WCD", "Wearable Defibrillator", "Core Therapy", 10400, 0.42),
    ("P200", "Cardiac Monitor", "Monitoring Device", "Device", 3200, 0.25),
    ("P300", "Patient Service Kit", "Consumables", "Service Kit", 440, 0.18),
    ("P400", "Remote Care Subscription", "Software & Service", "Recurring Service", 290, 0.15),
]

COST_CATEGORIES = [
    ("C010", "Materials", "Variable", "Bill of Materials", "Units shipped", "Operations"),
    ("C020", "Direct Labor", "Variable", "Production labor", "Production hours", "Operations"),
    ("C030", "Logistics", "Variable", "Freight and distribution", "Shipments", "Supply Chain"),
    ("C040", "Warranty", "Variable", "Returns and service claims", "Installed base", "Service"),
    ("C050", "Manufacturing Overhead", "Fixed", "Factory overhead", "Absorption rate", "Operations"),
    ("C060", "Regulatory & QA", "Fixed", "Quality and compliance", "Market complexity", "Quality"),
    ("C070", "Inventory Adjustment", "Semi-variable", "Scrap and write-offs", "Inventory aging", "Finance"),
]

MONTHS = []
current = date(2025, 1, 1)
while current <= date(2026, 12, 1):
    MONTHS.append(current)
    if current.month == 12:
        current = date(current.year + 1, 1, 1)
    else:
        current = date(current.year, current.month + 1, 1)


def write_csv(path: Path, headers: list[str], rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)


def end_of_month(d: date) -> date:
    if d.month == 12:
        return date(d.year, 12, 31)
    return date(d.year, d.month + 1, 1) - timedelta(days=1)


def build_date_rows() -> list[dict[str, object]]:
    rows = []
    d = date(2025, 1, 1)
    while d <= date(2026, 12, 31):
        rows.append(
            {
                "Date": d.isoformat(),
                "Year": d.year,
                "MonthNumber": d.month,
                "MonthName": d.strftime("%b"),
                "YearMonth": f"{d.year}-{d.month:02d}",
                "Quarter": f"Q{((d.month - 1) // 3) + 1}",
                "IsMonthStart": d.day == 1,
                "MonthEndDate": end_of_month(d).isoformat(),
            }
        )
        d += timedelta(days=1)
    return rows


def scenario_multiplier(month: date, scenario: str) -> float:
    if scenario == "Plan":
        return 1.0
    if scenario == "Forecast":
        return 1.0 + (0.025 if month >= date(2026, 4, 1) else 0.01)
    return 1.0


def generate() -> None:
    random.seed(42)
    market_rows = [
        {
            "MarketKey": key,
            "Market": name,
            "Region": region,
            "MarketType": mtype,
            "Currency": currency,
            "EURToLocalRate": rate,
            "LocalFinanceLead": lead,
            "PlanningOwner": "Cost Analytics & Planning",
        }
        for key, name, region, mtype, currency, rate, lead in MARKETS
    ]
    product_rows = [
        {
            "ProductKey": key,
            "Product": product,
            "ProductFamily": family,
            "BusinessLine": line,
            "ListPriceEUR": price,
            "ExpectedGrossMarginPct": margin,
        }
        for key, product, family, line, price, margin in PRODUCTS
    ]
    cost_rows = [
        {
            "CostCategoryKey": key,
            "CostCategory": name,
            "CostBehavior": behavior,
            "CostGroup": group,
            "PrimaryDriver": driver,
            "ResponsibleArea": area,
        }
        for key, name, behavior, group, driver, area in COST_CATEGORIES
    ]

    sales_rows: list[dict[str, object]] = []
    cost_fact_rows: list[dict[str, object]] = []
    driver_rows: list[dict[str, object]] = []

    market_volume = {"DE": 92, "NL": 34, "PL": 28, "TR": 21, "SA": 19, "ZA": 16}
    product_mix = {"P100": 1.0, "P200": 0.72, "P300": 2.35, "P400": 1.65}
    cost_split = {
        "C010": 0.48,
        "C020": 0.16,
        "C030": 0.09,
        "C040": 0.07,
        "C050": 0.12,
        "C060": 0.05,
        "C070": 0.03,
    }
    cogs_base = {"P100": 6100, "P200": 1950, "P300": 255, "P400": 130}

    for month in MONTHS:
        for scenario in ["Plan", "Forecast", "Actual"]:
            if scenario == "Actual" and month > date(2026, 5, 1):
                continue
            for market_key, market, _, market_type, _, fx_rate, _ in MARKETS:
                emerging_pressure = 1.06 if market_type == "Emerging" else 1.0
                for product_key, product, _, _, list_price, _ in PRODUCTS:
                    seasonality = 1 + 0.11 * math.sin((month.month - 1) / 12 * 2 * math.pi)
                    growth = 1 + ((month.year - 2025) * 0.09) + ((month.month - 1) * 0.004)
                    base_units = market_volume[market_key] * product_mix[product_key] * seasonality * growth
                    scenario_units = base_units * scenario_multiplier(month, scenario)
                    noise = random.uniform(0.93, 1.08) if scenario == "Actual" else random.uniform(0.98, 1.03)
                    units = max(1, round(scenario_units * noise))
                    price_discount = 0.91 if market_type == "Emerging" else 0.96
                    if scenario == "Actual" and market_key in ("TR", "ZA") and month >= date(2026, 2, 1):
                        price_discount -= 0.025
                    revenue_eur = units * list_price * price_discount
                    sales_rows.append(
                        {
                            "MonthStartDate": month.isoformat(),
                            "Scenario": scenario,
                            "MarketKey": market_key,
                            "ProductKey": product_key,
                            "UnitsSold": units,
                            "RevenueEUR": round(revenue_eur, 2),
                            "RevenueLocal": round(revenue_eur * fx_rate, 2),
                        }
                    )

                    base_cogs_per_unit = cogs_base[product_key] * emerging_pressure
                    actual_shock = 1.0
                    if scenario == "Actual" and market_key in ("PL", "TR") and month >= date(2026, 3, 1):
                        actual_shock += 0.055
                    if scenario == "Actual" and product_key == "P100" and month in (date(2025, 10, 1), date(2026, 4, 1)):
                        actual_shock += 0.045

                    for cost_key, cost_name, behavior, *_ in COST_CATEGORIES:
                        fixed_boost = 1.0 if behavior != "Fixed" else (1.18 / max(units, 1) * 100 if units < 30 else 1.0)
                        amount_eur = (
                            units
                            * base_cogs_per_unit
                            * cost_split[cost_key]
                            * scenario_multiplier(month, scenario)
                            * actual_shock
                            * fixed_boost
                        )
                        if cost_key == "C030" and scenario == "Actual" and market_key in ("SA", "ZA"):
                            amount_eur *= 1.12
                        if cost_key == "C070" and scenario == "Actual" and month.month in (3, 9):
                            amount_eur *= 1.85
                        amount_eur *= random.uniform(0.96, 1.04) if scenario == "Actual" else random.uniform(0.99, 1.01)
                        driver_value = units
                        if cost_key == "C020":
                            driver_value = round(units * random.uniform(1.8, 2.4), 1)
                        elif cost_key == "C030":
                            driver_value = max(1, round(units / random.uniform(8, 14)))
                        elif cost_key == "C040":
                            driver_value = round(units * random.uniform(0.015, 0.045), 2)
                        elif cost_key in ("C050", "C060"):
                            driver_value = 1
                        elif cost_key == "C070":
                            driver_value = round(units * random.uniform(0.01, 0.06), 2)

                        cost_fact_rows.append(
                            {
                                "MonthStartDate": month.isoformat(),
                                "Scenario": scenario,
                                "MarketKey": market_key,
                                "ProductKey": product_key,
                                "CostCategoryKey": cost_key,
                                "DriverValue": driver_value,
                                "CostAmountEUR": round(amount_eur, 2),
                                "CostAmountLocal": round(amount_eur * fx_rate, 2),
                            }
                        )

                    if scenario == "Actual":
                        if market_key in ("PL", "TR") and month >= date(2026, 3, 1):
                            driver_rows.append(
                                {
                                    "MonthStartDate": month.isoformat(),
                                    "MarketKey": market_key,
                                    "DriverType": "Supplier price increase",
                                    "ImpactArea": "Materials",
                                    "ManagementComment": "Material inflation above forecast; renegotiate supplier tiers.",
                                    "EstimatedImpactEUR": round(units * cogs_base[product_key] * 0.025, 2),
                                }
                            )
                        if market_key in ("SA", "ZA") and product_key == "P100":
                            driver_rows.append(
                                {
                                    "MonthStartDate": month.isoformat(),
                                    "MarketKey": market_key,
                                    "DriverType": "Freight lane surcharge",
                                    "ImpactArea": "Logistics",
                                    "ManagementComment": "Premium freight used to protect patient delivery SLA.",
                                    "EstimatedImpactEUR": round(units * 92, 2),
                                }
                            )

    write_csv(
        DATA_DIR / "DimDate.csv",
        ["Date", "Year", "MonthNumber", "MonthName", "YearMonth", "Quarter", "IsMonthStart", "MonthEndDate"],
        build_date_rows(),
    )
    write_csv(
        DATA_DIR / "DimMarket.csv",
        ["MarketKey", "Market", "Region", "MarketType", "Currency", "EURToLocalRate", "LocalFinanceLead", "PlanningOwner"],
        market_rows,
    )
    write_csv(
        DATA_DIR / "DimProduct.csv",
        ["ProductKey", "Product", "ProductFamily", "BusinessLine", "ListPriceEUR", "ExpectedGrossMarginPct"],
        product_rows,
    )
    write_csv(
        DATA_DIR / "DimCostCategory.csv",
        ["CostCategoryKey", "CostCategory", "CostBehavior", "CostGroup", "PrimaryDriver", "ResponsibleArea"],
        cost_rows,
    )
    write_csv(
        DATA_DIR / "FactSales.csv",
        ["MonthStartDate", "Scenario", "MarketKey", "ProductKey", "UnitsSold", "RevenueEUR", "RevenueLocal"],
        sales_rows,
    )
    write_csv(
        DATA_DIR / "FactCOGS.csv",
        ["MonthStartDate", "Scenario", "MarketKey", "ProductKey", "CostCategoryKey", "DriverValue", "CostAmountEUR", "CostAmountLocal"],
        cost_fact_rows,
    )
    write_csv(
        DATA_DIR / "FactCostDrivers.csv",
        ["MonthStartDate", "MarketKey", "DriverType", "ImpactArea", "ManagementComment", "EstimatedImpactEUR"],
        driver_rows,
    )


if __name__ == "__main__":
    generate()
