"""
ERP 財務與營運流程模擬平台－完整重算 Pipeline

執行方式：
    python src/run_erp_simulation.py

本程式從 data/master 與 data/transactions 重新產出：
- AR/AP 子帳
- 標準成本、領料明細、實際生產成本、成本差異
- 原料/製成品庫存勾稽
- GL 傳票、試算表、損益表、KPI
- HTML Dashboard
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd


BASE = Path(__file__).resolve().parents[1]
DATA = BASE / "data"
REPORTS = BASE / "output" / "reports"
DASHBOARD = BASE / "output" / "dashboard"
VAT = 0.05
COGS_DATE = "2026-06-30"

DATA_COLUMN_MAP = {
    "產品代號": "ProductID",
    "產品名稱": "ProductName",
    "製成品期初數量": "FG_BeginQty",
    "製成品期初單位成本": "FG_BeginUnitCost",
    "標準售價": "StdUnitPrice",
    "材料代號": "MaterialID",
    "材料名稱": "MaterialName",
    "原料期初數量": "RM_BeginQty",
    "原料期初單位成本": "RM_BeginUnitCost",
    "標準用量": "StdUsageQty",
    "標準工時": "StdLaborHours",
    "標準人工費率": "StdLaborRate",
    "標準製費率": "StdMOHRate",
    "客戶代號": "CustomerID",
    "客戶名稱": "CustomerName",
    "供應商代號": "SupplierID",
    "供應商名稱": "SupplierName",
    "銷售訂單號": "SalesOrderID",
    "日期": "Date",
    "數量": "Qty",
    "單價": "UnitPrice",
    "採購單號": "POID",
    "單位成本": "UnitCost",
    "製令單號": "MOID",
    "完工數量": "ProducedQty",
    "實際人工工時": "ActualLaborHours",
    "實際人工費率": "ActualLaborRate",
    "實際製費率": "ActualMOHRate",
    "收款單號": "ReceiptID",
    "收款金額": "ReceiptAmount",
    "付款單號": "PaymentID",
    "付款金額": "PaymentAmount",
}

OUTPUT_COLUMN_MAP = {
    "SalesOrderID": "銷售訂單號",
    "Date": "日期",
    "CustomerID": "客戶代號",
    "ProductID": "產品代號",
    "Qty": "數量",
    "UnitPrice": "單價",
    "InvoiceID": "發票號碼",
    "NetSales": "未稅銷貨金額",
    "OutputVAT": "銷項稅額",
    "InvoiceGross": "含稅發票金額",
    "ReceiptAmount": "已收款金額",
    "ARBalance": "應收帳款餘額",
    "POID": "採購單號",
    "SupplierID": "供應商代號",
    "MaterialID": "材料代號",
    "UnitCost": "單位成本",
    "APInvoiceID": "應付發票號碼",
    "NetPurchase": "未稅採購金額",
    "InputVAT": "進項稅額",
    "PaymentAmount": "已付款金額",
    "APBalance": "應付帳款餘額",
    "ProductName": "產品名稱",
    "StdMaterialCost": "標準材料成本",
    "StdLaborCost": "標準人工成本",
    "StdMOHCost": "標準製費成本",
    "StdUnitCost": "標準單位成本",
    "MOID": "製令單號",
    "IssueQty": "領料數量",
    "IssueAmount": "領料金額",
    "ProducedQty": "完工數量",
    "ActualMaterialCost": "實際材料成本",
    "ActualLaborCost": "實際人工成本",
    "ActualMOHCost": "實際製費成本",
    "ActualTotalCost": "實際總成本",
    "ActualUnitCost": "實際單位成本",
    "StdTotalCost": "標準總成本",
    "TotalVariance": "總差異",
    "VarianceRate": "差異率",
    "Status": "狀態",
    "RM_BeginQty": "原料期初數量",
    "RM_BeginUnitCost": "原料期初單位成本",
    "OpeningAmount": "期初金額",
    "PurchaseQty": "採購數量",
    "PurchaseAmount": "採購金額",
    "EndingQty": "期末數量",
    "EndingAmount": "期末金額",
    "FG_BeginQty": "製成品期初數量",
    "FG_BeginUnitCost": "製成品期初單位成本",
    "ProductionAmount": "完工入庫金額",
    "AvailableQty": "可用數量",
    "AvailableAmount": "可用金額",
    "AvgUnitCost": "平均單位成本",
    "SalesQty": "銷售數量",
    "COGS": "銷貨成本",
    "SourceDoc": "來源單據",
    "LineNo": "分錄行號",
    "Account": "會計科目",
    "Debit": "借方金額",
    "Credit": "貸方金額",
    "Memo": "摘要",
    "Balance": "餘額",
    "Item": "項目",
    "Amount": "金額",
    "CheckItem": "檢查項目",
    "SubledgerAmount": "子帳或明細金額",
    "GLAmount": "總帳金額",
    "Difference": "差異",
}

ACCOUNT_NAME_MAP = {
    "Accounts Payable": "應付帳款",
    "Accounts Receivable": "應收帳款",
    "Accrued Payroll": "應付薪資",
    "Cash": "現金",
    "Cost of Goods Sold": "銷貨成本",
    "Finished Goods Inventory": "製成品庫存",
    "Input VAT Receivable": "進項稅額",
    "Manufacturing Overhead Applied": "製造費用分攤",
    "Output VAT Payable": "銷項稅額",
    "Owner Equity": "業主權益",
    "Raw Materials Inventory": "原料庫存",
    "Sales Revenue": "銷貨收入",
    "Work In Process": "在製品",
}

ITEM_NAME_MAP = {
    "Sales Revenue": "銷貨收入",
    "Cost of Goods Sold": "銷貨成本",
    "Gross Profit": "毛利",
    "Gross Margin %": "毛利率",
}


def money(value: float) -> float:
    return round(float(value), 2)


def read_erp_csv(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    df = df.rename(columns=DATA_COLUMN_MAP)
    for column in df.columns:
        if column.endswith("Amount") or column in {
            "Qty",
            "UnitPrice",
            "UnitCost",
            "ProducedQty",
            "ActualLaborHours",
            "ActualLaborRate",
            "ActualMOHRate",
            "RM_BeginQty",
            "RM_BeginUnitCost",
            "FG_BeginQty",
            "FG_BeginUnitCost",
            "StdUnitPrice",
            "StdUsageQty",
            "StdLaborHours",
            "StdLaborRate",
            "StdMOHRate",
        }:
            df[column] = pd.to_numeric(
                df[column].astype(str).str.replace(",", "", regex=False).str.strip(),
                errors="coerce",
            )
    return df


def localize_columns(df: pd.DataFrame) -> pd.DataFrame:
    return df.rename(columns={col: OUTPUT_COLUMN_MAP.get(col, col) for col in df.columns})


def localize_output(df: pd.DataFrame) -> pd.DataFrame:
    localized = df.copy()
    if "Account" in localized.columns:
        localized["Account"] = localized["Account"].replace(ACCOUNT_NAME_MAP)
    if "Item" in localized.columns:
        localized["Item"] = localized["Item"].replace(ITEM_NAME_MAP)
    return localize_columns(localized)


def load_data() -> dict[str, pd.DataFrame]:
    master = DATA / "master"
    transactions = DATA / "transactions"
    return {
        "products": read_erp_csv(master / "products.csv"),
        "materials": read_erp_csv(master / "materials.csv"),
        "bom": read_erp_csv(master / "bom.csv"),
        "routing": read_erp_csv(master / "routing.csv"),
        "customers": read_erp_csv(master / "customers.csv"),
        "suppliers": read_erp_csv(master / "suppliers.csv"),
        "sales_orders": read_erp_csv(transactions / "sales_orders.csv"),
        "purchase_orders": read_erp_csv(transactions / "purchase_orders.csv"),
        "production_orders": read_erp_csv(transactions / "production_orders.csv"),
        "receipts": read_erp_csv(transactions / "receipts.csv"),
        "payments": read_erp_csv(transactions / "payments.csv"),
    }


def create_ar_subledger(sales_orders: pd.DataFrame, receipts: pd.DataFrame) -> pd.DataFrame:
    ar = sales_orders.copy()
    ar["InvoiceID"] = ar["SalesOrderID"].str.replace("SO", "INV", regex=False)
    ar["NetSales"] = ar["Qty"] * ar["UnitPrice"]
    ar["OutputVAT"] = (ar["NetSales"] * VAT).round(0)
    ar["InvoiceGross"] = ar["NetSales"] + ar["OutputVAT"]
    receipt_sum = receipts.groupby("SalesOrderID", as_index=False)["ReceiptAmount"].sum()
    ar = ar.merge(receipt_sum, on="SalesOrderID", how="left")
    ar["ReceiptAmount"] = ar["ReceiptAmount"].fillna(0)
    ar["ARBalance"] = ar["InvoiceGross"] - ar["ReceiptAmount"]
    return ar


def create_ap_subledger(purchase_orders: pd.DataFrame, payments: pd.DataFrame) -> pd.DataFrame:
    ap = purchase_orders.copy()
    ap["APInvoiceID"] = ap["POID"].str.replace("PO", "APINV", regex=False)
    ap["NetPurchase"] = ap["Qty"] * ap["UnitCost"]
    ap["InputVAT"] = (ap["NetPurchase"] * VAT).round(0)
    ap["InvoiceGross"] = ap["NetPurchase"] + ap["InputVAT"]
    payment_sum = payments.groupby("POID", as_index=False)["PaymentAmount"].sum()
    ap = ap.merge(payment_sum, on="POID", how="left")
    ap["PaymentAmount"] = ap["PaymentAmount"].fillna(0)
    ap["APBalance"] = ap["InvoiceGross"] - ap["PaymentAmount"]
    return ap


def calculate_standard_cost(
    products: pd.DataFrame,
    materials: pd.DataFrame,
    bom: pd.DataFrame,
    routing: pd.DataFrame,
) -> pd.DataFrame:
    material_cost = (
        bom.merge(materials[["MaterialID", "RM_BeginUnitCost"]], on="MaterialID", how="left")
        .assign(MaterialAmount=lambda df: df["StdUsageQty"] * df["RM_BeginUnitCost"])
        .groupby("ProductID", as_index=False)["MaterialAmount"]
        .sum()
        .rename(columns={"MaterialAmount": "StdMaterialCost"})
    )
    cost = (
        products[["ProductID", "ProductName"]]
        .merge(material_cost, on="ProductID", how="left")
        .merge(routing, on="ProductID", how="left")
    )
    cost["StdLaborCost"] = cost["StdLaborHours"] * cost["StdLaborRate"]
    cost["StdMOHCost"] = cost["StdLaborHours"] * cost["StdMOHRate"]
    cost["StdUnitCost"] = cost["StdMaterialCost"] + cost["StdLaborCost"] + cost["StdMOHCost"]
    return cost[["ProductID", "ProductName", "StdMaterialCost", "StdLaborCost", "StdMOHCost", "StdUnitCost"]]


def calculate_material_issue(
    production_orders: pd.DataFrame,
    bom: pd.DataFrame,
    materials: pd.DataFrame,
) -> pd.DataFrame:
    issue = production_orders[["MOID", "Date", "ProductID", "ProducedQty"]].merge(
        bom, on="ProductID", how="left"
    )
    issue = issue.merge(materials[["MaterialID", "RM_BeginUnitCost"]], on="MaterialID", how="left")
    issue["IssueQty"] = issue["ProducedQty"] * issue["StdUsageQty"]

    # 模擬現場損耗：關鍵料件多耗用 4%，用來展示實際成本差異。
    scrap_mask = (
        ((issue["ProductID"] == "P001") & (issue["MaterialID"] == "M003"))
        | ((issue["ProductID"] == "P002") & (issue["MaterialID"] == "M001"))
    )
    issue.loc[scrap_mask, "IssueQty"] = (issue.loc[scrap_mask, "IssueQty"] * 1.04).round(0)

    issue["UnitCost"] = issue["RM_BeginUnitCost"]
    issue["IssueAmount"] = issue["IssueQty"] * issue["UnitCost"]
    return issue[["MOID", "Date", "ProductID", "MaterialID", "IssueQty", "UnitCost", "IssueAmount"]]


def calculate_production_cost(
    production_orders: pd.DataFrame,
    material_issue: pd.DataFrame,
) -> pd.DataFrame:
    material_cost = (
        material_issue.groupby("MOID", as_index=False)["IssueAmount"]
        .sum()
        .rename(columns={"IssueAmount": "ActualMaterialCost"})
    )
    cost = production_orders.merge(material_cost, on="MOID", how="left")
    cost["ActualLaborCost"] = cost["ActualLaborHours"] * cost["ActualLaborRate"]
    cost["ActualMOHCost"] = cost["ActualLaborHours"] * cost["ActualMOHRate"]
    cost["ActualTotalCost"] = cost["ActualMaterialCost"] + cost["ActualLaborCost"] + cost["ActualMOHCost"]
    cost["ActualUnitCost"] = cost["ActualTotalCost"] / cost["ProducedQty"]
    return cost[
        [
            "MOID",
            "Date",
            "ProductID",
            "ProducedQty",
            "ActualMaterialCost",
            "ActualLaborCost",
            "ActualMOHCost",
            "ActualTotalCost",
            "ActualUnitCost",
        ]
    ]


def calculate_cost_variance(production_cost: pd.DataFrame, standard_cost: pd.DataFrame) -> pd.DataFrame:
    variance = production_cost.merge(
        standard_cost[["ProductID", "StdUnitCost", "StdMaterialCost", "StdLaborCost", "StdMOHCost"]],
        on="ProductID",
        how="left",
    )
    variance["StdTotalCost"] = variance["StdUnitCost"] * variance["ProducedQty"]
    variance["TotalVariance"] = variance["ActualTotalCost"] - variance["StdTotalCost"]
    variance["VarianceRate"] = variance["TotalVariance"] / variance["StdTotalCost"]
    variance["Status"] = variance["VarianceRate"].abs().apply(lambda rate: "需追蹤" if rate > 0.05 else "正常")
    return variance[
        [
            "MOID",
            "Date",
            "ProductID",
            "ProducedQty",
            "ActualMaterialCost",
            "ActualLaborCost",
            "ActualMOHCost",
            "ActualTotalCost",
            "ActualUnitCost",
            "StdUnitCost",
            "StdMaterialCost",
            "StdLaborCost",
            "StdMOHCost",
            "StdTotalCost",
            "TotalVariance",
            "VarianceRate",
            "Status",
        ]
    ]


def calculate_rm_inventory(
    materials: pd.DataFrame,
    purchase_orders: pd.DataFrame,
    material_issue: pd.DataFrame,
) -> pd.DataFrame:
    opening = materials.copy()
    opening["OpeningAmount"] = opening["RM_BeginQty"] * opening["RM_BeginUnitCost"]
    purchases = (
        purchase_orders.assign(PurchaseAmount=lambda df: df["Qty"] * df["UnitCost"])
        .groupby("MaterialID", as_index=False)
        .agg(PurchaseQty=("Qty", "sum"), PurchaseAmount=("PurchaseAmount", "sum"))
    )
    issues = (
        material_issue.groupby("MaterialID", as_index=False)
        .agg(IssueQty=("IssueQty", "sum"), IssueAmount=("IssueAmount", "sum"))
    )
    inv = opening.merge(purchases, on="MaterialID", how="left").merge(issues, on="MaterialID", how="left")
    inv[["PurchaseQty", "PurchaseAmount", "IssueQty", "IssueAmount"]] = inv[
        ["PurchaseQty", "PurchaseAmount", "IssueQty", "IssueAmount"]
    ].fillna(0)
    inv["EndingQty"] = inv["RM_BeginQty"] + inv["PurchaseQty"] - inv["IssueQty"]
    inv["EndingAmount"] = inv["OpeningAmount"] + inv["PurchaseAmount"] - inv["IssueAmount"]
    return inv[
        [
            "MaterialID",
            "RM_BeginQty",
            "RM_BeginUnitCost",
            "OpeningAmount",
            "PurchaseQty",
            "PurchaseAmount",
            "IssueQty",
            "IssueAmount",
            "EndingQty",
            "EndingAmount",
        ]
    ]


def calculate_fg_inventory(
    products: pd.DataFrame,
    production_cost: pd.DataFrame,
    sales_orders: pd.DataFrame,
) -> pd.DataFrame:
    opening = products.copy()
    opening["OpeningAmount"] = opening["FG_BeginQty"] * opening["FG_BeginUnitCost"]
    produced = (
        production_cost.groupby("ProductID", as_index=False)
        .agg(ProducedQty=("ProducedQty", "sum"), ProductionAmount=("ActualTotalCost", "sum"))
    )
    sales = sales_orders.groupby("ProductID", as_index=False).agg(SalesQty=("Qty", "sum"))
    inv = opening.merge(produced, on="ProductID", how="left").merge(sales, on="ProductID", how="left")
    inv[["ProducedQty", "ProductionAmount", "SalesQty"]] = inv[
        ["ProducedQty", "ProductionAmount", "SalesQty"]
    ].fillna(0)
    inv["AvailableQty"] = inv["FG_BeginQty"] + inv["ProducedQty"]
    inv["AvailableAmount"] = inv["OpeningAmount"] + inv["ProductionAmount"]
    inv["AvgUnitCost"] = inv["AvailableAmount"] / inv["AvailableQty"]
    inv["COGS"] = inv["SalesQty"] * inv["AvgUnitCost"]
    inv["EndingQty"] = inv["AvailableQty"] - inv["SalesQty"]
    inv["EndingAmount"] = inv["AvailableAmount"] - inv["COGS"]
    return inv[
        [
            "ProductID",
            "FG_BeginQty",
            "FG_BeginUnitCost",
            "OpeningAmount",
            "ProducedQty",
            "ProductionAmount",
            "AvailableQty",
            "AvailableAmount",
            "AvgUnitCost",
            "SalesQty",
            "COGS",
            "EndingQty",
            "EndingAmount",
        ]
    ]


def add_entry(
    entries: list[dict[str, Any]],
    date: str,
    source_doc: str,
    account: str,
    debit: float = 0,
    credit: float = 0,
    memo: str = "",
) -> None:
    entries.append(
        {
            "Date": date,
            "SourceDoc": source_doc,
            "Account": account,
            "Debit": money(debit),
            "Credit": money(credit),
            "Memo": memo,
        }
    )


def create_gl_entries(
    products: pd.DataFrame,
    materials: pd.DataFrame,
    ar: pd.DataFrame,
    ap: pd.DataFrame,
    receipts: pd.DataFrame,
    payments: pd.DataFrame,
    production_cost: pd.DataFrame,
    fg_inventory: pd.DataFrame,
) -> pd.DataFrame:
    entries: list[dict[str, Any]] = []
    opening_cash = 500000
    opening_rm = (materials["RM_BeginQty"] * materials["RM_BeginUnitCost"]).sum()
    opening_fg = (products["FG_BeginQty"] * products["FG_BeginUnitCost"]).sum()
    opening_equity = opening_cash + opening_rm + opening_fg

    add_entry(entries, "2026-06-01", "OPENING", "Cash", debit=opening_cash, memo="期初現金")
    add_entry(entries, "2026-06-01", "OPENING", "Raw Materials Inventory", debit=opening_rm, memo="期初原料")
    add_entry(entries, "2026-06-01", "OPENING", "Finished Goods Inventory", debit=opening_fg, memo="期初製成品")
    add_entry(entries, "2026-06-01", "OPENING", "Owner Equity", credit=opening_equity, memo="期初權益")

    for row in ar.itertuples(index=False):
        add_entry(entries, row.Date, row.InvoiceID, "Accounts Receivable", debit=row.InvoiceGross, memo="銷貨立帳")
        add_entry(entries, row.Date, row.InvoiceID, "Sales Revenue", credit=row.NetSales, memo="銷貨收入")
        add_entry(entries, row.Date, row.InvoiceID, "Output VAT Payable", credit=row.OutputVAT, memo="銷項稅額")

    for row in receipts.itertuples(index=False):
        add_entry(entries, row.Date, row.ReceiptID, "Cash", debit=row.ReceiptAmount, memo="客戶收款")
        add_entry(entries, row.Date, row.ReceiptID, "Accounts Receivable", credit=row.ReceiptAmount, memo="沖應收帳款")

    for row in ap.itertuples(index=False):
        add_entry(entries, row.Date, row.APInvoiceID, "Raw Materials Inventory", debit=row.NetPurchase, memo="採購入庫")
        add_entry(entries, row.Date, row.APInvoiceID, "Input VAT Receivable", debit=row.InputVAT, memo="進項稅額")
        add_entry(entries, row.Date, row.APInvoiceID, "Accounts Payable", credit=row.InvoiceGross, memo="應付立帳")

    for row in payments.itertuples(index=False):
        add_entry(entries, row.Date, row.PaymentID, "Accounts Payable", debit=row.PaymentAmount, memo="付款沖帳")
        add_entry(entries, row.Date, row.PaymentID, "Cash", credit=row.PaymentAmount, memo="支付供應商")

    for row in production_cost.itertuples(index=False):
        add_entry(entries, row.Date, row.MOID, "Work In Process", debit=row.ActualMaterialCost, memo="領料投入生產")
        add_entry(entries, row.Date, row.MOID, "Raw Materials Inventory", credit=row.ActualMaterialCost, memo="原料出庫")
        add_entry(entries, row.Date, row.MOID, "Work In Process", debit=row.ActualLaborCost, memo="直接人工投入")
        add_entry(entries, row.Date, row.MOID, "Accrued Payroll", credit=row.ActualLaborCost, memo="應付薪資")
        add_entry(entries, row.Date, row.MOID, "Work In Process", debit=row.ActualMOHCost, memo="製造費用分攤")
        add_entry(entries, row.Date, row.MOID, "Manufacturing Overhead Applied", credit=row.ActualMOHCost, memo="製造費用轉入")
        add_entry(entries, row.Date, row.MOID, "Finished Goods Inventory", debit=row.ActualTotalCost, memo="完工入庫")
        add_entry(entries, row.Date, row.MOID, "Work In Process", credit=row.ActualTotalCost, memo="WIP轉製成品")

    for row in fg_inventory.itertuples(index=False):
        add_entry(entries, COGS_DATE, f"COGS-{row.ProductID}", "Cost of Goods Sold", debit=row.COGS, memo="銷貨成本")
        add_entry(entries, COGS_DATE, f"COGS-{row.ProductID}", "Finished Goods Inventory", credit=row.COGS, memo="製成品出庫")

    gl = pd.DataFrame(entries)
    gl.insert(2, "LineNo", range(1, len(gl) + 1))
    return gl[["Date", "SourceDoc", "LineNo", "Account", "Debit", "Credit", "Memo"]]


def create_trial_balance(gl: pd.DataFrame) -> pd.DataFrame:
    tb = gl.groupby("Account", as_index=False).agg(Debit=("Debit", "sum"), Credit=("Credit", "sum"))
    tb["Balance"] = tb["Debit"] - tb["Credit"]
    return tb.sort_values("Account").reset_index(drop=True)


def create_income_statement(trial_balance: pd.DataFrame) -> pd.DataFrame:
    sales = -trial_balance.loc[trial_balance["Account"] == "Sales Revenue", "Balance"].sum()
    cogs = trial_balance.loc[trial_balance["Account"] == "Cost of Goods Sold", "Balance"].sum()
    gross_profit = sales - cogs
    gross_margin = gross_profit / sales if sales else 0
    return pd.DataFrame(
        [
            {"Item": "Sales Revenue", "Amount": sales},
            {"Item": "Cost of Goods Sold", "Amount": -cogs},
            {"Item": "Gross Profit", "Amount": gross_profit},
            {"Item": "Gross Margin %", "Amount": gross_margin},
        ]
    )


def create_reconciliation_checks(
    ar: pd.DataFrame,
    ap: pd.DataFrame,
    rm_inventory: pd.DataFrame,
    fg_inventory: pd.DataFrame,
    trial_balance: pd.DataFrame,
) -> pd.DataFrame:
    balances = trial_balance.set_index("Account")["Balance"].to_dict()
    checks = [
        {
            "CheckItem": "應收帳款子帳餘額 = 總帳應收帳款",
            "SubledgerAmount": ar["ARBalance"].sum(),
            "GLAmount": balances.get("Accounts Receivable", 0),
        },
        {
            "CheckItem": "應付帳款子帳餘額 = 總帳應付帳款",
            "SubledgerAmount": ap["APBalance"].sum(),
            "GLAmount": -balances.get("Accounts Payable", 0),
        },
        {
            "CheckItem": "原料庫存明細 = 總帳原料庫存",
            "SubledgerAmount": rm_inventory["EndingAmount"].sum(),
            "GLAmount": balances.get("Raw Materials Inventory", 0),
        },
        {
            "CheckItem": "製成品庫存明細 = 總帳製成品庫存",
            "SubledgerAmount": fg_inventory["EndingAmount"].sum(),
            "GLAmount": balances.get("Finished Goods Inventory", 0),
        },
        {
            "CheckItem": "試算表借貸平衡",
            "SubledgerAmount": trial_balance["Debit"].sum(),
            "GLAmount": trial_balance["Credit"].sum(),
        },
    ]
    df = pd.DataFrame(checks)
    df["SubledgerAmount"] = df["SubledgerAmount"].round(2)
    df["GLAmount"] = df["GLAmount"].round(2)
    df["Difference"] = (df["SubledgerAmount"] - df["GLAmount"]).round(2)
    return df


def create_kpis(
    trial_balance: pd.DataFrame,
    ar: pd.DataFrame,
    ap: pd.DataFrame,
    rm_inventory: pd.DataFrame,
    fg_inventory: pd.DataFrame,
) -> dict[str, float]:
    balances = trial_balance.set_index("Account")["Balance"].to_dict()
    sales = -balances.get("Sales Revenue", 0)
    cogs = balances.get("Cost of Goods Sold", 0)
    gross_profit = sales - cogs
    return {
        "銷貨收入": round(sales),
        "銷貨成本": round(cogs),
        "毛利": round(gross_profit),
        "毛利率": round(gross_profit / sales, 4) if sales else 0,
        "AR未收款": round(ar["ARBalance"].sum()),
        "AP未付款": round(ap["APBalance"].sum()),
        "期末現金": round(balances.get("Cash", 0)),
        "原料庫存": round(rm_inventory["EndingAmount"].sum()),
        "製成品庫存": round(fg_inventory["EndingAmount"].sum()),
    }


def fmt(value: float) -> str:
    return f"{float(value):,.0f}"


def pct(value: float) -> str:
    return f"{float(value) * 100:.2f}%"


def html_escape(value: Any) -> str:
    return (
        str(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def build_rows(df: pd.DataFrame, columns: list[tuple[str, str, str]]) -> str:
    rows = []
    for row in df.to_dict("records"):
        cells = []
        for key, kind, css_class in columns:
            value = row[key]
            if kind == "money":
                text = fmt(value)
            elif kind == "percent":
                text = pct(value)
            else:
                text = html_escape(value)
            class_attr = f' class="{css_class}"' if css_class else ""
            cells.append(f"<td{class_attr}>{text}</td>")
        rows.append("<tr>" + "".join(cells) + "</tr>")
    return "\n".join(rows)


def create_dashboard(
    kpis: dict[str, float],
    ar: pd.DataFrame,
    ap: pd.DataFrame,
    cost_variance: pd.DataFrame,
    reconciliation: pd.DataFrame,
) -> str:
    max_bar = max(kpis["銷貨收入"], 1)
    bars = [
        ("銷貨收入", kpis["銷貨收入"]),
        ("銷貨成本", kpis["銷貨成本"]),
        ("毛利", kpis["毛利"]),
        ("AR未收款", kpis["AR未收款"]),
        ("AP未付款", kpis["AP未付款"]),
    ]
    bar_html = "\n".join(
        f'<div class="bar-row"><span>{name}</span><div class="bar"><div style="width:{value / max_bar * 100:.1f}%"></div></div><strong>{fmt(value)}</strong></div>'
        for name, value in bars
    )
    ar_rows = build_rows(
        ar,
        [
            ("InvoiceID", "text", ""),
            ("CustomerID", "text", ""),
            ("ProductID", "text", ""),
            ("Qty", "money", ""),
            ("InvoiceGross", "money", ""),
            ("ReceiptAmount", "money", ""),
            ("ARBalance", "money", ""),
        ],
    )
    ap_rows = build_rows(
        ap,
        [
            ("APInvoiceID", "text", ""),
            ("SupplierID", "text", ""),
            ("MaterialID", "text", ""),
            ("Qty", "money", ""),
            ("InvoiceGross", "money", ""),
            ("PaymentAmount", "money", ""),
            ("APBalance", "money", ""),
        ],
    )
    variance_rows = build_rows(
        cost_variance,
        [
            ("MOID", "text", ""),
            ("ProductID", "text", ""),
            ("StdTotalCost", "money", ""),
            ("ActualTotalCost", "money", ""),
            ("TotalVariance", "money", ""),
            ("VarianceRate", "percent", ""),
            ("Status", "text", ""),
        ],
    )
    rec_rows = "\n".join(
        "<tr>"
        f"<td>{html_escape(row.CheckItem)}</td>"
        f"<td>{fmt(row.SubledgerAmount)}</td>"
        f"<td>{fmt(row.GLAmount)}</td>"
        f'<td class="{"ok" if abs(row.Difference) < 0.01 else "bad"}">{fmt(row.Difference)}</td>'
        "</tr>"
        for row in reconciliation.itertuples(index=False)
    )
    return f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="UTF-8">
<title>ERP 財務與營運流程模擬平台 Dashboard</title>
<style>
body {{ font-family: "Microsoft JhengHei", Arial, sans-serif; margin: 0; background:#f6f7f9; color:#222; }}
header {{ background:#1f2937; color:white; padding:24px 36px; }}
section {{ margin:24px 36px; background:white; border-radius:14px; padding:24px; box-shadow:0 2px 12px rgba(0,0,0,.06); }}
h1,h2 {{ margin-top:0; }}
.kpi {{ display:grid; grid-template-columns: repeat(4, minmax(150px, 1fr)); gap:16px; }}
.card {{ background:#f3f4f6; padding:18px; border-radius:12px; }}
.card small {{ color:#666; }}
.card strong {{ display:block; font-size:26px; margin-top:8px; }}
.flow {{ display:flex; flex-wrap:wrap; gap:10px; align-items:center; }}
.node {{ background:#e8f0fe; padding:12px 16px; border-radius:10px; font-weight:bold; }}
.arrow {{ color:#666; font-size:22px; }}
.bar-row {{ display:grid; grid-template-columns:110px 1fr 110px; gap:12px; align-items:center; margin:12px 0; }}
.bar {{ background:#e5e7eb; height:22px; border-radius:20px; overflow:hidden; }}
.bar div {{ background:#4b5563; height:100%; }}
table {{ border-collapse: collapse; width:100%; font-size:14px; }}
th,td {{ border-bottom:1px solid #e5e7eb; padding:10px; text-align:right; }}
th:first-child,td:first-child {{ text-align:left; }}
.ok {{ color:#067647; font-weight:bold; }}
.bad {{ color:#b42318; font-weight:bold; }}
.note {{ background:#fff7ed; border-left:5px solid #fb923c; padding:14px 18px; border-radius:8px; }}
</style>
</head>
<body>
<header>
<h1>ERP 財務與營運流程模擬平台</h1>
<p>Python 自動產生銷售、採購、生產、庫存、成本、AR/AP 與總帳資料，展示 ERP 各模組上下游資料串接與勾稽邏輯。</p>
</header>

<section>
<h2>一、ERP 模組串接架構</h2>
<div class="flow"><div class="node">銷售訂單 SO</div><div class="arrow">→</div><div class="node">AR 應收立帳</div><div class="arrow">→</div><div class="node">收款沖帳</div><div class="arrow">→</div><div class="node">GL 總帳</div></div><br>
<div class="flow"><div class="node">採購 PO</div><div class="arrow">→</div><div class="node">原料入庫</div><div class="arrow">→</div><div class="node">AP 應付立帳</div><div class="arrow">→</div><div class="node">付款沖帳</div><div class="arrow">→</div><div class="node">GL 總帳</div></div><br>
<div class="flow"><div class="node">BOM/製令 MO</div><div class="arrow">→</div><div class="node">領料</div><div class="arrow">→</div><div class="node">WIP</div><div class="arrow">→</div><div class="node">完工入庫</div><div class="arrow">→</div><div class="node">COGS/損益</div></div>
</section>

<section>
<h2>二、經營 KPI</h2>
<div class="kpi">
<div class="card"><small>銷貨收入</small><strong>{fmt(kpis["銷貨收入"])}</strong></div>
<div class="card"><small>銷貨成本</small><strong>{fmt(kpis["銷貨成本"])}</strong></div>
<div class="card"><small>毛利率</small><strong>{pct(kpis["毛利率"])}</strong></div>
<div class="card"><small>期末現金</small><strong>{fmt(kpis["期末現金"])}</strong></div>
<div class="card"><small>AR 未收款</small><strong>{fmt(kpis["AR未收款"])}</strong></div>
<div class="card"><small>AP 未付款</small><strong>{fmt(kpis["AP未付款"])}</strong></div>
<div class="card"><small>原料庫存</small><strong>{fmt(kpis["原料庫存"])}</strong></div>
<div class="card"><small>製成品庫存</small><strong>{fmt(kpis["製成品庫存"])}</strong></div>
</div>
</section>

<section>
<h2>三、Dashboard 指標比較</h2>
{bar_html}
</section>

<section>
<h2>四、AR 應收帳款子帳</h2>
<table><tr><th>發票</th><th>客戶</th><th>產品</th><th>數量</th><th>含稅發票</th><th>已收款</th><th>未收款</th></tr>{ar_rows}</table>
</section>

<section>
<h2>五、AP 應付帳款子帳</h2>
<table><tr><th>發票</th><th>供應商</th><th>材料</th><th>數量</th><th>含稅發票</th><th>已付款</th><th>未付款</th></tr>{ap_rows}</table>
</section>

<section>
<h2>六、標準成本 vs 實際成本差異</h2>
<table><tr><th>製令</th><th>產品</th><th>標準總成本</th><th>實際總成本</th><th>差異</th><th>差異率</th><th>狀態</th></tr>{variance_rows}</table>
</section>

<section>
<h2>七、勾稽檢查</h2>
<table><tr><th>檢查項目</th><th>子帳/明細</th><th>總帳</th><th>差異</th></tr>{rec_rows}</table>
<div class="note">所有檢查項目差異為 0，代表 AR、AP、庫存明細與 GL 總帳可相互勾稽，符合 ERP 資料串接邏輯。</div>
</section>

</body>
</html>
"""


def save_outputs(outputs: dict[str, Any]) -> None:
    REPORTS.mkdir(parents=True, exist_ok=True)
    DASHBOARD.mkdir(parents=True, exist_ok=True)
    csv_outputs = {
        "ar_subledger.csv": outputs["ar"],
        "ap_subledger.csv": outputs["ap"],
        "standard_cost.csv": outputs["standard_cost"],
        "material_issue.csv": outputs["material_issue"],
        "production_cost.csv": outputs["production_cost"],
        "cost_variance_analysis.csv": outputs["cost_variance"],
        "rm_inventory_reconciliation.csv": outputs["rm_inventory"],
        "fg_inventory_reconciliation.csv": outputs["fg_inventory"],
        "gl_journal_entries.csv": outputs["gl"],
        "trial_balance.csv": outputs["trial_balance"],
        "income_statement.csv": outputs["income_statement"],
        "reconciliation_checks.csv": outputs["reconciliation"],
    }
    for filename, frame in csv_outputs.items():
        localize_output(frame).to_csv(REPORTS / filename, index=False, encoding="utf-8-sig")
    pd.Series(outputs["kpis"]).to_json(REPORTS / "kpis.json", force_ascii=False, indent=2)
    (DASHBOARD / "erp_dashboard.html").write_text(outputs["dashboard_html"], encoding="utf-8")


def run_pipeline() -> dict[str, Any]:
    data = load_data()
    ar = create_ar_subledger(data["sales_orders"], data["receipts"])
    ap = create_ap_subledger(data["purchase_orders"], data["payments"])
    standard_cost = calculate_standard_cost(
        data["products"], data["materials"], data["bom"], data["routing"]
    )
    material_issue = calculate_material_issue(data["production_orders"], data["bom"], data["materials"])
    production_cost = calculate_production_cost(data["production_orders"], material_issue)
    cost_variance = calculate_cost_variance(production_cost, standard_cost)
    rm_inventory = calculate_rm_inventory(data["materials"], data["purchase_orders"], material_issue)
    fg_inventory = calculate_fg_inventory(data["products"], production_cost, data["sales_orders"])
    gl = create_gl_entries(
        data["products"],
        data["materials"],
        ar,
        ap,
        data["receipts"],
        data["payments"],
        production_cost,
        fg_inventory,
    )
    trial_balance = create_trial_balance(gl)
    income_statement = create_income_statement(trial_balance)
    reconciliation = create_reconciliation_checks(ar, ap, rm_inventory, fg_inventory, trial_balance)
    kpis = create_kpis(trial_balance, ar, ap, rm_inventory, fg_inventory)
    dashboard_html = create_dashboard(kpis, ar, ap, cost_variance, reconciliation)

    return {
        "ar": ar,
        "ap": ap,
        "standard_cost": standard_cost,
        "material_issue": material_issue,
        "production_cost": production_cost,
        "cost_variance": cost_variance,
        "rm_inventory": rm_inventory,
        "fg_inventory": fg_inventory,
        "gl": gl,
        "trial_balance": trial_balance,
        "income_statement": income_statement,
        "reconciliation": reconciliation,
        "kpis": kpis,
        "dashboard_html": dashboard_html,
    }


def main() -> None:
    outputs = run_pipeline()
    save_outputs(outputs)
    reconciliation = outputs["reconciliation"]
    failed = reconciliation[reconciliation["Difference"].abs() >= 0.01]

    print("ERP 模擬重算完成。")
    print(f"報表輸出：{REPORTS}")
    print(f"Dashboard：{DASHBOARD / 'erp_dashboard.html'}")
    if failed.empty:
        print("勾稽檢查：全部通過。")
    else:
        print("勾稽檢查：存在差異，請檢查 reconciliation_checks.csv。")
        print(failed.to_string(index=False))


if __name__ == "__main__":
    main()
