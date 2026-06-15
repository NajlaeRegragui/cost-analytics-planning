# Data Model

The project uses a compact star schema for cost analytics and planning.

## Tables

| Table | Type | Grain | Purpose |
| --- | --- | --- | --- |
| `DimDate` | Dimension | One row per calendar date | Calendar filtering, month and quarter grouping |
| `DimMarket` | Dimension | One row per market | Regional, currency and ownership attributes |
| `DimProduct` | Dimension | One row per product | Product family and pricing attributes |
| `DimCostCategory` | Dimension | One row per cost category | Cost behavior, driver and responsible area |
| `FactSales` | Fact | Month, scenario, market, product | Units, revenue in EUR and local currency |
| `FactCOGS` | Fact | Month, scenario, market, product, cost category | COGS, drivers and local currency amounts |
| `FactCostDrivers` | Fact | Month, market, driver event | Management comments and estimated cost impacts |

## Relationships

| From | To | Cardinality |
| --- | --- | --- |
| `FactSales[MonthStartDate]` | `DimDate[Date]` | Many-to-one |
| `FactCOGS[MonthStartDate]` | `DimDate[Date]` | Many-to-one |
| `FactCostDrivers[MonthStartDate]` | `DimDate[Date]` | Many-to-one |
| `FactSales[MarketKey]` | `DimMarket[MarketKey]` | Many-to-one |
| `FactCOGS[MarketKey]` | `DimMarket[MarketKey]` | Many-to-one |
| `FactCostDrivers[MarketKey]` | `DimMarket[MarketKey]` | Many-to-one |
| `FactSales[ProductKey]` | `DimProduct[ProductKey]` | Many-to-one |
| `FactCOGS[ProductKey]` | `DimProduct[ProductKey]` | Many-to-one |
| `FactCOGS[CostCategoryKey]` | `DimCostCategory[CostCategoryKey]` | Many-to-one |

## Core Measures

| Measure | Definition |
| --- | --- |
| `Revenue EUR` | `SUM(FactSales[RevenueEUR])` |
| `COGS EUR` | `SUM(FactCOGS[CostAmountEUR])` |
| `Gross Margin EUR` | `[Revenue EUR] - [COGS EUR]` |
| `Gross Margin %` | `DIVIDE([Gross Margin EUR], [Revenue EUR])` |
| `Units Sold` | `SUM(FactSales[UnitsSold])` |
| `COGS per Unit` | `DIVIDE([COGS EUR], [Units Sold])` |
| `Actual COGS EUR` | Actual scenario COGS |
| `Plan COGS EUR` | Plan scenario COGS |
| `Forecast COGS EUR` | Forecast scenario COGS |
| `COGS vs Plan EUR` | `[Actual COGS EUR] - [Plan COGS EUR]` |
| `COGS vs Plan %` | `DIVIDE([COGS vs Plan EUR], [Plan COGS EUR])` |
| `Driver Impact EUR` | `SUM(FactCostDrivers[EstimatedImpactEUR])` |
