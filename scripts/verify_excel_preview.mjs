import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const root = process.cwd();
const sourcePath = `${root}/output/excel/ERP來源資料表.xlsx`;
const reportPath = `${root}/output/excel/ERP產出報表.xlsx`;

const sourceWb = await SpreadsheetFile.importXlsx(await FileBlob.load(sourcePath));
const reportWb = await SpreadsheetFile.importXlsx(await FileBlob.load(reportPath));

const sourceStyle = await sourceWb.inspect({
  kind: "computedStyle",
  sheetId: "採購訂單",
  range: "A1:L4",
  maxChars: 3000,
});
const reportStyle = await reportWb.inspect({
  kind: "computedStyle",
  sheetId: "應付帳款子帳",
  range: "A1:L4",
  maxChars: 3000,
});

const preview = await sourceWb.render({
  sheetName: "採購訂單",
  range: "A1:L5",
  scale: 2,
  format: "png",
});
const previewPath = `${root}/output/excel/採購訂單預覽.png`;
await fs.writeFile(previewPath, new Uint8Array(await preview.arrayBuffer()));

console.log("source style checked:", sourceStyle.ndjson.includes("Microsoft JhengHei"));
console.log("report style checked:", reportStyle.ndjson.includes("Microsoft JhengHei"));
console.log("preview:", previewPath);
