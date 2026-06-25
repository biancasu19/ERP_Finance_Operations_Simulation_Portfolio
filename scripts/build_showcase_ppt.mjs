import fs from "node:fs/promises";
import path from "node:path";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const root = process.cwd();
const outputDir = path.join(root, "output", "ppt");
const previewDir = path.join(outputDir, "preview");
const finalPptx = path.join(outputDir, "ERP財務營運流程模擬平台_展示簡報.pptx");

const kpis = JSON.parse(await fs.readFile(path.join(root, "output", "reports", "kpis.json"), "utf8"));

const colors = {
  ink: "#111827",
  muted: "#4B5563",
  faint: "#F3F4F6",
  panel: "#F8FAFC",
  line: "#D1D5DB",
  blue: "#D9EAF7",
  blueDark: "#1F4E78",
  green: "#DFF3E6",
  amber: "#FEF3C7",
};

const font = "Microsoft JhengHei";
const page = { left: 72, top: 58, width: 1136, height: 604 };

function money(value) {
  return Number(value).toLocaleString("zh-TW", { maximumFractionDigits: 0 });
}

function pct(value) {
  return `${(Number(value) * 100).toFixed(2)}%`;
}

function addText(slide, text, position, style = {}) {
  const shape = slide.shapes.add({
    geometry: "textbox",
    position,
    fill: "none",
    line: { style: "solid", fill: "none", width: 0 },
  });
  shape.text = text;
  shape.text.style = {
    typeface: font,
    fontSize: style.fontSize ?? 20,
    bold: style.bold ?? false,
    color: style.color ?? colors.ink,
    alignment: style.alignment ?? "left",
    lineSpacing: style.lineSpacing ?? 1.05,
    insets: style.insets ?? { top: 2, right: 2, bottom: 2, left: 2 },
  };
  return shape;
}

function addTitle(slide, title, subtitle = "") {
  addText(slide, title, { left: page.left, top: 48, width: 780, height: 58 }, {
    fontSize: 38,
    bold: true,
    color: colors.ink,
  });
  if (subtitle) {
    addText(slide, subtitle, { left: page.left, top: 106, width: 910, height: 34 }, {
      fontSize: 18,
      color: colors.muted,
    });
  }
  slide.shapes.add({
    geometry: "rect",
    position: { left: page.left, top: 148, width: 1136, height: 2 },
    fill: colors.line,
    line: { style: "solid", fill: "none", width: 0 },
  });
}

function addFooter(slide, index) {
  addText(slide, "ERP Finance & Operations Simulation Portfolio", {
    left: page.left,
    top: 684,
    width: 460,
    height: 20,
  }, { fontSize: 12, color: "#6B7280" });
  addText(slide, String(index).padStart(2, "0"), {
    left: 1166,
    top: 684,
    width: 42,
    height: 20,
  }, { fontSize: 12, color: "#6B7280", alignment: "right" });
}

function addPanel(slide, x, y, w, h, fill = colors.panel) {
  return slide.shapes.add({
    geometry: "roundRect",
    position: { left: x, top: y, width: w, height: h },
    fill,
    line: { style: "solid", fill: colors.line, width: 1 },
    borderRadius: "rounded-lg",
  });
}

function addMetric(slide, label, value, x, y, w = 250, h = 112) {
  addPanel(slide, x, y, w, h, "#FFFFFF");
  addText(slide, label, { left: x + 22, top: y + 18, width: w - 44, height: 26 }, {
    fontSize: 16,
    bold: true,
    color: colors.muted,
  });
  addText(slide, value, { left: x + 22, top: y + 48, width: w - 44, height: 44 }, {
    fontSize: 34,
    bold: true,
    color: colors.ink,
  });
}

function addBullets(slide, items, x, y, w, fontSize = 20, lineHeight = 42) {
  items.forEach((item, index) => {
    addText(slide, "•", { left: x, top: y + index * lineHeight, width: 24, height: 28 }, {
      fontSize,
      bold: true,
      color: colors.blueDark,
    });
    addText(slide, item, { left: x + 32, top: y + index * lineHeight, width: w - 32, height: 34 }, {
      fontSize,
      color: colors.ink,
    });
  });
}

function addTable(slide, values, x, y, w, h, widths) {
  const table = slide.tables.add({
    rows: values.length,
    columns: values[0].length,
    left: x,
    top: y,
    width: w,
    height: h,
    values,
    columnWidths: widths,
  });
  table.borders.assign({ style: "solid", fill: colors.line, width: 1 });
  table.cells.block({ row: 0, column: 0, rowCount: 1, columnCount: values[0].length }).assign({
    fill: colors.blue,
    textStyle: { typeface: font, fontSize: 15, bold: true, color: colors.ink },
    margins: { left: 8, right: 8, top: 6, bottom: 6 },
  });
  table.cells.block({ row: 1, column: 0, rowCount: values.length - 1, columnCount: values[0].length }).assign({
    fill: "#FFFFFF",
    textStyle: { typeface: font, fontSize: 14, color: colors.ink },
    margins: { left: 8, right: 8, top: 5, bottom: 5 },
  });
  return table;
}

function addFlowNode(slide, label, x, y, w, fill = "#FFFFFF") {
  addPanel(slide, x, y, w, 62, fill);
  addText(slide, label, { left: x + 12, top: y + 12, width: w - 24, height: 42 }, {
    fontSize: 17,
    bold: true,
    alignment: "center",
    lineSpacing: 1,
  });
}

function addArrow(slide, x, y) {
  addText(slide, "→", { left: x, top: y, width: 34, height: 34 }, {
    fontSize: 28,
    bold: true,
    color: colors.blueDark,
    alignment: "center",
  });
}

const presentation = Presentation.create({ slideSize: { width: 1280, height: 720 } });

// 1. Cover
{
  const slide = presentation.slides.add();
  slide.background.fill = "#FFFFFF";
  addText(slide, "ERP 財務與營運流程模擬平台", { left: 82, top: 118, width: 860, height: 70 }, {
    fontSize: 52,
    bold: true,
  });
  addText(slide, "Python 自動化重建銷售、採購、生產、庫存、成本、子帳、總帳與勾稽報表", {
    left: 86,
    top: 210,
    width: 890,
    height: 62,
  }, { fontSize: 24, color: colors.muted });
  addPanel(slide, 86, 332, 1040, 176, colors.panel);
  addText(slide, "作品定位", { left: 116, top: 356, width: 180, height: 34 }, {
    fontSize: 24,
    bold: true,
    color: colors.blueDark,
  });
  addBullets(slide, [
    "展示 ERP 上下游資料流，而不是單一畫面操作",
    "用財會與成本邏輯說明單據如何形成子帳、總帳與財報",
    "可作為 ERP 顧問、訓練師、財會系統導入面試展示材料",
  ], 116, 404, 940, 18, 32);
  addFooter(slide, 1);
}

// 2. Why this project matters
{
  const slide = presentation.slides.add();
  slide.background.fill = "#FFFFFF";
  addTitle(slide, "為什麼這份作品有展示價值", "它把 ERP 的底層資料邏輯做成可重算、可追溯、可勾稽的案例。");
  const items = [
    ["流程理解", "銷售、採購、生產、庫存、成本、AR/AP、GL 串接"],
    ["會計邏輯", "銷貨立帳、採購入庫、領料、完工、銷貨成本分錄"],
    ["資料治理", "子帳與總帳一致，庫存明細與總帳一致"],
    ["自動化能力", "一鍵重算 CSV、Excel 展示版、Dashboard 與 KPI"],
  ];
  items.forEach((item, i) => {
    const x = 86 + (i % 2) * 560;
    const y = 190 + Math.floor(i / 2) * 190;
    addPanel(slide, x, y, 500, 138, i === 0 ? colors.blue : "#FFFFFF");
    addText(slide, item[0], { left: x + 28, top: y + 22, width: 200, height: 34 }, {
      fontSize: 26,
      bold: true,
      color: colors.ink,
    });
    addText(slide, item[1], { left: x + 28, top: y + 72, width: 430, height: 52 }, {
      fontSize: 18,
      color: colors.muted,
      lineSpacing: 1.15,
    });
  });
  addFooter(slide, 2);
}

// 3. ERP flow
{
  const slide = presentation.slides.add();
  slide.background.fill = "#FFFFFF";
  addTitle(slide, "ERP 模組上下游流程", "從營運單據開始，產生子帳、庫存成本、總帳，再形成報表與勾稽結果。");
  const lanes = [
    ["銷售到收款", ["銷售訂單", "銷貨發票", "應收子帳", "收款沖帳", "總帳"]],
    ["採購到付款", ["採購訂單", "原料入庫", "應付子帳", "付款沖帳", "總帳"]],
    ["生產與成本", ["BOM\nRouting", "製令領料", "在製品", "完工入庫", "銷貨成本"]],
  ];
  lanes.forEach((lane, row) => {
    const y = 192 + row * 132;
    addText(slide, lane[0], { left: 86, top: y + 16, width: 150, height: 32 }, {
      fontSize: 20,
      bold: true,
      color: colors.blueDark,
    });
    lane[1].forEach((node, i) => {
      const x = 250 + i * 174;
      addFlowNode(slide, node, x, y, 130, i === 4 ? colors.green : "#FFFFFF");
      if (i < lane[1].length - 1) addArrow(slide, x + 134, y + 13);
    });
  });
  addFooter(slide, 3);
}

// 4. Pipeline architecture
{
  const slide = presentation.slides.add();
  slide.background.fill = "#FFFFFF";
  addTitle(slide, "一鍵重算 Pipeline", "程式從中文表頭資料讀入，轉換為內部欄位計算，再輸出中文報表與展示檔。");
  const steps = [
    ["01", "讀入主檔與交易資料", "產品、材料、BOM、Routing、SO、PO、MO、收付款"],
    ["02", "建立子帳與成本", "AR/AP、標準成本、領料、實際生產成本、成本差異"],
    ["03", "拋轉總帳與財報", "開帳、銷售、採購、生產、COGS、試算表、損益表"],
    ["04", "產出展示成果", "CSV 報表、Excel 展示版、Dashboard、勾稽檢查"],
  ];
  steps.forEach((step, i) => {
    const y = 186 + i * 102;
    addText(slide, step[0], { left: 96, top: y + 8, width: 60, height: 44 }, {
      fontSize: 30,
      bold: true,
      color: colors.blueDark,
    });
    addPanel(slide, 170, y, 930, 72, i === 3 ? colors.green : "#FFFFFF");
    addText(slide, step[1], { left: 196, top: y + 12, width: 280, height: 28 }, {
      fontSize: 22,
      bold: true,
    });
    addText(slide, step[2], { left: 500, top: y + 15, width: 560, height: 28 }, {
      fontSize: 17,
      color: colors.muted,
    });
  });
  addFooter(slide, 4);
}

// 5. KPI snapshot
{
  const slide = presentation.slides.add();
  slide.background.fill = "#FFFFFF";
  addTitle(slide, "經營 KPI 快照", "Dashboard 讓面試主管先看到營運成果，再往下追溯資料來源。");
  addMetric(slide, "銷貨收入", money(kpis["銷貨收入"]), 86, 190);
  addMetric(slide, "銷貨成本", money(kpis["銷貨成本"]), 362, 190);
  addMetric(slide, "毛利率", pct(kpis["毛利率"]), 638, 190);
  addMetric(slide, "期末現金", money(kpis["期末現金"]), 914, 190);
  slide.charts.add("bar", {
    position: { left: 116, top: 360, width: 960, height: 220 },
    categories: ["銷貨收入", "銷貨成本", "毛利", "AR未收款", "AP未付款"],
    series: [{
      name: "金額",
      values: [kpis["銷貨收入"], kpis["銷貨成本"], kpis["毛利"], kpis["AR未收款"], kpis["AP未付款"]],
      fill: colors.blueDark,
      valuesFormatCode: "#,##0",
    }],
    hasLegend: false,
    dataLabels: { showValue: true, position: "outEnd" },
    yAxis: { numberFormatCode: "#,##0" },
  });
  addFooter(slide, 5);
}

// 6. Cost analysis
{
  const slide = presentation.slides.add();
  slide.background.fill = "#FFFFFF";
  addTitle(slide, "成本可追溯：標準成本 vs 實際成本", "透過 BOM、Routing 與製令資料，可以看出製造成本差異來源。");
  addTable(slide, [
    ["製令", "產品", "標準總成本", "實際總成本", "差異", "差異率", "狀態"],
    ["MO202606-001", "P001", "95,300", "99,960", "4,660", "5%", "正常"],
    ["MO202606-002", "P002", "76,960", "78,828", "1,868", "2%", "正常"],
  ], 86, 190, 790, 160, [150, 80, 130, 130, 105, 80, 80]);
  slide.charts.add("bar", {
    position: { left: 120, top: 400, width: 720, height: 190 },
    categories: ["P001", "P002"],
    series: [
      { name: "標準總成本", values: [95300, 76960], fill: "#94A3B8", valuesFormatCode: "#,##0" },
      { name: "實際總成本", values: [99960, 78828], fill: colors.blueDark, valuesFormatCode: "#,##0" },
    ],
    hasLegend: true,
    yAxis: { numberFormatCode: "#,##0" },
  });
  addPanel(slide, 920, 190, 250, 400, colors.panel);
  addText(slide, "展示重點", { left: 944, top: 218, width: 180, height: 32 }, {
    fontSize: 24,
    bold: true,
  });
  addBullets(slide, [
    "材料用量來自 BOM",
    "人工與製費來自 Routing",
    "製令帶出實際成本",
    "差異率可作為改善追蹤",
  ], 944, 270, 190, 16, 48);
  addFooter(slide, 6);
}

// 7. Reconciliation proof
{
  const slide = presentation.slides.add();
  slide.background.fill = "#FFFFFF";
  addTitle(slide, "勾稽證明：子帳、庫存明細與總帳一致", "所有差異為 0，代表資料流從單據到總帳可以互相驗證。");
  addTable(slide, [
    ["檢查項目", "子帳/明細", "總帳", "差異"],
    ["應收帳款子帳餘額 = 總帳應收帳款", "202,335", "202,335", "0"],
    ["應付帳款子帳餘額 = 總帳應付帳款", "41,160", "41,160", "0"],
    ["原料庫存明細 = 總帳原料庫存", "238,700", "238,700", "0"],
    ["製成品庫存明細 = 總帳製成品庫存", "124,524", "124,524", "0"],
    ["試算表借貸平衡", "2,241,405", "2,241,405", "0"],
  ], 86, 190, 1040, 300, [460, 190, 190, 100]);
  addPanel(slide, 86, 530, 1040, 62, colors.green);
  addText(slide, "面試說法：這不是只做報表，而是把 ERP 背後的資料一致性檢查做成可重跑流程。", {
    left: 118,
    top: 546,
    width: 970,
    height: 28,
  }, { fontSize: 20, bold: true });
  addFooter(slide, 7);
}

// 8. Deliverables
{
  const slide = presentation.slides.add();
  slide.background.fill = "#FFFFFF";
  addTitle(slide, "可展示成果與建議展示順序", "先用 PPT 說故事，再開 Excel / Dashboard 證明資料真的能重算。");
  addPanel(slide, 86, 190, 500, 334, "#FFFFFF");
  addText(slide, "交付成果", { left: 116, top: 220, width: 180, height: 32 }, {
    fontSize: 26,
    bold: true,
  });
  addBullets(slide, [
    "中文欄位來源資料 CSV",
    "中文報表 CSV",
    "兩份正式 Excel 展示版",
    "Dashboard HTML",
    "一鍵重算 Python pipeline",
  ], 116, 280, 420, 18, 42);
  addPanel(slide, 626, 190, 500, 334, colors.panel);
  addText(slide, "展示順序", { left: 656, top: 220, width: 180, height: 32 }, {
    fontSize: 26,
    bold: true,
  });
  addBullets(slide, [
    "1. 先說職務定位與作品目的",
    "2. 解釋 ERP 模組流程",
    "3. 展示 KPI 與 Dashboard",
    "4. 打開 Excel 看報表格式",
    "5. 用勾稽表收尾證明可信度",
  ], 656, 280, 420, 18, 42);
  addFooter(slide, 8);
}

await fs.mkdir(previewDir, { recursive: true });

for (const [index, slide] of presentation.slides.items.entries()) {
  const stem = `slide-${String(index + 1).padStart(2, "0")}`;
  const png = await presentation.export({ slide, format: "png", scale: 1 });
  await fs.writeFile(path.join(previewDir, `${stem}.png`), new Uint8Array(await png.arrayBuffer()));
  const layout = await slide.export({ format: "layout" });
  await fs.writeFile(path.join(previewDir, `${stem}.layout.json`), await layout.text());
}

const montage = await presentation.export({ format: "webp", montage: true, scale: 1 });
await fs.writeFile(path.join(previewDir, "deck-montage.webp"), new Uint8Array(await montage.arrayBuffer()));

const pptx = await PresentationFile.exportPptx(presentation);
await pptx.save(finalPptx);
console.log(finalPptx);
