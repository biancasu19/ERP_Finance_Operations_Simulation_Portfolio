import fs from "node:fs/promises";
import path from "node:path";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const root = path.resolve(".");
const outputDir = path.join(root, "output", "excel");

const workbooks = [
  {
    title: "ERP 來源資料表",
    sourceDir: path.join(root, "data"),
    outputFile: path.join(outputDir, "ERP來源資料表.xlsx"),
  },
  {
    title: "ERP 產出報表",
    sourceDir: path.join(root, "output", "reports"),
    outputFile: path.join(outputDir, "ERP產出報表.xlsx"),
  },
];

const sheetNameMap = {
  "products.csv": "產品主檔",
  "materials.csv": "材料主檔",
  "bom.csv": "物料清單",
  "routing.csv": "製程途程",
  "customers.csv": "客戶主檔",
  "suppliers.csv": "供應商主檔",
  "sales_orders.csv": "銷售訂單",
  "purchase_orders.csv": "採購訂單",
  "production_orders.csv": "生產製令",
  "receipts.csv": "收款資料",
  "payments.csv": "付款資料",
  "ar_subledger.csv": "應收帳款子帳",
  "ap_subledger.csv": "應付帳款子帳",
  "standard_cost.csv": "標準成本",
  "material_issue.csv": "領料明細",
  "production_cost.csv": "生產成本",
  "cost_variance_analysis.csv": "成本差異分析",
  "rm_inventory_reconciliation.csv": "原料庫存勾稽",
  "fg_inventory_reconciliation.csv": "製成品庫存勾稽",
  "gl_journal_entries.csv": "總帳傳票",
  "trial_balance.csv": "試算表",
  "income_statement.csv": "損益表",
  "reconciliation_checks.csv": "勾稽檢查",
};

function csvRows(csvText) {
  return csvText
    .replace(/^\uFEFF/, "")
    .trimEnd()
    .split(/\r?\n/)
    .map((line) => {
      const cells = [];
      let cell = "";
      let inQuotes = false;
      for (let index = 0; index < line.length; index += 1) {
        const char = line[index];
        const next = line[index + 1];
        if (char === '"' && inQuotes && next === '"') {
          cell += '"';
          index += 1;
        } else if (char === '"') {
          inQuotes = !inQuotes;
        } else if (char === "," && !inQuotes) {
          cells.push(cell);
          cell = "";
        } else {
          cell += char;
        }
      }
      cells.push(cell);
      return cells;
    });
}

const integerHeaders = new Set([
  "數量",
  "採購數量",
  "銷售數量",
  "完工數量",
  "可用數量",
  "原料期初數量",
  "製成品期初數量",
  "分錄行號",
]);

const decimalHeaders = new Set([
  "單價",
  "單位成本",
  "標準用量",
  "標準工時",
  "標準人工費率",
  "標準製費率",
  "實際人工工時",
  "實際人工費率",
  "實際製費率",
  "未稅銷貨金額",
  "銷項稅額",
  "含稅發票金額",
  "已收款金額",
  "應收帳款餘額",
  "未稅採購金額",
  "進項稅額",
  "已付款金額",
  "應付帳款餘額",
  "標準材料成本",
  "標準人工成本",
  "標準製費成本",
  "標準單位成本",
  "領料數量",
  "領料金額",
  "實際材料成本",
  "實際人工成本",
  "實際製費成本",
  "實際總成本",
  "實際單位成本",
  "標準總成本",
  "總差異",
  "差異率",
  "原料期初單位成本",
  "製成品期初單位成本",
  "期初金額",
  "採購金額",
  "期末數量",
  "期末金額",
  "完工入庫金額",
  "可用金額",
  "平均單位成本",
  "銷貨成本",
  "借方金額",
  "貸方金額",
  "餘額",
  "金額",
  "子帳或明細金額",
  "總帳金額",
  "差異",
  "標準售價",
]);

const dateHeaders = new Set(["日期"]);

function parseTypedValue(value, header) {
  const text = String(value ?? "").trim();
  if (text === "") return null;
  if (dateHeaders.has(header)) {
    const normalized = text.replaceAll("/", "-");
    const date = new Date(`${normalized}T00:00:00`);
    return Number.isNaN(date.getTime()) ? text : date;
  }
  if (integerHeaders.has(header) || decimalHeaders.has(header)) {
    const percent = text.endsWith("%");
    const negative = text.startsWith("(") && text.endsWith(")");
    const cleaned = text.replaceAll(",", "").replace("%", "").replace("(", "").replace(")", "");
    let numeric = Number(cleaned);
    if (negative) numeric *= -1;
    if (percent) numeric /= 100;
    return Number.isNaN(numeric) ? text : numeric;
  }
  return text;
}

function typedRows(rows) {
  const headers = rows[0] ?? [];
  return rows.map((row, rowIndex) => {
    if (rowIndex === 0) return row;
    return row.map((value, colIndex) => parseTypedValue(value, headers[colIndex]));
  });
}

function columnLetter(columnNumber) {
  let letter = "";
  while (columnNumber > 0) {
    const remainder = (columnNumber - 1) % 26;
    letter = String.fromCharCode(65 + remainder) + letter;
    columnNumber = Math.floor((columnNumber - 1) / 26);
  }
  return letter;
}

function safeSheetName(fileName, usedNames) {
  const base = (sheetNameMap[fileName] ?? fileName.replace(/\.csv$/i, "")).slice(0, 31);
  let name = base;
  let suffix = 2;
  while (usedNames.has(name)) {
    name = `${base.slice(0, 28)}_${suffix}`;
    suffix += 1;
  }
  usedNames.add(name);
  return name;
}

async function listCsvFiles(dir) {
  const files = [];
  async function walk(current) {
    const entries = await fs.readdir(current, { withFileTypes: true });
    for (const entry of entries) {
      const fullPath = path.join(current, entry.name);
      if (entry.isDirectory()) {
        await walk(fullPath);
      } else if (entry.isFile() && entry.name.toLowerCase().endsWith(".csv")) {
        files.push(fullPath);
      }
    }
  }
  await walk(dir);
  return files.sort((a, b) => a.localeCompare(b, "zh-Hant"));
}

async function buildWorkbook(config) {
  const workbook = Workbook.create();
  const files = await listCsvFiles(config.sourceDir);
  const usedNames = new Set();

  for (const file of files) {
    const csvText = await fs.readFile(file, "utf8");
    const rows = csvRows(csvText);
    const values = typedRows(rows);
    const sheetName = safeSheetName(path.basename(file), usedNames);
    const sheet = workbook.worksheets.add(sheetName);
    const rowCount = rows.length;
    const colCount = rows[0]?.length ?? 1;
    const lastColumn = columnLetter(colCount);
    const usedRangeAddress = `A1:${lastColumn}${rowCount}`;

    sheet.getRange(usedRangeAddress).values = values;
    sheet.showGridLines = false;
    sheet.freezePanes.freezeRows(1);

    const usedRange = sheet.getRange(usedRangeAddress);
    usedRange.format = {
      font: { name: "Microsoft JhengHei", size: 11, color: "#000000" },
      borders: { preset: "inside", style: "thin", color: "#E5E7EB" },
      wrapText: false,
    };

    const header = sheet.getRange(`A1:${lastColumn}1`);
    header.format = {
      fill: "#D9EAF7",
      font: { bold: true, color: "#000000", name: "Microsoft JhengHei", size: 11 },
      wrapText: false,
    };
    header.format.rowHeight = 24;

    for (let col = 1; col <= colCount; col += 1) {
      const maxLength = rows.reduce((max, row) => {
        const value = row[col - 1] ?? "";
        return Math.max(max, String(value).length);
      }, 0);
      const width = Math.min(Math.max(maxLength + 4, 12), 28);
      sheet.getRange(`${columnLetter(col)}:${columnLetter(col)}`).format.columnWidth = width;
    }

    const body = rowCount > 1 ? sheet.getRange(`A2:${lastColumn}${rowCount}`) : null;
    if (body) {
      body.format = {
        font: { name: "Microsoft JhengHei", size: 11, color: "#000000" },
        fill: "#FFFFFF",
        wrapText: false,
      };
    }

    rows[0].forEach((headerText, index) => {
      const column = columnLetter(index + 1);
      const columnRange = rowCount > 1 ? sheet.getRange(`${column}2:${column}${rowCount}`) : null;
      if (!columnRange) return;
      if (dateHeaders.has(headerText)) {
        columnRange.format.numberFormat = "yyyy/m/d";
      } else if (integerHeaders.has(headerText)) {
        columnRange.format.numberFormat = "#,##0";
      } else if (headerText === "差異率" || headerText === "毛利率") {
        columnRange.format.numberFormat = "0.00%";
      } else if (decimalHeaders.has(headerText)) {
        columnRange.format.numberFormat = "#,##0.00";
      }
    });

    if (sheetName === "損益表" && rowCount >= 5) {
      sheet.getRange("B5").format.numberFormat = "0.00%";
    }
  }

  await fs.mkdir(path.dirname(config.outputFile), { recursive: true });
  const xlsx = await SpreadsheetFile.exportXlsx(workbook);
  await xlsx.save(config.outputFile);
  return config.outputFile;
}

for (const config of workbooks) {
  try {
    const outputFile = await buildWorkbook(config);
    console.log(`${config.title}: ${outputFile}`);
  } catch (error) {
    console.error(`${config.title} 匯出失敗：${error?.message ?? error}`);
    process.exitCode = 1;
    break;
  }
}
