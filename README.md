# ERP 財務與營運流程模擬平台（Python + ERP 流程）

## 一、作品定位

本作品集是為「ERP 軟體訓練師 / ERP 顧問 / 財會系統導入」職務設計的展示專案。

重點不是單純寫程式，而是展示：

1. 了解 ERP 各模組上下游流程。
2. 了解財務會計與成本會計。
3. 了解資料流、子帳與總帳勾稽。
4. 能用 Python 模擬 ERP 拋轉邏輯與自動化報表。

---

## 二、ERP 模組流程

### 1. 銷售到收款流程

銷售訂單 SO  
→ 銷貨發票 / AR 應收帳款立帳  
→ 客戶收款  
→ AR 沖帳  
→ GL 總帳

會計分錄：

```text
銷貨立帳：
Dr 應收帳款
    Cr 銷貨收入
    Cr 銷項稅額

客戶收款：
Dr 現金
    Cr 應收帳款
```

---

### 2. 採購到付款流程

採購單 PO  
→ 原料入庫  
→ AP 應付帳款立帳  
→ 供應商付款  
→ AP 沖帳  
→ GL 總帳

會計分錄：

```text
採購入庫：
Dr 原料庫存
Dr 進項稅額
    Cr 應付帳款

供應商付款：
Dr 應付帳款
    Cr 現金
```

---

### 3. 生產與成本流程

BOM 標準用量  
→ 製令 MO  
→ 原料領用  
→ WIP 在製品  
→ 人工與製造費用投入  
→ 完工入庫  
→ 銷貨成本 COGS  
→ 損益分析

會計分錄：

```text
領料投入：
Dr 在製品
    Cr 原料庫存

人工投入：
Dr 在製品
    Cr 應付薪資

製造費用分攤：
Dr 在製品
    Cr 製造費用分攤

完工入庫：
Dr 製成品庫存
    Cr 在製品

銷貨成本：
Dr 銷貨成本
    Cr 製成品庫存
```

---

## 三、資料夾結構

```text
ERP_Finance_Operations_Simulation_Portfolio/
├─ data/
│  ├─ master/
│  │  ├─ products.csv
│  │  ├─ materials.csv
│  │  ├─ bom.csv
│  │  ├─ routing.csv
│  │  ├─ customers.csv
│  │  └─ suppliers.csv
│  └─ transactions/
│     ├─ sales_orders.csv
│     ├─ purchase_orders.csv
│     ├─ production_orders.csv
│     ├─ receipts.csv
│     └─ payments.csv
├─ output/
│  ├─ reports/
│  │  ├─ ar_subledger.csv
│  │  ├─ ap_subledger.csv
│  │  ├─ standard_cost.csv
│  │  ├─ production_cost.csv
│  │  ├─ rm_inventory_reconciliation.csv
│  │  ├─ fg_inventory_reconciliation.csv
│  │  ├─ cost_variance_analysis.csv
│  │  ├─ gl_journal_entries.csv
│  │  ├─ trial_balance.csv
│  │  ├─ income_statement.csv
│  │  ├─ reconciliation_checks.csv
│  │  └─ kpis.json
│  └─ dashboard/
│     └─ erp_dashboard.html
├─ src/
│  └─ main.py
└─ docs/
   └─ ERP模組串接說明.md
```

---

## 四、可展示的重點

### 1. 子帳與總帳一致

`reconciliation_checks.csv` 用來檢查：

- AR 子帳餘額 = GL 應收帳款
- AP 子帳餘額 = GL 應付帳款
- 原料庫存明細 = GL 原料庫存
- 製成品庫存明細 = GL 製成品庫存
- 試算表借貸平衡

### 2. 成本可追溯

從 BOM、Routing、製令資料產生：

- 標準材料成本
- 標準人工成本
- 標準製造費用
- 實際材料成本
- 實際人工成本
- 實際製造費用
- 標準成本差異

### 3. Dashboard 可視化

`output/dashboard/erp_dashboard.html` 可直接用瀏覽器開啟。

展示：

- 銷貨收入
- 銷貨成本
- 毛利率
- AR 未收款
- AP 未付款
- 庫存餘額
- 成本差異
- 勾稽檢查

---

## 五、展示說明

這份作品不是模擬單一畫面操作，而是模擬 ERP 背後最重要的資料邏輯：
> 單據產生子帳，子帳拋轉總帳，總帳形成財報，並透過勾稽報表檢查資料正確性。
然能理解 ERP 的核心流程，也能快速學習不同系統的操作介面與模組邏輯。
