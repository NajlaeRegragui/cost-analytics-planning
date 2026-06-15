const { spawn } = require("child_process");
const path = require("path");

const serverPath = process.env.POWERBI_MODELING_MCP_EXE;
if (!serverPath) {
  throw new Error("Set POWERBI_MODELING_MCP_EXE to the powerbi-modeling-mcp executable path.");
}

const connectionName = undefined;
const root = path.resolve(__dirname, "..");

const server = spawn(serverPath, ["--readwrite", "--skip-confirmation"], {
  stdio: ["pipe", "pipe", "pipe"],
  env: {
    ...process.env,
    PATH: process.env.PATH,
  },
});

let nextId = 1;
let buffer = "";
const pending = new Map();

const debugTimeout = setTimeout(() => {
  console.error(`timeout; pending=${[...pending.keys()].join(",") || "none"}`);
  server.kill();
  process.exit(2);
}, 180000);

server.stderr.on("data", (chunk) => process.stderr.write(chunk));
server.on("exit", (code) => {
  if (code !== 0) console.error(`MCP server exited with code ${code}`);
});

function send(method, params) {
  const id = nextId++;
  const payload = JSON.stringify({ jsonrpc: "2.0", id, method, params });
  server.stdin.write(`${payload}\n`);
  return new Promise((resolve, reject) => {
    pending.set(id, { resolve, reject });
  });
}

server.stdout.on("data", (chunk) => {
  buffer += chunk.toString("utf8");
  while (true) {
    const lineEnd = buffer.indexOf("\n");
    if (lineEnd === -1) return;
    const body = buffer.slice(0, lineEnd).trim();
    buffer = buffer.slice(lineEnd + 1);
    if (!body) continue;
    const msg = JSON.parse(body);
    if (msg.id && pending.has(msg.id)) {
      const { resolve, reject } = pending.get(msg.id);
      pending.delete(msg.id);
      if (msg.error) reject(new Error(JSON.stringify(msg.error)));
      else resolve(msg.result);
    }
  }
});

function csvM(file, columns, typeTransforms, quoteStyle = "QuoteStyle.Csv") {
  return `let
    Source = Csv.Document(File.Contents("${root}\\data\\${file}"), [Delimiter=",", Columns=${columns}, Encoding=65001, QuoteStyle=${quoteStyle}]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedType = Table.TransformColumnTypes(PromotedHeaders, {${typeTransforms}}, "en-US")
in
    ChangedType`;
}

const tableDefinitions = [
  {
    Name: "DimDate",
    Mode: "Import",
    MExpression: csvM(
      "DimDate.csv",
      8,
      '{"Date", type date}, {"Year", Int64.Type}, {"MonthNumber", Int64.Type}, {"MonthName", type text}, {"YearMonth", type text}, {"Quarter", type text}, {"IsMonthStart", type logical}, {"MonthEndDate", type date}',
      "QuoteStyle.None"
    ),
    Columns: [
      { Name: "Date", DataType: "DateTime", IsNullable: false, Ordinal: 0 },
      { Name: "Year", DataType: "Int64", IsNullable: false, Ordinal: 1 },
      { Name: "MonthNumber", DataType: "Int64", IsNullable: false, Ordinal: 2 },
      { Name: "MonthName", DataType: "String", IsNullable: false, Ordinal: 3 },
      { Name: "YearMonth", DataType: "String", IsNullable: false, Ordinal: 4 },
      { Name: "Quarter", DataType: "String", IsNullable: false, Ordinal: 5 },
      { Name: "IsMonthStart", DataType: "Boolean", IsNullable: false, Ordinal: 6 },
      { Name: "MonthEndDate", DataType: "DateTime", IsNullable: false, Ordinal: 7 },
    ],
  },
  {
    Name: "DimMarket",
    Mode: "Import",
    MExpression: csvM("DimMarket.csv", 8, '{"MarketKey", type text}, {"Market", type text}, {"Region", type text}, {"MarketType", type text}, {"Currency", type text}, {"EURToLocalRate", type number}, {"LocalFinanceLead", type text}, {"PlanningOwner", type text}'),
    Columns: [
      { Name: "MarketKey", DataType: "String", IsNullable: false, Ordinal: 0 },
      { Name: "Market", DataType: "String", IsNullable: false, Ordinal: 1 },
      { Name: "Region", DataType: "String", IsNullable: false, Ordinal: 2 },
      { Name: "MarketType", DataType: "String", IsNullable: false, Ordinal: 3 },
      { Name: "Currency", DataType: "String", IsNullable: false, Ordinal: 4 },
      { Name: "EURToLocalRate", DataType: "Decimal", IsNullable: false, Ordinal: 5 },
      { Name: "LocalFinanceLead", DataType: "String", IsNullable: false, Ordinal: 6 },
      { Name: "PlanningOwner", DataType: "String", IsNullable: false, Ordinal: 7 },
    ],
  },
  {
    Name: "DimProduct",
    Mode: "Import",
    MExpression: csvM("DimProduct.csv", 6, '{"ProductKey", type text}, {"Product", type text}, {"ProductFamily", type text}, {"BusinessLine", type text}, {"ListPriceEUR", type number}, {"ExpectedGrossMarginPct", type number}'),
    Columns: [
      { Name: "ProductKey", DataType: "String", IsNullable: false, Ordinal: 0 },
      { Name: "Product", DataType: "String", IsNullable: false, Ordinal: 1 },
      { Name: "ProductFamily", DataType: "String", IsNullable: false, Ordinal: 2 },
      { Name: "BusinessLine", DataType: "String", IsNullable: false, Ordinal: 3 },
      { Name: "ListPriceEUR", DataType: "Decimal", IsNullable: false, Ordinal: 4 },
      { Name: "ExpectedGrossMarginPct", DataType: "Decimal", IsNullable: false, Ordinal: 5 },
    ],
  },
  {
    Name: "DimCostCategory",
    Mode: "Import",
    MExpression: csvM("DimCostCategory.csv", 6, '{"CostCategoryKey", type text}, {"CostCategory", type text}, {"CostBehavior", type text}, {"CostGroup", type text}, {"PrimaryDriver", type text}, {"ResponsibleArea", type text}'),
    Columns: [
      { Name: "CostCategoryKey", DataType: "String", IsNullable: false, Ordinal: 0 },
      { Name: "CostCategory", DataType: "String", IsNullable: false, Ordinal: 1 },
      { Name: "CostBehavior", DataType: "String", IsNullable: false, Ordinal: 2 },
      { Name: "CostGroup", DataType: "String", IsNullable: false, Ordinal: 3 },
      { Name: "PrimaryDriver", DataType: "String", IsNullable: false, Ordinal: 4 },
      { Name: "ResponsibleArea", DataType: "String", IsNullable: false, Ordinal: 5 },
    ],
  },
  {
    Name: "FactSales",
    Mode: "Import",
    MExpression: csvM("FactSales.csv", 7, '{"MonthStartDate", type date}, {"Scenario", type text}, {"MarketKey", type text}, {"ProductKey", type text}, {"UnitsSold", Int64.Type}, {"RevenueEUR", type number}, {"RevenueLocal", type number}', "QuoteStyle.None"),
    Columns: [
      { Name: "MonthStartDate", DataType: "DateTime", IsNullable: false, Ordinal: 0 },
      { Name: "Scenario", DataType: "String", IsNullable: false, Ordinal: 1 },
      { Name: "MarketKey", DataType: "String", IsNullable: false, Ordinal: 2 },
      { Name: "ProductKey", DataType: "String", IsNullable: false, Ordinal: 3 },
      { Name: "UnitsSold", DataType: "Int64", IsNullable: false, Ordinal: 4 },
      { Name: "RevenueEUR", DataType: "Decimal", IsNullable: false, Ordinal: 5 },
      { Name: "RevenueLocal", DataType: "Decimal", IsNullable: false, Ordinal: 6 },
    ],
  },
  {
    Name: "FactCOGS",
    Mode: "Import",
    MExpression: csvM("FactCOGS.csv", 8, '{"MonthStartDate", type date}, {"Scenario", type text}, {"MarketKey", type text}, {"ProductKey", type text}, {"CostCategoryKey", type text}, {"DriverValue", type number}, {"CostAmountEUR", type number}, {"CostAmountLocal", type number}', "QuoteStyle.None"),
    Columns: [
      { Name: "MonthStartDate", DataType: "DateTime", IsNullable: false, Ordinal: 0 },
      { Name: "Scenario", DataType: "String", IsNullable: false, Ordinal: 1 },
      { Name: "MarketKey", DataType: "String", IsNullable: false, Ordinal: 2 },
      { Name: "ProductKey", DataType: "String", IsNullable: false, Ordinal: 3 },
      { Name: "CostCategoryKey", DataType: "String", IsNullable: false, Ordinal: 4 },
      { Name: "DriverValue", DataType: "Decimal", IsNullable: false, Ordinal: 5 },
      { Name: "CostAmountEUR", DataType: "Decimal", IsNullable: false, Ordinal: 6 },
      { Name: "CostAmountLocal", DataType: "Decimal", IsNullable: false, Ordinal: 7 },
    ],
  },
  {
    Name: "FactCostDrivers",
    Mode: "Import",
    MExpression: csvM("FactCostDrivers.csv", 6, '{"MonthStartDate", type date}, {"MarketKey", type text}, {"DriverType", type text}, {"ImpactArea", type text}, {"ManagementComment", type text}, {"EstimatedImpactEUR", type number}'),
    Columns: [
      { Name: "MonthStartDate", DataType: "DateTime", IsNullable: false, Ordinal: 0 },
      { Name: "MarketKey", DataType: "String", IsNullable: false, Ordinal: 1 },
      { Name: "DriverType", DataType: "String", IsNullable: false, Ordinal: 2 },
      { Name: "ImpactArea", DataType: "String", IsNullable: false, Ordinal: 3 },
      { Name: "ManagementComment", DataType: "String", IsNullable: false, Ordinal: 4 },
      { Name: "EstimatedImpactEUR", DataType: "Decimal", IsNullable: false, Ordinal: 5 },
    ],
  },
];

const relationships = [
  ["FactSales_Date", "FactSales", "MonthStartDate", "DimDate", "Date"],
  ["FactCOGS_Date", "FactCOGS", "MonthStartDate", "DimDate", "Date"],
  ["FactCostDrivers_Date", "FactCostDrivers", "MonthStartDate", "DimDate", "Date"],
  ["FactSales_Market", "FactSales", "MarketKey", "DimMarket", "MarketKey"],
  ["FactCOGS_Market", "FactCOGS", "MarketKey", "DimMarket", "MarketKey"],
  ["FactCostDrivers_Market", "FactCostDrivers", "MarketKey", "DimMarket", "MarketKey"],
  ["FactSales_Product", "FactSales", "ProductKey", "DimProduct", "ProductKey"],
  ["FactCOGS_Product", "FactCOGS", "ProductKey", "DimProduct", "ProductKey"],
  ["FactCOGS_CostCategory", "FactCOGS", "CostCategoryKey", "DimCostCategory", "CostCategoryKey"],
].map(([Name, FromTable, FromColumn, ToTable, ToColumn]) => ({
  Name,
  FromTable,
  FromColumn,
  FromCardinality: "Many",
  ToTable,
  ToColumn,
  ToCardinality: "One",
  IsActive: true,
  CrossFilteringBehavior: "OneDirection",
}));

const measures = [
  ["Revenue EUR", "SUM(FactSales[RevenueEUR])", "€#,0;€-#,0;€#,0", "Revenue"],
  ["COGS EUR", "SUM(FactCOGS[CostAmountEUR])", "€#,0;€-#,0;€#,0", "COGS"],
  ["Gross Margin EUR", "[Revenue EUR] - [COGS EUR]", "€#,0;€-#,0;€#,0", "Margin"],
  ["Gross Margin %", "DIVIDE([Gross Margin EUR], [Revenue EUR])", "0.0%", "Margin"],
  ["Units Sold", "SUM(FactSales[UnitsSold])", "#,0", "Volume"],
  ["COGS per Unit", "DIVIDE([COGS EUR], [Units Sold])", "€#,0.00;€-#,0.00;€#,0.00", "COGS"],
  ["Actual COGS EUR", "CALCULATE([COGS EUR], FactCOGS[Scenario] = \"Actual\")", "€#,0;€-#,0;€#,0", "Scenario"],
  ["Plan COGS EUR", "CALCULATE([COGS EUR], FactCOGS[Scenario] = \"Plan\")", "€#,0;€-#,0;€#,0", "Scenario"],
  ["Forecast COGS EUR", "CALCULATE([COGS EUR], FactCOGS[Scenario] = \"Forecast\")", "€#,0;€-#,0;€#,0", "Scenario"],
  ["COGS vs Plan EUR", "[Actual COGS EUR] - [Plan COGS EUR]", "€#,0;€-#,0;€#,0", "Variance"],
  ["COGS vs Plan %", "DIVIDE([COGS vs Plan EUR], [Plan COGS EUR])", "0.0%", "Variance"],
  ["Driver Impact EUR", "SUM(FactCostDrivers[EstimatedImpactEUR])", "€#,0;€-#,0;€#,0", "Drivers"],
].map(([Name, Expression, FormatString, DisplayFolder]) => ({
  TableName: "FactCOGS",
  Name,
  Expression,
  FormatString,
  DisplayFolder,
}));

async function callTool(name, request) {
  const result = await send("tools/call", { name, arguments: { request } });
  const text = result.content?.map((c) => c.text).join("\n") || JSON.stringify(result);
  console.log(`\n# ${name}\n${text}`);
  if (text.includes('"success":false') || text.includes('"success": false')) {
    throw new Error(`${name} failed: ${text}`);
  }
  return result;
}

(async () => {
  console.log("Initializing MCP server...");
  await send("initialize", {
    protocolVersion: "2025-03-26",
    capabilities: {},
    clientInfo: { name: "codex-direct-powerbi-loader", version: "1.0.0" },
  });
  server.stdin.write(
    `${JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized", params: {} })}\n`
  );

  await callTool("connection_operations", {
    operation: "Connect",
    connectionString: "data source=localhost:64063;Application Name=codex-direct-powerbi-loader",
  });

  await callTool("table_operations", {
    operation: "Create",
    connectionName,
    definitions: tableDefinitions,
    options: { continueOnError: false, useTransaction: true },
  });

  await callTool("relationship_operations", {
    operation: "Create",
    connectionName,
    definitions: relationships,
    options: { continueOnError: false, useTransaction: true },
  });

  await callTool("measure_operations", {
    operation: "Create",
    connectionName,
    definitions: measures,
    options: { continueOnError: false, useTransaction: true },
  });

  await callTool("table_operations", {
    operation: "MarkAsDateTable",
    connectionName,
    markAsDateTableDefinitions: [{ TableName: "DimDate", DateColumnName: "Date" }],
  });

  for (const name of ["DimDate", "DimMarket", "DimProduct", "DimCostCategory", "FactSales", "FactCOGS", "FactCostDrivers"]) {
    await callTool("table_operations", {
      operation: "RefreshWithXMLA",
      connectionName,
      references: [{ Name: name }],
    });
  }

  await callTool("dax_query_operations", {
    operation: "Execute",
    connectionName,
    query: "EVALUATE ROW(\"Revenue\", [Revenue EUR], \"COGS\", [COGS EUR], \"MarginPct\", [Gross Margin %], \"RowsCOGS\", COUNTROWS(FactCOGS))",
    maxRows: 10,
  });

  clearTimeout(debugTimeout);
  server.kill();
})().catch((err) => {
  clearTimeout(debugTimeout);
  console.error(err);
  server.kill();
  process.exit(1);
});
