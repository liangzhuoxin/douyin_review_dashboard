from __future__ import annotations

import sqlite3
import re
import html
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
                row_count integer default 0,
                batch_id integer
            );

            create table if not exists analysis_batches (
                id integer primary key autoincrement,
                batch_name text not null,
                created_at text not null,
                material_import_id integer,
                control_import_id integer,
                order_import_id integer,
                note text default ''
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
        import_columns = {row["name"] for row in conn.execute("pragma table_info(imports)").fetchall()}
        if "batch_id" not in import_columns:
            conn.execute("alter table imports add column batch_id integer")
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
        orphan_imports = conn.execute(
            "select id, kind, source_name, imported_at from imports where batch_id is null order by id asc"
        ).fetchall()
        for item in orphan_imports:
            cur = conn.execute(
                "insert into analysis_batches(batch_name, created_at, note) values (?, ?, ?)",
                (f"历史导入 #{item['id']}｜{item['source_name']}", item["imported_at"], "由旧版单文件导入自动补齐"),
            )
            batch_id = int(cur.lastrowid)
            column = {
                "material": "material_import_id",
                "control": "control_import_id",
                "order": "order_import_id",
            }.get(item["kind"])
            if column:
                conn.execute(f"update analysis_batches set {column}=? where id=?", (int(item["id"]), batch_id))
            conn.execute("update imports set batch_id=? where id=?", (batch_id, int(item["id"])))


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


def inject_global_style() -> None:
    st.markdown(
        """
        <style>
        :root {
            --ink: #152033;
            --muted: #667085;
            --panel: #ffffff;
            --panel-soft: #f6f8fb;
            --line: #dfe5ee;
            --navy: #111827;
            --teal: #0f766e;
            --gold: #b7791f;
            --rose: #be123c;
            --blue: #2563eb;
        }
        [data-testid="stMetric"] {
            min-height: 96px;
        }
        [data-testid="stMetricLabel"] p {
            white-space: normal !important;
            overflow: visible !important;
            text-overflow: clip !important;
            line-height: 1.2;
        }
        [data-testid="stMetricValue"] {
            white-space: normal !important;
            overflow: visible !important;
            text-overflow: clip !important;
            line-height: 1.05;
        }
        [data-testid="stMetricValue"] div {
            white-space: normal !important;
            overflow: visible !important;
            text-overflow: clip !important;
            line-height: 1.05;
            font-size: clamp(1.35rem, 2.2vw, 2.25rem);
        }
        .boss-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(min(100%, 190px), 1fr));
            gap: 12px;
            margin: 10px 0 16px;
        }
        .boss-card {
            border: 1px solid rgba(255,255,255,.12);
            background:
                linear-gradient(135deg, rgba(17,24,39,.98), rgba(21,32,51,.94)),
                radial-gradient(circle at top right, rgba(20,184,166,.16), transparent 42%);
            color: #f8fafc;
            border-radius: 8px;
            padding: 16px 16px 14px;
            box-shadow: 0 14px 34px rgba(15, 23, 42, .14);
            min-height: 124px;
        }
        .boss-card .label {
            color: #b6c2d2;
            font-size: 13px;
            margin-bottom: 8px;
        }
        .boss-card .value {
            font-size: 28px;
            line-height: 1.05;
            font-weight: 760;
            overflow-wrap: anywhere;
        }
        .boss-card .hint {
            color: #d7dee8;
            margin-top: 10px;
            font-size: 12px;
        }
        .accent-teal { border-top: 3px solid #14b8a6; }
        .accent-gold { border-top: 3px solid #f59e0b; }
        .accent-rose { border-top: 3px solid #fb7185; }
        .accent-blue { border-top: 3px solid #60a5fa; }
        .ops-band {
            border: 1px solid var(--line);
            background: linear-gradient(135deg, #ffffff, #f7fafc);
            border-radius: 8px;
            padding: 14px 16px;
            margin: 12px 0;
        }
        .ops-title {
            font-weight: 760;
            color: var(--ink);
            margin-bottom: 8px;
        }
        .ops-note {
            color: var(--muted);
            font-size: 13px;
            line-height: 1.55;
        }
        .period-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(min(100%, 220px), 1fr));
            gap: 12px;
            margin: 8px 0 12px;
        }
        .period-card {
            border: 1px solid var(--line);
            border-radius: 8px;
            padding: 12px 14px;
            background: #fff;
        }
        .period-card .label { color: var(--muted); font-size: 13px; margin-bottom: 6px; }
        .period-card .value { color: var(--ink); font-size: 20px; font-weight: 720; overflow-wrap: anywhere; }
        .owner-block {
            border: 1px solid var(--line);
            border-radius: 8px;
            padding: 14px;
            background: #fff;
            margin: 12px 0;
        }
        .owner-head {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            border-bottom: 1px solid #eef2f7;
            padding-bottom: 10px;
            margin-bottom: 10px;
        }
        .owner-name { font-size: 18px; font-weight: 760; color: var(--ink); }
        .owner-count { color: var(--muted); font-size: 13px; }
        .task-card {
            border: 1px solid #e5e7eb;
            border-left: 5px solid #64748b;
            padding: 10px 12px;
            margin: 8px 0;
            background: #fbfcfe;
            border-radius: 8px;
        }
        .task追投 {border-left-color: #16a34a;}
        .task停止追投 {border-left-color: #dc2626;}
        .task重剪 {border-left-color: #2563eb;}
        .task素材池处理 {border-left-color: #9333ea;}
        .task预算调整 {border-left-color: #ca8a04;}
        .badge {display:inline-block; padding:2px 8px; border-radius: 999px; font-size:12px; margin-right:6px; color:#111827; background:#e5e7eb;}
        .badge-wait {background:#fee2e2; color:#991b1b;}
        .badge-doing {background:#dbeafe; color:#1e40af;}
        .badge-done {background:#dcfce7; color:#166534;}
        .badge-review {background:#fef3c7; color:#92400e;}
        .task-title {font-weight:720; font-size:15px; margin-bottom:6px; overflow-wrap:anywhere;}
        .task-meta {color:#4b5563; font-size:13px; overflow-wrap:anywhere;}
        .wechat-preview {
            border: 1px solid var(--line);
            border-radius: 8px;
            padding: 14px;
            background: #f8fafc;
            white-space: pre-wrap;
            font-family: ui-monospace, SFMono-Regular, Consolas, "Liberation Mono", monospace;
            font-size: 13px;
            line-height: 1.55;
        }
        @media (max-width: 900px) {
            .boss-grid, .period-grid {
                grid-template-columns: 1fr;
            }
            .boss-card .value {
                font-size: 24px;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def fmt_money(value: Any) -> str:
    return f"¥{float(value or 0):,.0f}"


def fmt_number(value: Any, digits: int = 0) -> str:
    return f"{float(value or 0):,.{digits}f}"


def fmt_pct(value: Any) -> str:
    return f"{float(value or 0):.1%}"


def safe_text(value: Any) -> str:
    return html.escape(str(value or ""))


def render_period_cards(items: list[tuple[str, str, str]]) -> None:
    cards = []
    for label, value, hint in items:
        cards.append(
            f"<div class='period-card'>"
            f"<div class='label'>{safe_text(label)}</div>"
            f"<div class='value'>{safe_text(value)}</div>"
            f"<div class='ops-note'>{safe_text(hint)}</div>"
            f"</div>"
        )
    st.markdown(f"<div class='period-grid'>{''.join(cards)}</div>", unsafe_allow_html=True)


def render_boss_cards(items: list[dict[str, str]]) -> None:
    cards = []
    for item in items:
        accent = item.get("accent", "accent-blue")
        cards.append(
            f"<div class='boss-card {accent}'>"
            f"<div class='label'>{safe_text(item.get('label'))}</div>"
            f"<div class='value'>{safe_text(item.get('value'))}</div>"
            f"<div class='hint'>{safe_text(item.get('hint'))}</div>"
            f"</div>"
        )
    st.markdown(f"<div class='boss-grid'>{''.join(cards)}</div>", unsafe_allow_html=True)


def create_analysis_batch(batch_name: str, note: str = "") -> int:
    now = datetime.now().isoformat(timespec="seconds")
    name = batch_name.strip() or f"分析批次 {now}"
    with connect() as conn:
        cur = conn.execute(
            "insert into analysis_batches(batch_name, created_at, note) values (?, ?, ?)",
            (name, now, note.strip()),
        )
        return int(cur.lastrowid)


def latest_analysis_batch() -> dict[str, Any] | None:
    df = read_table("select * from analysis_batches order by created_at desc, id desc limit 1")
    if df.empty:
        return None
    return df.iloc[0].to_dict()


def analysis_batches(limit: int = 20) -> pd.DataFrame:
    return read_table(
        """
        select
            b.id as batch_id,
            b.batch_name,
            b.created_at,
            mi.source_name as material_file,
            mi.row_count as material_rows,
            ci.source_name as control_file,
            ci.row_count as control_rows,
            oi.source_name as order_file,
            oi.row_count as order_rows,
            b.note
        from analysis_batches b
        left join imports mi on mi.id = b.material_import_id
        left join imports ci on ci.id = b.control_import_id
        left join imports oi on oi.id = b.order_import_id
        order by b.created_at desc, b.id desc
        limit ?
        """,
        (limit,),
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


def import_material_file(path_or_file: Any, source_name: str, batch_id: int | None = None) -> int:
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
            "insert into imports(kind, source_name, imported_at, row_count, batch_id) values (?, ?, ?, ?, ?)",
            ("material", source_name, imported_at, len(df), batch_id),
        )
        import_id = int(cur.lastrowid)
        if batch_id is not None:
            conn.execute("update analysis_batches set material_import_id=? where id=?", (import_id, batch_id))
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


def import_control_file(path_or_file: Any, source_name: str, batch_id: int | None = None) -> int:
    raw = read_excel_or_csv(path_or_file)
    df = normalize(raw, CONTROL_ALIASES)
    for col in control_number_cols():
        df[col] = df[col].map(parse_number)
    df = df[df["control_id"].notna()]
    imported_at = datetime.now().isoformat(timespec="seconds")
    with connect() as conn:
        cur = conn.execute(
            "insert into imports(kind, source_name, imported_at, row_count, batch_id) values (?, ?, ?, ?, ?)",
            ("control", source_name, imported_at, len(df), batch_id),
        )
        import_id = int(cur.lastrowid)
        if batch_id is not None:
            conn.execute("update analysis_batches set control_import_id=? where id=?", (import_id, batch_id))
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


def import_order_file(path_or_file: Any, source_name: str, batch_id: int | None = None) -> int:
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
            "insert into imports(kind, source_name, imported_at, row_count, batch_id) values (?, ?, ?, ?, ?)",
            ("order", source_name, imported_at, len(df), batch_id),
        )
        import_id = int(cur.lastrowid)
        if batch_id is not None:
            conn.execute("update analysis_batches set order_import_id=? where id=?", (import_id, batch_id))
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
    df = read_table(
        """
        select i.id
        from imports i
        left join analysis_batches b on b.id = i.batch_id
        where i.kind='material'
        order by coalesce(b.created_at, i.imported_at) desc, i.id desc
        limit 1
        """
    )
    return None if df.empty else int(df.iloc[0]["id"])


def latest_materials() -> pd.DataFrame:
    import_id = latest_material_import_id()
    if import_id is None:
        return pd.DataFrame()
    return read_table("select * from material_rows where import_id=? order by spend desc", (import_id,))


def latest_material_import() -> dict[str, Any] | None:
    df = read_table(
        """
        select i.*, b.batch_name
        from imports i
        left join analysis_batches b on b.id = i.batch_id
        where i.kind='material'
        order by coalesce(b.created_at, i.imported_at) desc, i.id desc
        limit 1
        """
    )
    if df.empty:
        return None
    return df.iloc[0].to_dict()


def latest_controls() -> pd.DataFrame:
    df = read_table(
        """
        select i.id
        from imports i
        left join analysis_batches b on b.id = i.batch_id
        where i.kind='control'
        order by coalesce(b.created_at, i.imported_at) desc, i.id desc
        limit 1
        """
    )
    if df.empty:
        return pd.DataFrame()
    return read_table("select * from control_rows where import_id=? order by spend desc", (int(df.iloc[0]["id"]),))


def all_materials() -> pd.DataFrame:
    return read_table(
        """
        select m.*, i.batch_id, b.batch_name
        from material_rows m
        left join imports i on i.id = m.import_id
        left join analysis_batches b on b.id = i.batch_id
        order by m.imported_at desc, m.spend desc
        """
    )


def material_history_summary(history: pd.DataFrame) -> pd.DataFrame:
    if history.empty:
        return pd.DataFrame()
    grouped = history.groupby("material_id", dropna=False).agg(
        material_name=("material_name", "last"),
        appearances=("import_id", "nunique"),
        first_seen=("imported_at", "min"),
        last_seen=("imported_at", "max"),
        total_spend=("spend", "sum"),
        total_net_revenue=("net_revenue", "sum"),
        total_orders=("net_orders", "sum"),
        best_net_roi=("net_roi", "max"),
        avg_refund_rate=("refund_rate", "mean"),
        latest_layer=("layer", "last"),
        latest_advice=("advice", "last"),
        latest_task_type=("task_type", "last"),
    ).reset_index()
    grouped["history_net_roi"] = grouped["total_net_revenue"] / grouped["total_spend"].replace(0, pd.NA)
    return grouped.sort_values(["total_spend", "total_net_revenue"], ascending=False)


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
        st.markdown("**老板核心经营指标**")
        caption = (
            f"测算周期：{model['period_start'].date()} 至 {model['period_end'].date()}；"
            f"订单数据周期：{model['order_min'].date()} 至 {model['order_max'].date()}。"
        )
        if uses_estimation:
            caption += "存在状态未确定订单，系统按已确定订单的未成交率做预估。"
        else:
            caption += "订单状态已确定，系统按实际订单数据计算，不做成熟期预估。"
        st.caption(caption)
        sales_label = "预估最终销售额" if uses_estimation else "实际成交销售额"
        profit_label = "预估真实利润" if uses_estimation else "实际真实利润"
        real_roi = model["estimated_sales"] / model["ad_spend"] if model["ad_spend"] else 0
        profit_margin = model["profit"] / model["estimated_sales"] if model["estimated_sales"] else 0
        cost_total = model["shipping_cost"] + model["insurance_cost"] + model["platform_fee"] + model["product_cost"] + model["ad_spend"]
        render_boss_cards(
            [
                {
                    "label": profit_label,
                    "value": fmt_money(model["profit"]),
                    "hint": f"利润率 {fmt_pct(profit_margin)}",
                    "accent": "accent-teal" if model["profit"] >= 0 else "accent-rose",
                },
                {
                    "label": sales_label,
                    "value": fmt_money(model["estimated_sales"]),
                    "hint": f"成交件数 {fmt_number(model['confirmed_kept_qty'], 0)}",
                    "accent": "accent-blue",
                },
                {
                    "label": "真实投产 ROI",
                    "value": f"{real_roi:.2f}",
                    "hint": f"推广费 {fmt_money(model['ad_spend'])}",
                    "accent": "accent-gold",
                },
                {
                    "label": "售后风险",
                    "value": fmt_pct(model["refund_rate"]),
                    "hint": f"退款/退货 {fmt_number(model['actual_refund_qty'], 0)} 件",
                    "accent": "accent-rose" if model["refund_rate"] >= 0.15 else "accent-teal",
                },
                {
                    "label": "总成本",
                    "value": fmt_money(cost_total),
                    "hint": "商品、平台、物流、推广合计",
                    "accent": "accent-blue",
                },
            ]
        )

        st.markdown("**订单结构**")
        q1, q2, q3, q4, q5 = st.columns(5)
        q1.metric("支付件数", f"{model['paid_qty']:,.0f}")
        q2.metric("已发出", f"{model['shipped_qty']:,.0f}", help="只要发货，就计快递费和运费险。")
        q3.metric("确认成交", f"{model['confirmed_kept_qty']:,.0f}")
        if uses_estimation:
            q4.metric("未确定", f"{model['uncertain_qty']:,.0f}")
            q5.metric("预估成交", f"{model['estimated_uncertain_kept_qty']:,.0f}")
            st.markdown(
                f"<div class='ops-band'><div class='ops-title'>预估说明</div>"
                f"<div class='ops-note'>已确定订单未成交率：{model['loss_rate']:.1%}，仅用于预估状态未确定订单。"
                f"周期内已识别退款/退货 {model['actual_refund_qty']:.0f} 件，关闭未发货 {model['closed_cancel_qty']:.0f} 件。</div></div>",
                unsafe_allow_html=True,
            )
        else:
            q4.metric("退款/退货", f"{model['actual_refund_qty']:,.0f}")
            q5.metric("关闭未发货", f"{model['closed_cancel_qty']:,.0f}")
            st.markdown(
                f"<div class='ops-band'><div class='ops-title'>计算口径</div>"
                f"<div class='ops-note'>周期内已识别退款/退货 {model['actual_refund_qty']:.0f} 件，关闭未发货 {model['closed_cancel_qty']:.0f} 件；"
                f"没有状态未确定订单，因此不启用成熟期或近10天预估。</div></div>",
                unsafe_allow_html=True,
            )

        with st.expander("查看成本拆解"):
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
    st.caption("按本次目的上传数据：只算盈亏可以只上传订单表；做素材复盘建议上传素材表和调控表；订单表不上传时沿用最近一次。")

    latest_order_import = read_table("select * from imports where kind='order' order by imported_at desc, id desc limit 1")
    if latest_order_import.empty:
        st.info("还没有订单表。可以先导入订单表；后续分析批次不必每次都导入。")
    else:
        latest_order = latest_order_import.iloc[0]
        st.info(f"当前经营看板默认沿用订单表：{latest_order['source_name']}（导入 #{int(latest_order['id'])}）。")

    default_batch_name = f"分析批次 {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    batch_name = st.text_input("本次分析名称", default_batch_name)
    batch_note = st.text_input("备注", "")

    st.markdown("**本次上传**")
    uploaded_material = st.file_uploader("素材表（做素材复盘时上传）", type=["xlsx", "csv"], key="upload_material")
    uploaded_control = st.file_uploader("调控表（做投放调控复盘时上传）", type=["xlsx", "csv"], key="upload_control")
    uploaded_order = st.file_uploader("订单/退款表（计算盈亏时上传，可单独上传）", type=["xlsx", "csv"], key="upload_order")
    has_any_upload = any([uploaded_material is not None, uploaded_control is not None, uploaded_order is not None])
    if st.button("创建分析批次并导入上传文件", type="primary", disabled=not has_any_upload):
        try:
            batch_id = create_analysis_batch(batch_name, batch_note)
            material_id = import_material_file(uploaded_material, uploaded_material.name, batch_id) if uploaded_material is not None else None
            control_id = import_control_file(uploaded_control, uploaded_control.name, batch_id) if uploaded_control is not None else None
            order_id = import_order_file(uploaded_order, uploaded_order.name, batch_id) if uploaded_order is not None else None
            imported_parts = []
            if material_id:
                imported_parts.append(f"素材 #{material_id}")
            if control_id:
                imported_parts.append(f"调控 #{control_id}")
            if order_id:
                imported_parts.append(f"订单 #{order_id}")
            if not order_id:
                imported_parts.append("订单沿用最近一次导入")
            st.success(f"分析批次 #{batch_id} 已导入：" + "，".join(imported_parts))
            st.rerun()
        except Exception as exc:
            st.error(f"导入失败：{exc}")

    with st.expander("从本地目录导入（备用）"):
        data_dir = Path(st.text_input("数据目录", str(DEFAULT_DATA_DIR), key="batch_data_dir"))
        material_files: list[Path] = []
        control_files: list[Path] = []
        order_files: list[Path] = []
        if data_dir.exists():
            all_files = [p for p in data_dir.iterdir() if p.suffix.lower() in {".xlsx", ".csv"}]
            material_files = [
                p for p in all_files
                if p.suffix.lower() == ".xlsx" and ("素材" in p.name or ("全域数据" in p.name and "调控" not in p.name))
            ]
            control_files = [p for p in all_files if "调控" in p.name]
            order_files = [p for p in all_files if p.suffix.lower() == ".csv" or "订单" in p.name or "退款" in p.name]
            material_files = sorted(material_files, key=lambda p: p.stat().st_mtime, reverse=True)
            control_files = sorted(control_files, key=lambda p: p.stat().st_mtime, reverse=True)
            order_files = sorted(order_files, key=lambda p: p.stat().st_mtime, reverse=True)

        material_file = st.selectbox("素材表（可选）", [None] + material_files, format_func=lambda p: "本次不导入" if p is None else p.name)
        control_file = st.selectbox("调控表（可选）", [None] + control_files, format_func=lambda p: "本次不导入" if p is None else p.name)
        order_file = st.selectbox("订单/退款表（可选）", [None] + order_files, format_func=lambda p: "沿用最近订单表" if p is None else p.name)
        has_any_local = any([material_file is not None, control_file is not None, order_file is not None])
        if st.button("创建分析批次并导入本地文件", disabled=not has_any_local):
            try:
                batch_id = create_analysis_batch(batch_name, batch_note)
                material_id = import_material_file(material_file, material_file.name, batch_id) if material_file is not None else None
                control_id = import_control_file(control_file, control_file.name, batch_id) if control_file is not None else None
                order_id = import_order_file(order_file, order_file.name, batch_id) if order_file is not None else None
                imported_parts = []
                if material_id:
                    imported_parts.append(f"素材 #{material_id}")
                if control_id:
                    imported_parts.append(f"调控 #{control_id}")
                if order_id:
                    imported_parts.append(f"订单 #{order_id}")
                if not order_id:
                    imported_parts.append("订单沿用最近一次导入")
                st.success(f"分析批次 #{batch_id} 已导入：" + "，".join(imported_parts))
                st.rerun()
            except Exception as exc:
                st.error(f"导入失败：{exc}")

    with st.expander("查看最近分析批次"):
        batches = analysis_batches(20)
        st.dataframe(batches, use_container_width=True, hide_index=True)

    imports = read_table("select id, batch_id, kind, source_name, imported_at, row_count from imports order by imported_at desc, id desc limit 20")
    with st.expander("查看最近导入文件明细"):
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
    render_period_cards(
        [
            ("订单表日期", order_range_text, "经营看板盈亏周期"),
            ("素材表日期", material_range_text, "素材表用于匹配推广费用"),
            ("素材表消耗", fmt_money(source["material_spend"]), "当前可用素材消耗"),
        ]
    )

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

    st.markdown("**经营周期**")
    material_start = source["material_start"]
    material_end = source["material_end"]
    material_text = (
        f"{material_start.date()} 至 {material_end.date()}"
        if material_start is not None and material_end is not None
        else "未导入或无法识别"
    )
    render_period_cards(
        [
            ("订单表日期", f"{order_start.date()} 至 {order_end.date()}", "盈亏核算基准周期"),
            ("素材表日期", material_text, "用于匹配推广消耗和素材效果"),
            ("推广费用", fmt_money(source["ad_spend"]), source["source"]),
        ]
    )

    if source["matched"]:
        st.success("订单表日期与素材表日期匹配，已自动使用素材表消耗计算利润。")
    else:
        st.warning(
            f"订单表日期与素材表日期不匹配。订单表：{order_start.date()} 至 {order_end.date()}；"
            f"素材表：{material_text}。请在“数据导入 > 经营测算配置”里保存该订单周期对应的推广费用。"
        )
        if not source["ready"]:
            st.stop()

    model = order_profit_model(orders, float(source["ad_spend"]), order_start, order_end)
    render_profit_model(model)

    if not df.empty:
        st.markdown("**素材投放参考**")
        total_spend = df["spend"].fillna(0).sum()
        total_net = df["net_revenue"].fillna(0).sum()
        net_roi = total_net / total_spend if total_spend else 0
        total_orders = df["net_orders"].fillna(0).sum()
        material_refund = (df["refund_rate"].fillna(0) * df["net_orders"].fillna(0)).sum() / total_orders if total_orders else 0
        render_boss_cards(
            [
                {"label": "素材消耗", "value": fmt_money(total_spend), "hint": "当前素材表", "accent": "accent-blue"},
                {"label": "素材净成交", "value": fmt_money(total_net), "hint": f"净订单 {fmt_number(total_orders, 0)}", "accent": "accent-teal"},
                {"label": "素材净 ROI", "value": f"{net_roi:.2f}", "hint": "净成交 / 消耗", "accent": "accent-gold"},
                {"label": "1小时退款率", "value": fmt_pct(material_refund), "hint": "素材风险预警，不等于最终退货率", "accent": "accent-rose" if material_refund >= 0.12 else "accent-teal"},
            ]
        )
        st.caption(f"素材表 1小时退款率参考：{material_refund:.1%}。这不是最终退货率，只用于素材风险预警。")

        by_layer = df.groupby("layer", dropna=False).agg(素材数=("material_id", "count"), 消耗=("spend", "sum"), 净成交=("net_revenue", "sum"), 订单=("net_orders", "sum"), 估算利润=("estimated_profit", "sum")).reset_index()
        by_layer["净ROI"] = by_layer["净成交"] / by_layer["消耗"].replace(0, pd.NA)
        st.markdown("**素材分层汇总**")
        st.dataframe(by_layer, width="stretch", hide_index=True)


def page_materials() -> None:
    st.subheader("素材分析看板")
    df = latest_materials()
    history = all_materials()
    if df.empty:
        st.info("先导入一份素材表。")
        return
    latest_import = latest_material_import() or {}
    if latest_import:
        st.caption(
            f"当前分析批次：{latest_import.get('batch_name') or '未命名批次'}；"
            f"素材表：{latest_import.get('source_name')}。历史导入会作为素材判断的参考样本。"
        )

    history_summary = material_history_summary(history)
    if not history_summary.empty:
        h1, h2, h3, h4 = st.columns(4)
        h1.metric("历史素材样本", f"{history_summary['material_id'].nunique():,.0f}")
        h2.metric("历史导入次数", f"{history['import_id'].nunique():,.0f}")
        h3.metric("历史总消耗", f"{history['spend'].fillna(0).sum():,.2f}")
        total_spend = history["spend"].fillna(0).sum()
        total_net = history["net_revenue"].fillna(0).sum()
        h4.metric("历史整体净ROI", f"{(total_net / total_spend if total_spend else 0):.2f}")

        enrich_cols = [
            "material_id",
            "appearances",
            "total_spend",
            "history_net_roi",
            "best_net_roi",
            "avg_refund_rate",
            "first_seen",
            "last_seen",
        ]
        df = df.merge(history_summary[enrich_cols], on="material_id", how="left")

    layers = ["全部"] + sorted(df["layer"].dropna().unique().tolist())
    layer = st.selectbox("分层筛选", layers)
    view = df if layer == "全部" else df[df["layer"] == layer]
    current_columns = [
        "material_name", "material_id", "layer", "advice", "task_type", "owner",
        "spend", "net_roi", "net_revenue", "net_orders", "refund_rate", "ctr", "cvr",
        "estimated_profit", "appearances", "history_net_roi", "best_net_roi", "avg_refund_rate",
    ]
    current_columns = [col for col in current_columns if col in view.columns]
    tab_current, tab_history = st.tabs(["本次批次素材", "历史素材库"])
    with tab_current:
        st.dataframe(view[current_columns], use_container_width=True, hide_index=True)
    with tab_history:
        if history_summary.empty:
            st.info("暂无历史素材数据。")
        else:
            history_view = history_summary[
                [
                    "material_name", "material_id", "appearances", "first_seen", "last_seen",
                    "total_spend", "history_net_roi", "best_net_roi", "total_net_revenue",
                    "total_orders", "avg_refund_rate", "latest_layer", "latest_advice", "latest_task_type",
                ]
            ]
            st.dataframe(history_view, use_container_width=True, hide_index=True)

    st.markdown("**生成任务**")
    limit = st.slider("从当前筛选结果生成前 N 条任务", 1, 30, 10)
    if st.button("生成 SMART 任务", type="primary"):
        count = create_tasks_from_materials(view.head(limit))
        st.success(f"已生成 {count} 条任务。样本不足/观察类不会生成执行任务。")
        st.rerun()


def page_tasks() -> None:
    st.subheader("今日任务看板")
    tasks = read_table("select * from tasks order by created_at desc")
    if tasks.empty:
        st.info("还没有任务。可以在素材分析看板里生成。")
        return

    status_counts = tasks["status"].value_counts().to_dict()
    render_boss_cards(
        [
            {"label": "待执行", "value": str(status_counts.get("待执行", 0)), "hint": "需要今天推进", "accent": "accent-gold"},
            {"label": "进行中", "value": str(status_counts.get("进行中", 0)), "hint": "正在处理", "accent": "accent-blue"},
            {"label": "逾期", "value": str(status_counts.get("逾期", 0)), "hint": "优先催办", "accent": "accent-rose"},
            {"label": "待验证", "value": str(status_counts.get("待验证", 0)), "hint": "等效果复验", "accent": "accent-teal"},
        ]
    )

    status_class = {
        "待执行": "badge-wait",
        "进行中": "badge-doing",
        "已完成": "badge-done",
        "待验证": "badge-review",
        "逾期": "badge-wait",
        "已验证有效": "badge-done",
        "无效": "badge-wait",
    }
    for owner, owner_tasks in tasks.groupby("owner", dropna=False, sort=True):
        owner_name = str(owner or "未分配")
        open_count = int(owner_tasks["status"].isin(["待执行", "进行中", "逾期"]).sum())
        st.markdown(
            f"<div class='owner-block'><div class='owner-head'>"
            f"<div class='owner-name'>{safe_text(owner_name)}</div>"
            f"<div class='owner-count'>共 {len(owner_tasks)} 条，未完成 {open_count} 条</div>"
            f"</div></div>",
            unsafe_allow_html=True,
        )
        for _, task in owner_tasks.iterrows():
            material_id = str(task["material_id"] or "")
            short_id = material_id[-6:] if len(material_id) > 6 else material_id
            due_text = str(task["due_at"]).replace("T", " ")
            title = f"#{task['id']} {task['task_type']}｜截止 {due_text}｜素材尾号 {short_id}"
            css_type = f"task{task['task_type']}"
            badge = status_class.get(task["status"], "")
            st.markdown(
                f"<div class='task-card {css_type}'>"
                f"<div class='task-title'><span class='badge {badge}'>{safe_text(task['status'])}</span>"
                f"<span class='badge'>{safe_text(task['task_type'])}</span>{safe_text(title)}</div>"
                f"<div class='task-meta'>素材ID：{safe_text(task['material_id'])} ｜ {safe_text(task['material_name'])}</div>"
                f"</div>",
                unsafe_allow_html=True,
            )
            with st.expander(f"#{int(task['id'])} 查看任务详情 / 更新状态"):
                st.markdown(f"**任务重点：** {task['action']}")
                st.markdown(f"**SMART目标：** {task['smart_goal']}")
                st.markdown(f"**视频标题：** {task['material_name']}")
                if task["review_result"]:
                    st.info(task["review_result"])
                statuses = ["待执行", "进行中", "已完成", "待验证", "逾期", "已验证有效", "无效"]
                status = st.selectbox("状态", statuses, index=statuses.index(task["status"]) if task["status"] in statuses else 0, key=f"s{task['id']}")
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
    lines = [
        f"今日抖音全域任务提醒（{date.today()}）",
        f"未完成任务：{len(view)} 条",
        "",
    ]
    for owner_name, owner_tasks in view.groupby("owner", dropna=False, sort=True):
        owner_label = str(owner_name or "未分配")
        overdue = int((owner_tasks["status"] == "逾期").sum())
        doing = int((owner_tasks["status"] == "进行中").sum())
        wait = int((owner_tasks["status"] == "待执行").sum())
        lines.append(f"【{owner_label}】共 {len(owner_tasks)} 条｜待执行 {wait}｜进行中 {doing}｜逾期 {overdue}")
        for idx, (_, task) in enumerate(owner_tasks.iterrows(), start=1):
            due_text = str(task["due_at"]).replace("T", " ")
            material_id = str(task["material_id"] or "")
            short_id = material_id[-6:] if len(material_id) > 6 else material_id
            lines.append(f"{idx}. {task['task_type']}｜{task['status']}｜截止 {due_text}")
            lines.append(f"   目标：{task['smart_goal']}")
            lines.append(f"   动作：{task['action']}")
            lines.append(f"   素材：{short_id}｜{task['material_name']}")
        lines.append("")
    text = "\n".join(lines)
    st.markdown("**一目了然版**")
    st.markdown(f"<div class='wechat-preview'>{safe_text(text)}</div>", unsafe_allow_html=True)
    st.text_area("复制下面文案发微信", text, height=360)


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
    inject_global_style()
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
