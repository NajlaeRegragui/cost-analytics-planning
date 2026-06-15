# Repository Structure

```text
.
|-- assets/
|   |-- charts/
|   |-- diagrams/
|   `-- screenshots/
|-- data/
|   |-- DimCostCategory.csv
|   |-- DimDate.csv
|   |-- DimMarket.csv
|   |-- DimProduct.csv
|   |-- FactCOGS.csv
|   |-- FactCostDrivers.csv
|   `-- FactSales.csv
|-- docs/
|   |-- data-model.md
|   `-- repository-structure.md
|-- scripts/
|   |-- generate_power_cost_fake_data.py
|   |-- generate_repo_assets.py
|   `-- mcp_powerbi_import.js
|-- power_cost.pbix
`-- README.md
```

## Conventions

- Source data lives in `data/` as UTF-8 CSV files.
- Power BI semantic model automation lives in `scripts/`.
- Generated visual documentation lives in `assets/`.
- The `.pbix` file is kept at the repository root for quick opening in Power BI Desktop.
