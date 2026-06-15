# Cost Analytics & Planning

Power BI cost analytics project for planning, actuals tracking and cost-driver variance analysis across markets, products and cost categories.

![Dashboard overview](assets/screenshots/power-cost-dashboard-overview.svg)

## What This Project Contains

- A Power BI report file: `power_cost.pbix`
- Synthetic but business-realistic planning data in CSV format
- A reusable star schema with sales, COGS and cost-driver facts
- DAX measures for revenue, COGS, gross margin, scenario comparison and driver impact
- Generated documentation visuals for the model and analytical outputs

## Visual Overview

| Data model | Cost category view |
| --- | --- |
| ![Data model](assets/diagrams/data-model.svg) | ![COGS by category](assets/charts/cogs-by-category.svg) |

| Scenario trend | Market variance |
| --- | --- |
| ![Scenario trend](assets/charts/cogs-scenario-trend.svg) | ![Market variance](assets/charts/market-variance.svg) |

## Business Questions

This model is designed to answer questions such as:

- How do actual COGS compare with plan and forecast?
- Which markets and cost categories are driving variance?
- How does cost performance affect gross margin?
- Which operational driver events need management attention?

## Data Model

The semantic model follows a star schema:

- `DimDate`
- `DimMarket`
- `DimProduct`
- `DimCostCategory`
- `FactSales`
- `FactCOGS`
- `FactCostDrivers`

See [docs/data-model.md](docs/data-model.md) for tables, relationships and measure definitions.

## Getting Started

1. Open `power_cost.pbix` in Power BI Desktop.
2. Refresh the model if the CSV files were regenerated.
3. Use scenario filters to compare `Actual`, `Plan` and `Forecast`.

To regenerate the sample data:

```bash
python scripts/generate_power_cost_fake_data.py
```

To regenerate the repository visuals:

```bash
python scripts/generate_repo_assets.py
```

## Repository Structure

See [docs/repository-structure.md](docs/repository-structure.md) for the project layout.

## Notes

The dataset is synthetic and intended for portfolio, demo and analytics engineering use. It does not contain real customer, patient or financial records.
