from __future__ import annotations

import sqlite3
import re
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st


APP_DIR = Path(__file__).resolve().parent
DB_PATH = APP_DIR / "data" / "dashboard.sqlite3"
DEFAULT_DATA_DIR = Path(r"C:\Users\DELL\Desktop\ai数字员工\数据")

MATERIAL_ALIASES = {
    "material_name": ["素材名称", "视频名称", "标题"],
    "material_id": ["素材ID", "视频ID", "素材 id", "素材编号"],
    "video_url": ["视频链接", "链接"],
    "net_roi": ["净成交ROI", "净ROI", "ROI/支付ROI"],
    "net_revenue": ["净成交金额", "用户实际支付净成交金额"],
    "net_orders": ["净成交订单数", "净订单数"],
    "refund_rate": ["1小时内退款率", "退款率", "调控1小时内退款率"],
    "impressions": ["整体展示次数", "展示", "展示次数"],
    "clicks": ["整体点击次数", "点击", "点击次数"],
    "ctr": ["整体点击率", "点击率", "CTR"],
    "cvr": ["整体转化率", "转化率", "CVR"],
    "spend": ["整体消耗", "基础消耗", "消耗"],
    "pay_roi": ["整体支付ROI", "支付ROI"],
    "pay_revenue": ["整体成交金额", "成交金额"],
    "pay_orders": ["整体成交订单数", "订单数"],
    "created_at": ["素材创建时间", "创建时间"],
    "duration": ["素材时长"],
    "assessment": ["素材评估"],
    "source": ["素材来源"],
    "tags": ["标签"],
}

CONTROL_ALIASES = {
    "control_name": ["调控任务名称"],
    "control_id": ["调控任务ID"],
    "control_status": ["调控状态"],
    "created_at": ["创建时间"],
    "date": ["日期"],
    "impressions": ["调控展示次数"],
    "clicks": ["调控点击次数"],
    "ctr": ["调控点击率"],
    "cvr": ["调控转化率"],
    "spend": ["调控消耗"],
    "orders": ["调控成交订单数"],
    "revenue": ["调控成交金额"],
    "pay_roi": ["调控支付ROI"],
    "net_revenue": ["调控净成交金额"],
    "net_roi": ["调控净成交ROI"],
    "refund_rate": ["调控1小时内退款率"],
}

ORDER_ALIASES = {
    "parent_order_id": ["主订单编号"],
    "order_id": ["子订单编号"],
    "product_name": ["选购商品", "商品名称"],
    "sku": ["货号", "SKU"],
    "product_id": ["商品ID"],
    "quantity": ["商品数量"],
    "goods_amount": ["商品金额"],
    "submitted_at": ["订单提交时间"],
    "paid_at": ["支付完成时间"],
    "completed_at": ["订单完成时间"],
    "order_status": ["订单状态"],
    "aftersale_status": ["售后状态"],
    "shipped_at": ["发货时间"],
    "payable_amount": ["订单应付金额"],
    "merchant_income": ["商家收入金额"],
}


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with connect() as conn:
        conn.executescript(
            """
            create table if not exists products (
                id integer primary key autoincrement,
                product_name text not null unique,
                sku text default '',
                sale_price real default 0,
                actual_price real default 0,
                product_cost real default 0,
                shipping_fee real default 0,
                freight_insurance real default 0,
                platform_rate real default 0,
                commission_rate real default 0,
                expected_refund_rate real default 0.12,
                target_roi real default 4,
                owner text default '老板/运营',
                is_default integer default 0
            );

            create table if not exists imports (
                id integer primary key autoincrement,
                kind text not null,
                source_name text not null,
                imported_at text not null,
                row_count integer default 0
            );

            create table if not exists app_settings (
                key text primary key,
                value text
            );

            create table if not exists material_rows (
                id integer primary key autoincrement,
                import_id integer not null,
                imported_at text not null,
                source_name text not null,
                product_name text,
                material_name text,
                material_id text,
                video_url text,
                net_roi real,
                net_revenue real,
                net_orders real,
                refund_rate real,
                impressions real,
                clicks real,
                ctr real,
                cvr real,
                spend real,
                pay_roi real,
                pay_revenue real,
                pay_orders real,
                estimated_profit real,
                spend_share real,
                layer text,
                advice text,
                task_type text,
                owner text,
                smart_goal text,
                created_at text,
                duration text,
                assessment text,
                raw_json text
            );

            create table if not exists control_rows (
                id integer primary key autoincrement,
                import_id integer not null,
                imported_at text not null,
                source_name text not null,
                control_name text,
                control_id text,
                control_status text,
                created_at text,
                date text,
                impressions real,
                clicks real,
                ctr real,
                cvr real,
                spend real,
                orders real,
                revenue real,
                pay_roi real,
                net_revenue real,
                net_roi real,
                refund_rate real,
                raw_json text
            );

            create table if not exists order_rows (
                id integer primary key autoincrement,
                import_id integer not null,
                imported_at text not null,
                source_name text not null,
                parent_order_id text,
                order_id text,
                product_name text,
                sku text,
                product_id text,
                quantity real,
                goods_amount real,
                submitted_at text,
                paid_at text,
                completed_at text,
                order_status text,
                aftersale_status text,
                shipped_at text,
                payable_amount real,
                merchant_income real,
                is_refund integer default 0,
                estimated_profit real,
                raw_json text
            );

            create table if not exists tasks (
                id integer primary key autoincrement,
                task_date text not null,
                product_name text,
                material_id text,
                material_name text,
                task_type text not null,
                owner text not null,
                smart_goal text not null,
                action text not null,
                due_at text not null,
                status text default '待执行',
                note text default '',
                evidence text default '',
                review_result text default '',
                source_import_id integer,
                created_at text not null,
                updated_at text not null
            );
            """
        )
        count = conn.execute("select count(*) from products").fetchone()[0]
        if count == 0:
            conn.execute(
                """
                insert into products (
                    product_name, sku, sale_price, actual_price, product_cost,
                    shipping_fee, freight_insurance, platform_rate, commission_rate,
                    expected_refund_rate, target_roi, owner, is_default
                ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                """,
                ("冰丝通勤裤", "默认SKU", 159, 126, 55, 6, 0, 0.05, 0, 0.12, 4, "老板/运营"),
            )


def read_table(sql: str, params: tuple[Any, ...] = ()) -> pd.DataFrame:
    with connect() as conn:
        return pd.read_sql_query(sql, conn, params=params)


def execute(sql: str, params: tuple[Any, ...] = ()) -> None:
    with connect() as conn:
        conn.execute(sql, params)


def get_setting(key: str, default: str = "") -> str:
    with connect() as conn:
        row = conn.execute("select value from app_settings where key=?", (key,)).fetchone()
    return default if row is None else str(row["value"])


def set_setting(key: str, value: Any) -> None:
    with connect() as conn:
        conn.execute(
            "insert into app_settings(key, value) values (?, ?) on conflict(key) do update set value=excluded.value",
            (key, str(value)),
        )


def parse_number(value: Any) -> float | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace(",", "")
    if not text or text in {"-", "nan", "None"}:
        return None
    is_percent = text.endswith("%")
    text = text.replace("%", "")
    try:
        number = float(text)
        return number / 100 if is_percent else number
    except ValueError:
        return None


def first_col(df: pd.DataFrame, aliases: list[str]) -> str | None:
    normalized = {str(c).strip().lower(): c for c in df.columns}
    for alias in aliases:
        key = alias.strip().lower()
        if key in normalized:
            return normalized[key]
    return None


def normalize(df: pd.DataFrame, aliases: dict[str, list[str]]) -> pd.DataFrame:
    out = pd.DataFrame()
    for target, names in aliases.items():
        col = first_col(df, names)
        out[target] = df[col] if col is not None else None
    return out


def read_excel_or_csv(path_or_file: Any) -> pd.DataFrame:
    name = getattr(path_or_file, "name", str(path_or_file)).lower()
    if name.endswith(".csv"):
        for encoding in ("utf-8-sig", "utf-8", "gb18030"):
            try:
                return pd.read_csv(path_or_file, dtype=str, encoding=encoding)
            except UnicodeDecodeError:
                if hasattr(path_or_file, "seek"):
                    path_or_file.seek(0)
        return pd.read_csv(path_or_file, dtype=str)
    return pd.read_excel(path_or_file, dtype=str)


def money_cols() -> list[str]:
    return ["net_roi", "net_revenue", "net_orders", "refund_rate", "impressions", "clicks", "ctr", "cvr", "spend", "pay_roi", "pay_revenue", "pay_orders"]


def control_number_cols() -> list[str]:
    return ["impressions", "clicks", "ctr", "cvr", "spend", "orders", "revenue", "pay_roi", "net_revenue", "net_roi", "refund_rate"]


def order_number_cols() -> list[str]:
    return ["quantity", "goods_amount", "payable_amount", "merchant_income"]


def product_df() -> pd.DataFrame:
    return read_table("select * from products order by is_default desc, id asc")


def default_product() -> dict[str, Any]:
    products = product_df()
    if products.empty:
        return {"product_name": "未归属商品", "target_roi": 4, "owner": "老板/运营"}
    return products.iloc[0].to_dict()


def product_profit_unit(product: dict[str, Any]) -> float:
    actual_price = float(product.get("actual_price") or product.get("sale_price") or 0)
    platform_fee = actual_price * float(product.get("platform_rate") or 0)
    commission_fee = actual_price * float(product.get("commission_rate") or 0)
    return actual_price - float(product.get("product_cost") or 0) - float(product.get("shipping_fee") or 0) - float(product.get("freight_insurance") or 0) - platform_fee - commission_fee


def breakeven_roi(product: dict[str, Any]) -> float:
    actual_price = float(product.get("actual_price") or product.get("sale_price") or 0)
    unit_profit = product_profit_unit(product)
    if actual_price <= 0 or unit_profit <= 0:
        return float(product.get("target_roi") or 4)
    basic = actual_price / unit_profit
    refund = min(max(float(product.get("expected_refund_rate") or 0), 0), 0.95)
    return basic / (1 - refund)


def infer_product(material_name: str, products: pd.DataFrame) -> dict[str, Any]:
    if products.empty:
        return default_product()
    text = str(material_name or "")
    for _, row in products.iterrows():
        name = str(row["product_name"])
        if name and name in text:
            return row.to_dict()
    return products.iloc[0].to_dict()


def classify_materials(df: pd.DataFrame) -> pd.DataFrame:
    products = product_df()
    total_spend = float(df["spend"].fillna(0).sum() or 0)
    avg_ctr = float(df["ctr"].dropna().mean() or 0)
    rows = []
    for _, row in df.iterrows():
        item = row.to_dict()
        product = infer_product(item.get("material_name"), products)
        target_roi = float(product.get("target_roi") or 4)
        owner = product.get("owner") or "老板/运营"
        risk_roi = breakeven_roi(product)
        unit_profit = product_profit_unit(product)
        net_orders = float(item.get("net_orders") or 0)
        net_revenue = float(item.get("net_revenue") or 0)
        spend = float(item.get("spend") or 0)
        net_roi = float(item.get("net_roi") or 0)
        refund_rate = float(item.get("refund_rate") or 0)
        ctr = float(item.get("ctr") or 0)
        cvr = float(item.get("cvr") or 0)
        spend_share = spend / total_spend if total_spend > 0 else 0
        estimated_profit = unit_profit * net_orders - spend

        layer = "待重剪素材"
        task_type = "重剪"
        advice = "有一定数据但未达到目标，建议优化前3秒、镜头顺序和成交理由。"
        smart_goal = f"新版素材上线后次日净ROI≥{target_roi:.1f}，点击率不低于当前均值。"

        if net_roi >= 6 and net_orders >= 3 and refund_rate <= 0.10:
            layer, task_type = "利润爆款", "追投"
            advice = "建议追投50-100元，并生成3个复刻/重剪版本。"
            smart_goal = f"追投后次日净ROI≥{target_roi:.1f}，退款率≤15%。"
        elif net_roi >= target_roi * 1.5 and net_orders >= 2 and refund_rate <= 0.15 and spend >= 30:
            layer, task_type = "可追投素材", "追投"
            advice = "建议小额追投50-100元，次日复验消耗、净ROI和退款率。"
            smart_goal = f"追投消耗50-100元后，净ROI≥{target_roi:.1f}。"
        elif net_orders >= 5 and refund_rate >= 0.20:
            layer, task_type = "高退款风险素材", "停止追投"
            advice = "停止追投，补充尺码、材质、颜色和适用人群说明，做降退款重剪。"
            smart_goal = "新版内容退款率降至15%以内。"
        elif spend_share >= 0.30 and net_orders > 0 and risk_roi <= net_roi < target_roi:
            layer, task_type = "流量锚点素材", "重剪"
            advice = "保留在素材池，不直接删除；用相同卖点复刻替代素材。"
            smart_goal = f"产出1条替代素材，目标净ROI≥{target_roi:.1f}。"
        elif spend >= 80 and net_orders == 0 and ctr < avg_ctr and cvr == 0:
            layer, task_type = "无效消耗素材", "素材池处理"
            advice = "建议移出素材池或停止复用，避免继续无效消耗。"
            smart_goal = "次日该素材无继续消耗，计划整体ROI不下降。"
        elif spend < 30 or net_orders < 2:
            layer, task_type = "样本不足素材", "观察"
            advice = "样本不足，暂不强判断，可继续小额观察或等待更多数据。"
            smart_goal = "补足测试样本后再判断。"

        item.update(
            {
                "product_name": product.get("product_name", "未归属商品"),
                "estimated_profit": round(estimated_profit, 2),
                "spend_share": spend_share,
                "layer": layer,
                "advice": advice,
                "task_type": task_type,
                "owner": owner,
                "smart_goal": smart_goal,
            }
        )
        rows.append(item)
    return pd.DataFrame(rows)


def import_material_file(path_or_file: Any, source_name: str) -> int:
    raw = read_excel_or_csv(path_or_file)
    df = normalize(raw, MATERIAL_ALIASES)
    for col in money_cols():
        df[col] = df[col].map(parse_number)
    df["material_id"] = df["material_id"].astype(str).str.strip()
    df = df[df["material_id"].notna() & (df["material_id"] != "") & (df["material_id"] != "nan")]
    df = df[~((df["impressions"].fillna(0) == 0) & (df["spend"].fillna(0) == 0))]
    df = df.drop_duplicates(subset=["material_id"], keep="first")
    df = classify_materials(df)

    imported_at = datetime.now().isoformat(timespec="seconds")
    with connect() as conn:
        cur = conn.execute(
            "insert into imports(kind, source_name, imported_at, row_count) values (?, ?, ?, ?)",
            ("material", source_name, imported_at, len(df)),
        )
        import_id = int(cur.lastrowid)
        for _, row in df.iterrows():
            conn.execute(
                """
                insert into material_rows (
                    import_id, imported_at, source_name, product_name, material_name, material_id,
                    video_url, net_roi, net_revenue, net_orders, refund_rate, impressions, clicks,
                    ctr, cvr, spend, pay_roi, pay_revenue, pay_orders, estimated_profit, spend_share,
                    layer, advice, task_type, owner, smart_goal, created_at, duration, assessment, raw_json
                ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    import_id,
                    imported_at,
                    source_name,
                    row.get("product_name"),
                    row.get("material_name"),
                    row.get("material_id"),
                    row.get("video_url"),
                    row.get("net_roi"),
                    row.get("net_revenue"),
                    row.get("net_orders"),
                    row.get("refund_rate"),
                    row.get("impressions"),
                    row.get("clicks"),
                    row.get("ctr"),
                    row.get("cvr"),
                    row.get("spend"),
                    row.get("pay_roi"),
                    row.get("pay_revenue"),
                    row.get("pay_orders"),
                    row.get("estimated_profit"),
                    row.get("spend_share"),
                    row.get("layer"),
                    row.get("advice"),
                    row.get("task_type"),
                    row.get("owner"),
                    row.get("smart_goal"),
                    str(row.get("created_at") or ""),
                    str(row.get("duration") or ""),
                    str(row.get("assessment") or ""),
                    row.to_json(force_ascii=False),
                ),
            )
    return import_id


def import_control_file(path_or_file: Any, source_name: str) -> int:
    raw = read_excel_or_csv(path_or_file)
    df = normalize(raw, CONTROL_ALIASES)
    for col in control_number_cols():
        df[col] = df[col].map(parse_number)
    df = df[df["control_id"].notna()]
    imported_at = datetime.now().isoformat(timespec="seconds")
    with connect() as conn:
        cur = conn.execute(
            "insert into imports(kind, source_name, imported_at, row_count) values (?, ?, ?, ?)",
            ("control", source_name, imported_at, len(df)),
        )
        import_id = int(cur.lastrowid)
        for _, row in df.iterrows():
            conn.execute(
                """
                insert into control_rows (
                    import_id, imported_at, source_name, control_name, control_id, control_status,
                    created_at, date, impressions, clicks, ctr, cvr, spend, orders, revenue,
                    pay_roi, net_revenue, net_roi, refund_rate, raw_json
                ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    import_id,
                    imported_at,
                    source_name,
                    row.get("control_name"),
                    str(row.get("control_id") or ""),
                    row.get("control_status"),
                    str(row.get("created_at") or ""),
                    str(row.get("date") or ""),
                    row.get("impressions"),
                    row.get("clicks"),
                    row.get("ctr"),
                    row.get("cvr"),
                    row.get("spend"),
                    row.get("orders"),
                    row.get("revenue"),
                    row.get("pay_roi"),
                    row.get("net_revenue"),
                    row.get("net_roi"),
                    row.get("refund_rate"),
                    row.to_json(force_ascii=False),
                ),
            )
    return import_id


def is_refund_order(order_status: Any, aftersale_status: Any) -> int:
    text = f"{order_status or ''} {aftersale_status or ''}"
    refund_words = ["退款成功", "待收退货", "退货", "退款"]
    return int(any(word in text for word in refund_words))


def status_text(series: pd.Series) -> pd.Series:
    return series.astype(str).str.replace("\t", "", regex=False).str.strip()


def refund_mask_from_orders(df: pd.DataFrame) -> pd.Series:
    aftersale = status_text(df["aftersale_status"])
    return aftersale.str.contains("退款成功|待收退货|退货|退款", na=False)


def closed_cancel_mask_from_orders(df: pd.DataFrame) -> pd.Series:
    status = status_text(df["order_status"])
    aftersale = status_text(df["aftersale_status"])
    return status.str.contains("已关闭", na=False) & aftersale.isin(["", "-", "nan", "None"])


def import_order_file(path_or_file: Any, source_name: str) -> int:
    raw = read_excel_or_csv(path_or_file)
    df = normalize(raw, ORDER_ALIASES)
    for col in order_number_cols():
        df[col] = df[col].map(parse_number)
    df["order_id"] = df["order_id"].astype(str).str.replace("\t", "", regex=False).str.strip()
    df["parent_order_id"] = df["parent_order_id"].astype(str).str.replace("\t", "", regex=False).str.strip()
    df["product_id"] = df["product_id"].astype(str).str.replace("\t", "", regex=False).str.strip()
    df = df[df["order_id"].notna() & (df["order_id"] != "") & (df["order_id"] != "nan")]
    df = df.drop_duplicates(subset=["order_id"], keep="first")

    products = product_df()
    imported_at = datetime.now().isoformat(timespec="seconds")
    with connect() as conn:
        cur = conn.execute(
            "insert into imports(kind, source_name, imported_at, row_count) values (?, ?, ?, ?)",
            ("order", source_name, imported_at, len(df)),
        )
        import_id = int(cur.lastrowid)
        for _, row in df.iterrows():
            product = infer_product(row.get("product_name"), products)
            refund = is_refund_order(row.get("order_status"), row.get("aftersale_status"))
            qty = float(row.get("quantity") or 1)
            income = float(row.get("merchant_income") or row.get("payable_amount") or 0)
            cost = float(product.get("product_cost") or 0) * qty
            shipping = float(product.get("shipping_fee") or 0)
            insurance = float(product.get("freight_insurance") or 0)
            estimated_profit = 0 if refund else income - cost - shipping - insurance
            conn.execute(
                """
                insert into order_rows (
                    import_id, imported_at, source_name, parent_order_id, order_id, product_name,
                    sku, product_id, quantity, goods_amount, submitted_at, paid_at, completed_at,
                    order_status, aftersale_status, shipped_at, payable_amount, merchant_income,
                    is_refund, estimated_profit, raw_json
                ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    import_id,
                    imported_at,
                    source_name,
                    row.get("parent_order_id"),
                    row.get("order_id"),
                    row.get("product_name"),
                    row.get("sku"),
                    row.get("product_id"),
                    row.get("quantity"),
                    row.get("goods_amount"),
                    str(row.get("submitted_at") or ""),
                    str(row.get("paid_at") or ""),
                    str(row.get("completed_at") or ""),
                    row.get("order_status"),
                    row.get("aftersale_status"),
                    str(row.get("shipped_at") or ""),
                    row.get("payable_amount"),
                    row.get("merchant_income"),
                    refund,
                    round(estimated_profit, 2),
                    row.to_json(force_ascii=False),
                ),
            )
    return import_id


def latest_material_import_id() -> int | None:
    df = read_table("select id from imports where kind='material' order by imported_at desc, id desc limit 1")
    return None if df.empty else int(df.iloc[0]["id"])


def latest_materials() -> pd.DataFrame:
    import_id = latest_material_import_id()
    if import_id is None:
        return pd.DataFrame()
    return read_table("select * from material_rows where import_id=? order by spend desc", (import_id,))


def latest_material_import() -> dict[str, Any] | None:
    df = read_table("select * from imports where kind='material' order by imported_at desc, id desc limit 1")
    if df.empty:
        return None
    return df.iloc[0].to_dict()


def latest_orders() -> pd.DataFrame:
    df = read_table("select id from imports where kind='order' order by imported_at desc, id desc limit 1")
    if df.empty:
        return pd.DataFrame()
    return read_table("select * from order_rows where import_id=? order by paid_at desc", (int(df.iloc[0]["id"]),))


def parse_source_date_range(source_name: str) -> tuple[pd.Timestamp | None, pd.Timestamp | None]:
    dates = re.findall(r"20\d{2}[-_]\d{2}[-_]\d{2}", source_name or "")
    parsed = [pd.to_datetime(d.replace("_", "-"), errors="coerce") for d in dates]
    parsed = [d for d in parsed if not pd.isna(d)]
    if len(parsed) >= 2:
        return parsed[0].normalize(), parsed[1].normalize()
    if len(parsed) == 1:
        return parsed[0].normalize(), parsed[0].normalize()
    return None, None


def clean_datetime_series(values: pd.Series) -> pd.Series:
    text = values.astype(str).str.replace("\t", "", regex=False).str.strip()
    text = text.replace({"": None, "nan": None, "None": None, "-": None})
    return pd.to_datetime(text, errors="coerce")


def order_paid_date_range(orders: pd.DataFrame) -> tuple[pd.Timestamp | None, pd.Timestamp | None]:
    if orders.empty or "paid_at" not in orders:
        return None, None
    paid = clean_datetime_series(orders["paid_at"]).dropna()
    if paid.empty:
        return None, None
    return paid.min().normalize(), paid.max().normalize()


def latest_material_spend() -> float:
    df = latest_materials()
    if df.empty:
        return 0.0
    return float(df["spend"].fillna(0).sum())


def is_same_date_range(left_start: pd.Timestamp | None, left_end: pd.Timestamp | None, right_start: pd.Timestamp | None, right_end: pd.Timestamp | None) -> bool:
    if any(x is None for x in [left_start, left_end, right_start, right_end]):
        return False
    return left_start.date() == right_start.date() and left_end.date() == right_end.date()


def profit_ad_spend_source(orders: pd.DataFrame) -> dict[str, Any]:
    order_start, order_end = order_paid_date_range(orders)
    material_import = latest_material_import()
    material_start, material_end = parse_source_date_range(material_import["source_name"] if material_import else "")
    material_spend = latest_material_spend()
    matched = is_same_date_range(order_start, order_end, material_start, material_end)
    manual_fee = parse_number(get_setting("manual_ad_spend", "0")) or 0.0
    if matched:
        return {
            "ready": True,
            "source": "素材表自动匹配",
            "ad_spend": material_spend,
            "order_start": order_start,
            "order_end": order_end,
            "material_start": material_start,
            "material_end": material_end,
            "material_spend": material_spend,
            "manual_fee": manual_fee,
            "matched": True,
        }
    return {
        "ready": manual_fee > 0,
        "source": "手动推广费",
        "ad_spend": manual_fee,
        "order_start": order_start,
        "order_end": order_end,
        "material_start": material_start,
        "material_end": material_end,
        "material_spend": material_spend,
        "manual_fee": manual_fee,
        "matched": False,
    }


def order_profit_model(orders: pd.DataFrame, ad_spend: float, ad_start: pd.Timestamp | None, ad_end: pd.Timestamp | None) -> dict[str, Any]:
    if orders.empty:
        return {"has_orders": False}

    orders = orders.copy()
    orders["paid_dt"] = clean_datetime_series(orders["paid_at"])
    orders["shipped_dt"] = clean_datetime_series(orders["shipped_at"])
    orders = orders[orders["paid_dt"].notna()]
    if orders.empty:
        return {"has_orders": False}

    order_min = orders["paid_dt"].min().normalize()
    order_max = orders["paid_dt"].max().normalize()
    period_start = ad_start or order_min
    period_end = ad_end or order_max
    period_end_inclusive = period_end + pd.Timedelta(days=1) - pd.Timedelta(seconds=1)
    aligned = orders[(orders["paid_dt"] >= period_start) & (orders["paid_dt"] <= period_end_inclusive)].copy()

    if aligned.empty:
        return {
            "has_orders": True,
            "aligned_empty": True,
            "order_min": order_min,
            "order_max": order_max,
            "period_start": period_start,
            "period_end": period_end,
            "refund_rate": 0.0,
            "loss_rate": 0.0,
            "uses_estimation": False,
        }

    products = product_df()
    shipped_mask = aligned["shipped_dt"].notna() | aligned["order_status"].astype(str).str.contains("已发货|已完成", na=False)
    completed_mask = aligned["order_status"].astype(str).str.contains("已完成", na=False)
    refund_mask = refund_mask_from_orders(aligned)
    closed_cancel_mask = closed_cancel_mask_from_orders(aligned)
    loss_mask = refund_mask | closed_cancel_mask
    status = status_text(aligned["order_status"])
    aftersale = status_text(aligned["aftersale_status"])
    pending_status_mask = status.str.contains("待支付|待发货|待收货|待确认|待成团|待处理", na=False)
    pending_aftersale_mask = aftersale.str.contains("售后中|待审核|待买家处理|待商家处理", na=False)
    uncertain_mask = (pending_status_mask | pending_aftersale_mask) & ~loss_mask
    confirmed_kept_mask = ~loss_mask & ~uncertain_mask
    settled_mask = confirmed_kept_mask | loss_mask

    qty_all = aligned["quantity"].fillna(1).clip(lower=0).sum()
    qty_refund = aligned.loc[refund_mask, "quantity"].fillna(1).clip(lower=0).sum()
    refund_rate = float(qty_refund / qty_all) if qty_all else 0.0
    refund_rate = min(max(refund_rate, 0), 0.95)

    settled_qty = aligned.loc[settled_mask, "quantity"].fillna(1).clip(lower=0).sum()
    settled_loss_qty = aligned.loc[loss_mask, "quantity"].fillna(1).clip(lower=0).sum()
    loss_rate = float(settled_loss_qty / settled_qty) if settled_qty else refund_rate
    loss_rate = min(max(loss_rate, 0), 0.95)
    uses_estimation = bool(aligned.loc[uncertain_mask, "quantity"].fillna(1).clip(lower=0).sum() > 0)

    shipped_cost = 0.0
    insurance_cost = 0.0
    product_cost = 0.0
    platform_fee = 0.0
    estimated_sales = 0.0

    for _, row in aligned.iterrows():
        product = infer_product(row.get("product_name"), products)
        qty = float(row.get("quantity") or 1)
        income = float(row.get("merchant_income") or row.get("payable_amount") or 0)
        is_shipped = bool(shipped_mask.loc[row.name])
        is_confirmed_kept = bool(confirmed_kept_mask.loc[row.name])
        is_uncertain = bool(uncertain_mask.loc[row.name])
        if is_shipped:
            shipped_cost += qty * float(product.get("shipping_fee") or 0)
            insurance_cost += qty * float(product.get("freight_insurance") or 0)
        keep_ratio = 0.0
        if is_confirmed_kept:
            keep_ratio = 1.0
        elif is_uncertain:
            keep_ratio = 1.0 - loss_rate
        if keep_ratio > 0:
            estimated_sales += income * keep_ratio
            product_cost += qty * keep_ratio * float(product.get("product_cost") or 0)
            platform_fee += income * keep_ratio * float(product.get("platform_rate") or 0)

    paid_qty = aligned["quantity"].fillna(1).clip(lower=0).sum()
    shipped_qty = aligned.loc[shipped_mask, "quantity"].fillna(1).clip(lower=0).sum()
    actual_refund_qty = aligned.loc[refund_mask, "quantity"].fillna(1).clip(lower=0).sum()
    closed_cancel_qty = aligned.loc[closed_cancel_mask, "quantity"].fillna(1).clip(lower=0).sum()
    uncertain_qty = aligned.loc[uncertain_mask, "quantity"].fillna(1).clip(lower=0).sum()
    estimated_uncertain_refund_qty = uncertain_qty * loss_rate
    estimated_uncertain_kept_qty = uncertain_qty - estimated_uncertain_refund_qty
    confirmed_kept_qty = aligned.loc[confirmed_kept_mask, "quantity"].fillna(1).clip(lower=0).sum()
    profit = estimated_sales - shipped_cost - insurance_cost - platform_fee - product_cost - ad_spend

    return {
        "has_orders": True,
        "aligned_empty": False,
        "order_min": order_min,
        "order_max": order_max,
        "period_start": period_start,
        "period_end": period_end,
        "refund_rate": refund_rate,
        "loss_rate": loss_rate,
        "uses_estimation": uses_estimation,
        "paid_qty": float(paid_qty),
        "shipped_qty": float(shipped_qty),
        "actual_refund_qty": float(actual_refund_qty),
        "closed_cancel_qty": float(closed_cancel_qty),
        "uncertain_qty": float(uncertain_qty),
        "estimated_uncertain_refund_qty": float(estimated_uncertain_refund_qty),
        "estimated_uncertain_kept_qty": float(estimated_uncertain_kept_qty),
        "confirmed_kept_qty": float(confirmed_kept_qty),
        "estimated_sales": float(estimated_sales),
        "shipping_cost": float(shipped_cost),
        "insurance_cost": float(insurance_cost),
        "platform_fee": float(platform_fee),
        "product_cost": float(product_cost),
        "ad_spend": float(ad_spend),
        "profit": float(profit),
        "aligned_rows": len(aligned),
    }


def render_profit_model(model: dict[str, Any]) -> None:
    if model.get("has_orders") and not model.get("aligned_empty"):
        uses_estimation = bool(model.get("uses_estimation"))
        st.markdown("**订单利润测算结果**")
        caption = (
            f"测算周期：{model['period_start'].date()} 至 {model['period_end'].date()}；"
            f"订单数据周期：{model['order_min'].date()} 至 {model['order_max'].date()}。"
        )
        if uses_estimation:
            caption += "存在状态未确定订单，系统按已确定订单的未成交率做预估。"
        else:
            caption += "订单状态已确定，系统按实际订单数据计算，不做成熟期预估。"
        st.caption(caption)
        p1, p2, p3, p4 = st.columns(4)
        sales_label = "预估最终销售额" if uses_estimation else "实际成交销售额"
        profit_label = "预估真实利润" if uses_estimation else "实际真实利润"
        p1.metric(sales_label, f"{model['estimated_sales']:,.2f}")
        p2.metric("推广费用", f"{model['ad_spend']:,.2f}")
        p3.metric(profit_label, f"{model['profit']:,.2f}")
        p4.metric("实际退货率", f"{model['refund_rate']:.1%}")

        q1, q2, q3, q4, q5 = st.columns(5)
        q1.metric("周期支付件数", f"{model['paid_qty']:,.0f}")
        q2.metric("已发出件数", f"{model['shipped_qty']:,.0f}", help="只要发货，就计快递费和运费险。")
        q3.metric("已确认成交件数", f"{model['confirmed_kept_qty']:,.1f}")
        if uses_estimation:
            q4.metric("状态未确定件数", f"{model['uncertain_qty']:,.1f}")
            q5.metric("预估未确定成交件数", f"{model['estimated_uncertain_kept_qty']:,.1f}")
            st.caption(
                f"已确定订单未成交率：{model['loss_rate']:.1%}，仅用于预估状态未确定订单。"
                f"其中周期内已识别退款/退货 {model['actual_refund_qty']:.0f} 件，关闭未发货 {model['closed_cancel_qty']:.0f} 件。"
            )
        else:
            q4.metric("退款/退货件数", f"{model['actual_refund_qty']:,.0f}")
            q5.metric("关闭未发货件数", f"{model['closed_cancel_qty']:,.0f}")
            st.caption(
                f"周期内已识别退款/退货 {model['actual_refund_qty']:.0f} 件，关闭未发货 {model['closed_cancel_qty']:.0f} 件；"
                "没有状态未确定订单，因此不启用成熟期或近10天预估。"
            )

        cost_rows = pd.DataFrame(
            [
                {"项目": "发货快递费", "计算口径": "已发出件数 × 快递费/单", "金额": model["shipping_cost"]},
                {"项目": "运费险", "计算口径": "已发出件数 × 运费险/单", "金额": model["insurance_cost"]},
                {"项目": "商品成本", "计算口径": "最终成交件数 × 单件成本", "金额": model["product_cost"]},
                {"项目": "平台扣点", "计算口径": f"{sales_label} × 平台扣点", "金额": model["platform_fee"]},
                {"项目": "推广费用", "计算口径": "手填推广费或素材表周期消耗", "金额": model["ad_spend"]},
                {"项目": profit_label, "计算口径": f"{sales_label} - 以上成本", "金额": model["profit"]},
            ]
        )
        st.dataframe(cost_rows, width="stretch", hide_index=True)
        if uses_estimation:
            st.info(
                "只有状态未确定订单会进入预估；已完成、退款/退货、关闭未发货等确定状态订单都按实际数据计算。"
            )
        else:
            st.info("本次订单表均按确定状态处理，测算结果来自实际订单数据，没有成熟期截止或最近10天预估。")
    elif model.get("aligned_empty"):
        st.warning(
            f"订单表存在，但没有匹配测算周期 {model['period_start'].date()} 至 {model['period_end'].date()} 的订单。"
            "请确认订单数据和测算时间段是否一致。"
        )
    else:
        st.warning("订单表存在，但支付时间无法解析，暂不能做真实利润预估。")


def create_tasks_from_materials(selected: pd.DataFrame) -> int:
    now = datetime.now()
    count = 0
    with connect() as conn:
        for _, row in selected.iterrows():
            task_type = row["task_type"]
            if task_type == "观察":
                continue
            exists = conn.execute(
                """
                select count(*) from tasks
                where material_id=? and task_type=? and status in ('待执行','进行中','已完成','待验证','逾期')
                """,
                (str(row["material_id"]), task_type),
            ).fetchone()[0]
            if exists:
                continue
            due = now.replace(hour=18, minute=0, second=0, microsecond=0)
            owner = row["owner"] or ("剪辑" if task_type == "重剪" else "老板/运营")
            if task_type == "重剪":
                owner = "剪辑"
                due = now + timedelta(days=1)
            action = f"{row['advice']} 素材ID：{row['material_id']}。"
            conn.execute(
                """
                insert into tasks (
                    task_date, product_name, material_id, material_name, task_type, owner,
                    smart_goal, action, due_at, status, source_import_id, created_at, updated_at
                ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(date.today()),
                    row["product_name"],
                    str(row["material_id"]),
                    row["material_name"],
                    task_type,
                    owner,
                    row["smart_goal"],
                    action,
                    due.isoformat(timespec="minutes"),
                    "待执行",
                    int(row["import_id"]),
                    now.isoformat(timespec="seconds"),
                    now.isoformat(timespec="seconds"),
                ),
            )
            count += 1
    return count


def update_task(task_id: int, status: str, note: str, evidence: str) -> None:
    execute(
        "update tasks set status=?, note=?, evidence=?, updated_at=? where id=?",
        (status, note, evidence, datetime.now().isoformat(timespec="seconds"), task_id),
    )


def run_review() -> int:
    materials = latest_materials()
    if materials.empty:
        return 0
    latest_by_id = materials.drop_duplicates("material_id").set_index("material_id").to_dict("index")
    tasks = read_table("select * from tasks where status in ('已完成', '待验证')")
    products = product_df().set_index("product_name").to_dict("index") if not product_df().empty else {}
    reviewed = 0
    with connect() as conn:
        for _, task in tasks.iterrows():
            material_id = str(task["material_id"])
            latest = latest_by_id.get(material_id)
            if not latest:
                result = "待观察：最新素材表未找到该素材。"
            else:
                product = products.get(task["product_name"], default_product())
                target = float(product.get("target_roi") or 4)
                net_roi = float(latest.get("net_roi") or 0)
                refund = float(latest.get("refund_rate") or 0)
                spend = float(latest.get("spend") or 0)
                if task["task_type"] == "停止追投":
                    result = "有效：最新数据消耗较低，可继续观察。" if spend < 30 else "无效/未完全执行：最新仍有明显消耗。"
                elif net_roi >= target and refund <= 0.15:
                    result = f"有效：最新净ROI {net_roi:.2f} 达到目标，退款率 {refund:.1%}。"
                elif spend < 30:
                    result = "待观察：最新消耗不足30元，样本还不够。"
                else:
                    result = f"无效：最新净ROI {net_roi:.2f} 未达目标 {target:.1f}。"
            conn.execute(
                "update tasks set status='待验证', review_result=?, updated_at=? where id=?",
                (result, datetime.now().isoformat(timespec="seconds"), int(task["id"])),
            )
            reviewed += 1
    return reviewed


def page_import() -> None:
    st.subheader("数据导入")
    st.caption("优先用你桌面数据目录里的真实表，也支持手动上传。")

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**从本地目录导入**")
        data_dir = Path(st.text_input("数据目录", str(DEFAULT_DATA_DIR)))
        kind = st.radio("文件类型", ["素材表", "调控表", "订单/退款表"], horizontal=True)
        files = []
        if data_dir.exists():
            all_files = [p for p in data_dir.iterdir() if p.suffix.lower() in {".xlsx", ".csv"}]
            if kind == "调控表":
                files = [p for p in all_files if "调控" in p.name]
            elif kind == "订单/退款表":
                files = [p for p in all_files if p.suffix.lower() == ".csv" or "订单" in p.name or "退款" in p.name]
            else:
                files = [p for p in all_files if p.suffix.lower() == ".xlsx" and ("素材" in p.name or ("全域数据" in p.name and "调控" not in p.name))]
            files = sorted(files, key=lambda p: p.stat().st_mtime, reverse=True)
        selected = st.selectbox("选择文件", files, format_func=lambda p: p.name if p else "")
        if st.button("导入选中文件", type="primary", disabled=not bool(files)):
            try:
                if kind == "素材表":
                    import_id = import_material_file(selected, selected.name)
                elif kind == "调控表":
                    import_id = import_control_file(selected, selected.name)
                else:
                    import_id = import_order_file(selected, selected.name)
                st.success(f"导入成功，批次 #{import_id}")
                st.rerun()
            except Exception as exc:
                st.error(f"导入失败：{exc}")

    with col2:
        st.markdown("**上传导入**")
        uploaded = st.file_uploader("上传 Excel/CSV", type=["xlsx", "csv"])
        upload_kind = st.radio("上传文件类型", ["素材表", "调控表", "订单/退款表"], horizontal=True, key="upload_kind")
        if st.button("导入上传文件", disabled=uploaded is None):
            try:
                if upload_kind == "素材表":
                    import_id = import_material_file(uploaded, uploaded.name)
                elif upload_kind == "调控表":
                    import_id = import_control_file(uploaded, uploaded.name)
                else:
                    import_id = import_order_file(uploaded, uploaded.name)
                st.success(f"导入成功，批次 #{import_id}")
                st.rerun()
            except Exception as exc:
                st.error(f"导入失败：{exc}")

    imports = read_table("select * from imports order by imported_at desc, id desc limit 20")
    st.markdown("**最近导入**")
    st.dataframe(imports, use_container_width=True, hide_index=True)

    st.markdown("**经营测算配置**")
    orders = latest_orders()
    if orders.empty:
        st.info("请先导入订单/退款表。经营看板以订单表起止日期为准。")
        return

    source = profit_ad_spend_source(orders)
    order_start = source["order_start"]
    order_end = source["order_end"]
    material_start = source["material_start"]
    material_end = source["material_end"]
    order_range_text = f"{order_start.date()} 至 {order_end.date()}" if order_start is not None and order_end is not None else "无法识别"
    material_range_text = f"{material_start.date()} 至 {material_end.date()}" if material_start is not None and material_end is not None else "未导入或无法识别"
    c1, c2, c3 = st.columns(3)
    c1.metric("订单表日期", order_range_text)
    c2.metric("素材表日期", material_range_text)
    c3.metric("素材表消耗", f"{source['material_spend']:,.2f}")

    if source["matched"]:
        st.success("订单表日期与素材表日期匹配，经营看板会自动使用素材表消耗作为推广费用。")
    else:
        st.warning("订单表日期与素材表日期不匹配，或没有可用素材表。请在这里手动填写该订单周期对应的推广费用。")
        manual_fee = st.number_input(
            f"手动推广费用（对应订单周期：{order_range_text}）",
            value=float(source["manual_fee"]),
            min_value=0.0,
            step=100.0,
        )
        if st.button("保存经营测算推广费", type="primary"):
            set_setting("manual_ad_spend", manual_fee)
            st.success("已保存，经营看板会使用这个推广费用。")
            st.rerun()


def page_products() -> None:
    st.subheader("商品成本配置")
    products = product_df()
    product_labels = {
        "product_name": "商品名称",
        "sku": "SKU",
        "sale_price": "售价",
        "actual_price": "实收均价",
        "product_cost": "商品成本",
        "shipping_fee": "快递费/单",
        "freight_insurance": "运费险/单",
        "platform_rate": "平台扣点",
        "commission_rate": "佣金比例",
        "expected_refund_rate": "预计退款率",
        "target_roi": "目标ROI",
        "owner": "商品负责人",
        "is_default": "默认商品",
    }
    reverse_labels = {v: k for k, v in product_labels.items()}
    display_products = products.drop(columns=["id"], errors="ignore").rename(columns=product_labels)
    edited = st.data_editor(
        display_products,
        use_container_width=True,
        num_rows="dynamic",
        column_config={
            "平台扣点": st.column_config.NumberColumn("平台扣点", help="例如 5% 填 0.05", format="%.2f"),
            "佣金比例": st.column_config.NumberColumn("佣金比例", help="没有佣金填 0；10% 填 0.10", format="%.2f"),
            "预计退款率": st.column_config.NumberColumn("预计退款率", help="例如 12% 填 0.12", format="%.2f"),
            "默认商品": st.column_config.CheckboxColumn("默认商品"),
        },
    )
    if st.button("保存商品配置", type="primary"):
        edited = edited.rename(columns=reverse_labels)
        with connect() as conn:
            conn.execute("delete from products")
            for _, row in edited.iterrows():
                if not str(row.get("product_name", "")).strip():
                    continue
                conn.execute(
                    """
                    insert into products (
                        product_name, sku, sale_price, actual_price, product_cost, shipping_fee,
                        freight_insurance, platform_rate, commission_rate, expected_refund_rate,
                        target_roi, owner, is_default
                    ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        row.get("product_name"),
                        row.get("sku", ""),
                        parse_number(row.get("sale_price")) or 0,
                        parse_number(row.get("actual_price")) or 0,
                        parse_number(row.get("product_cost")) or 0,
                        parse_number(row.get("shipping_fee")) or 0,
                        parse_number(row.get("freight_insurance")) or 0,
                        parse_number(row.get("platform_rate")) or 0,
                        parse_number(row.get("commission_rate")) or 0,
                        parse_number(row.get("expected_refund_rate")) or 0,
                        parse_number(row.get("target_roi")) or 4,
                        row.get("owner", "老板/运营"),
                        int(row.get("is_default") or 0),
                    ),
                )
        st.success("已保存")
        st.rerun()

    st.markdown("**保本 ROI 参考**")
    rows = []
    for _, row in product_df().iterrows():
        item = row.to_dict()
        rows.append(
            {
                "商品": item["product_name"],
                "单单毛利估算": round(product_profit_unit(item), 2),
                "风险保本ROI": round(breakeven_roi(item), 2),
                "目标ROI": item["target_roi"],
            }
        )
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


def page_dashboard() -> None:
    st.subheader("经营看板")
    orders = latest_orders()
    df = latest_materials()

    if orders.empty:
        st.warning("请先在“数据导入”里导入订单/退款表。经营看板以订单表起止日期为准。")
        return

    source = profit_ad_spend_source(orders)
    order_start = source["order_start"]
    order_end = source["order_end"]
    if order_start is None or order_end is None:
        st.warning("订单表已导入，但支付时间无法识别，暂不能计算经营利润。")
        return

    st.markdown("**订单周期利润结果**")
    c1, c2, c3 = st.columns(3)
    c1.metric("订单表起止日期", f"{order_start.date()} 至 {order_end.date()}")
    c2.metric("推广费用来源", source["source"])
    c3.metric("推广费用", f"{source['ad_spend']:,.2f}")

    if source["matched"]:
        st.success("订单表日期与素材表日期匹配，已自动使用素材表消耗计算利润。")
    else:
        material_start = source["material_start"]
        material_end = source["material_end"]
        material_text = (
            f"{material_start.date()} 至 {material_end.date()}"
            if material_start is not None and material_end is not None
            else "未导入或无法识别"
        )
        st.warning(
            f"订单表日期与素材表日期不匹配。订单表：{order_start.date()} 至 {order_end.date()}；"
            f"素材表：{material_text}。请在“数据导入 > 经营测算配置”里保存该订单周期对应的推广费用。"
        )
        if not source["ready"]:
            st.stop()

    model = order_profit_model(orders, float(source["ad_spend"]), order_start, order_end)
    render_profit_model(model)

    if not df.empty:
        st.markdown("**素材表参考数据**")
        total_spend = df["spend"].fillna(0).sum()
        total_net = df["net_revenue"].fillna(0).sum()
        net_roi = total_net / total_spend if total_spend else 0
        total_orders = df["net_orders"].fillna(0).sum()
        material_refund = (df["refund_rate"].fillna(0) * df["net_orders"].fillna(0)).sum() / total_orders if total_orders else 0
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("素材表消耗", f"{total_spend:,.2f}")
        c2.metric("素材表净成交", f"{total_net:,.2f}")
        c3.metric("素材表净ROI", f"{net_roi:.2f}")
        c4.metric("素材表净订单", f"{total_orders:,.0f}")
        st.caption(f"素材表 1小时退款率参考：{material_refund:.1%}。这不是最终退货率，只用于素材风险预警。")

        by_layer = df.groupby("layer", dropna=False).agg(素材数=("material_id", "count"), 消耗=("spend", "sum"), 净成交=("net_revenue", "sum"), 订单=("net_orders", "sum"), 估算利润=("estimated_profit", "sum")).reset_index()
        by_layer["净ROI"] = by_layer["净成交"] / by_layer["消耗"].replace(0, pd.NA)
        st.markdown("**素材分层汇总**")
        st.dataframe(by_layer, width="stretch", hide_index=True)


def page_materials() -> None:
    st.subheader("素材分析看板")
    df = latest_materials()
    if df.empty:
        st.info("先导入一份素材表。")
        return
    layers = ["全部"] + sorted(df["layer"].dropna().unique().tolist())
    layer = st.selectbox("分层筛选", layers)
    view = df if layer == "全部" else df[df["layer"] == layer]
    columns = ["material_name", "material_id", "layer", "advice", "task_type", "owner", "spend", "net_roi", "net_revenue", "net_orders", "refund_rate", "ctr", "cvr", "estimated_profit"]
    st.dataframe(view[columns], use_container_width=True, hide_index=True)

    st.markdown("**生成任务**")
    limit = st.slider("从当前筛选结果生成前 N 条任务", 1, 30, 10)
    if st.button("生成 SMART 任务", type="primary"):
        count = create_tasks_from_materials(view.head(limit))
        st.success(f"已生成 {count} 条任务。样本不足/观察类不会生成执行任务。")
        st.rerun()


def page_tasks() -> None:
    st.subheader("今日任务看板")
    st.markdown(
        """
        <style>
        .task-card {border-left: 6px solid #999; padding: 10px 12px; margin: 8px 0 10px 0; background: #fafafa; border-radius: 6px;}
        .task追投 {border-color: #16a34a; background: #f0fdf4;}
        .task停止追投 {border-color: #dc2626; background: #fef2f2;}
        .task重剪 {border-color: #2563eb; background: #eff6ff;}
        .task素材池处理 {border-color: #9333ea; background: #faf5ff;}
        .task预算调整 {border-color: #ca8a04; background: #fefce8;}
        .badge {display:inline-block; padding:2px 8px; border-radius: 999px; font-size:12px; margin-right:6px; color:#111827; background:#e5e7eb;}
        .badge-wait {background:#fee2e2; color:#991b1b;}
        .badge-doing {background:#dbeafe; color:#1e40af;}
        .badge-done {background:#dcfce7; color:#166534;}
        .badge-review {background:#fef3c7; color:#92400e;}
        .task-title {font-weight:700; font-size:16px; margin-bottom:6px;}
        .task-meta {color:#4b5563; font-size:13px;}
        </style>
        """,
        unsafe_allow_html=True,
    )
    tasks = read_table("select * from tasks order by created_at desc")
    if tasks.empty:
        st.info("还没有任务。可以在素材分析看板里生成。")
        return

    status_counts = tasks["status"].value_counts().to_dict()
    cols = st.columns(6)
    for idx, status in enumerate(["待执行", "进行中", "已完成", "待验证", "逾期", "已验证有效"]):
        cols[idx].metric(status, status_counts.get(status, 0))

    status_class = {
        "待执行": "badge-wait",
        "进行中": "badge-doing",
        "已完成": "badge-done",
        "待验证": "badge-review",
        "逾期": "badge-wait",
        "已验证有效": "badge-done",
        "无效": "badge-wait",
    }
    for _, task in tasks.iterrows():
        material_id = str(task["material_id"] or "")
        short_id = material_id[-6:] if len(material_id) > 6 else material_id
        due_text = str(task["due_at"]).replace("T", " ")
        title = f"#{task['id']} {task['task_type']}｜{task['owner']}｜截止 {due_text}｜素材尾号 {short_id}"
        css_type = f"task{task['task_type']}"
        badge = status_class.get(task["status"], "")
        st.markdown(
            f"""
            <div class="task-card {css_type}">
              <div class="task-title">
                <span class="badge {badge}">{task['status']}</span>
                <span class="badge">{task['task_type']}</span>
                {title}
              </div>
              <div class="task-meta">责任人：{task['owner']} ｜ 截止：{due_text} ｜ 素材ID：{task['material_id']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        with st.expander("查看任务详情 / 更新状态"):
            st.markdown(f"**任务重点：** {task['action']}")
            st.markdown(f"**SMART目标：** {task['smart_goal']}")
            st.markdown(f"**视频标题：** {task['material_name']}")
            if task["review_result"]:
                st.info(task["review_result"])
            status = st.selectbox("状态", ["待执行", "进行中", "已完成", "待验证", "逾期", "已验证有效", "无效"], index=["待执行", "进行中", "已完成", "待验证", "逾期", "已验证有效", "无效"].index(task["status"]) if task["status"] in ["待执行", "进行中", "已完成", "待验证", "逾期", "已验证有效", "无效"] else 0, key=f"s{task['id']}")
            note = st.text_area("完成备注", task["note"], key=f"n{task['id']}")
            evidence = st.text_input("完成凭证/文件名", task["evidence"], key=f"e{task['id']}")
            if st.button("保存任务", key=f"b{task['id']}"):
                update_task(int(task["id"]), status, note, evidence)
                st.success("已保存")
                st.rerun()


def page_wechat() -> None:
    st.subheader("微信提醒文案")
    tasks = read_table("select * from tasks where status in ('待执行','进行中','逾期') order by due_at asc")
    if tasks.empty:
        st.info("当前没有待提醒任务。")
        return
    owner = st.selectbox("按负责人筛选", ["全部"] + sorted(tasks["owner"].dropna().unique().tolist()))
    view = tasks if owner == "全部" else tasks[tasks["owner"] == owner]
    lines = [f"今日抖音全域任务提醒（{date.today()}）"]
    for _, task in view.iterrows():
        lines.append(f"- [{task['task_type']}] {task['owner']}｜{task['due_at']}｜{task['smart_goal']}｜{task['action']}")
    text = "\n".join(lines)
    st.text_area("复制下面文案发微信", text, height=320)


def page_review() -> None:
    st.subheader("次日效果复验")
    st.caption("先导入最新素材表，再点击复验。系统会用最新数据判断已完成/待验证任务。")
    if st.button("执行复验", type="primary"):
        count = run_review()
        st.success(f"已复验 {count} 条任务。")
        st.rerun()
    tasks = read_table("select id, task_date, task_type, owner, material_id, material_name, status, smart_goal, review_result from tasks where status in ('待验证','已完成') order by updated_at desc")
    st.dataframe(tasks, use_container_width=True, hide_index=True)


def main() -> None:
    st.set_page_config(page_title="抖音全域推广智能复盘看板", layout="wide")
    init_db()
    st.title("抖音全域推广智能复盘与素材执行看板")
    st.caption("V0.1 日用版：Excel 导入、商品配置、素材分层、任务闭环、微信提醒、次日复验")
    page = st.sidebar.radio("功能", ["数据导入", "商品配置", "经营看板", "素材分析", "任务看板", "微信提醒", "效果复验"])
    if page == "数据导入":
        page_import()
    elif page == "商品配置":
        page_products()
    elif page == "经营看板":
        page_dashboard()
    elif page == "素材分析":
        page_materials()
    elif page == "任务看板":
        page_tasks()
    elif page == "微信提醒":
        page_wechat()
    else:
        page_review()


if __name__ == "__main__":
    main()
