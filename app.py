from __future__ import annotations

import sqlite3
import re
import html
import json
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

            create table if not exists realtime_snapshots (
                id integer primary key autoincrement,
                batch_id integer,
                snapshot_date text not null,
                screenshot_name text default '',
                screenshot_path text default '',
                input_time text not null,
                today_spend real default 0,
                current_roi real default 0,
                net_gmv real default 0,
                orders real default 0,
                refund_rate_realtime real default 0,
                budget_progress real default 0,
                boost_status_summary text default '',
                manual_notes text default ''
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


DEFAULT_RULE_PARAMETERS = [
    {"key": "customer_price", "parameter": "客单价", "value": 126.0, "unit": "元", "description": "当前男裤销售客单价"},
    {"key": "product_cost", "parameter": "商品成本", "value": 50.0, "unit": "元", "description": "单件成本"},
    {"key": "freight_insurance", "parameter": "运费险", "value": 3.0, "unit": "元/单", "description": "按已发货估算"},
    {"key": "shipping_fee", "parameter": "快递费", "value": 3.0, "unit": "元/单", "description": "按已发货估算"},
    {"key": "platform_rate", "parameter": "平台扣点", "value": 0.05, "unit": "%", "description": "平台扣点比例"},
    {"key": "recent_40d_ad_spend", "parameter": "近40天广告费", "value": 12119.0, "unit": "元", "description": "用户提供，用于判断真实利润安全垫"},
    {"key": "recent_40d_breakeven_roi", "parameter": "近40天最终保留收入ROI", "value": 4.12, "unit": "", "description": "用于判断真实利润安全垫"},
    {"key": "roi_watch_line", "parameter": "净ROI观察线", "value": 4.2, "unit": "", "description": "低于则谨慎"},
    {"key": "small_boost_line", "parameter": "小额追投启动线", "value": 4.6, "unit": "", "description": "素材追投/小额加预算启动线"},
    {"key": "stable_boost_line", "parameter": "稳健加预算线", "value": 5.0, "unit": "", "description": "全域可稳健小加"},
    {"key": "aggressive_scale_line", "parameter": "积极放量线", "value": 5.2, "unit": "", "description": "积极放量，不是自动放量"},
    {"key": "roi_368_profit_per_1000", "parameter": "3.68净ROI每1000净成交预估利润", "value": 90.0, "unit": "元", "description": "约80-100元，供粗略判断"},
    {"key": "final_refund_rate", "parameter": "最终退货退款率", "value": 0.329, "unit": "%", "description": "近40天裤子口径约33%"},
]


DEFAULT_CORE_RULES = [
    {"rule_id": "R01", "trigger_condition": "净ROI < 3.68", "execution_action": "不追投，不加预算", "purpose": "守住底线"},
    {"rule_id": "R02", "trigger_condition": "净ROI 3.68-4.2", "execution_action": "观察，不主动加钱", "purpose": "避免套利放量"},
    {"rule_id": "R03", "trigger_condition": "净ROI 4.2-4.6", "execution_action": "只看强素材追投，不加全域", "purpose": "控制新增预算风险"},
    {"rule_id": "R04", "trigger_condition": "净ROI >=4.6 且1小时退款率≤15%", "execution_action": "可小额追投或小加预算", "purpose": "启动追投"},
    {"rule_id": "R05", "trigger_condition": "追投ROI≥5且订单持续", "execution_action": "可二次追投100-150/4-6小时", "purpose": "延续强素材利润"},
    {"rule_id": "R06", "trigger_condition": "追投消耗80-100无单", "execution_action": "停止二次追投", "purpose": "止损"},
    {"rule_id": "R07", "trigger_condition": "全域ROI≥5且预算接近消耗完", "execution_action": "可小加全域100-150", "purpose": "稳健放量"},
    {"rule_id": "R08", "trigger_condition": "所有动作必须记录状态和结果", "execution_action": "录入05/06沉淀表", "purpose": "为周复盘积累数据"},
]


def inject_global_style() -> None:
    st.markdown(
        """
        <style>
        :root {
            --qc-bg: #f5f7fb;
            --qc-card: #ffffff;
            --qc-text: #1f2937;
            --qc-muted: #6b7280;
            --qc-line: #e5e7eb;
            --qc-blue: #2563eb;
            --qc-blue-50: #eff6ff;
            --qc-green: #16a34a;
            --qc-green-50: #ecfdf5;
            --qc-orange: #f97316;
            --qc-orange-50: #fff7ed;
            --qc-red: #ef4444;
            --qc-red-50: #fef2f2;
            --qc-purple: #7c3aed;
            --qc-purple-50: #f5f3ff;
            --qc-amber: #d97706;
            --qc-amber-50: #fffbeb;
            --qc-slate: #0f172a;
            --qc-shadow: 0 10px 30px rgba(15,23,42,.06);
            --qc-radius: 20px;
            --ink: #1f2937;
            --muted: #6b7280;
            --panel: #ffffff;
            --panel-soft: #f8fafc;
            --line: #e5e7eb;
            --navy: #0f172a;
            --teal: #16a34a;
            --gold: #f97316;
            --rose: #ef4444;
            --blue: #2563eb;
        }
        html, body, [data-testid="stAppViewContainer"] {
            background: var(--qc-bg);
            color: var(--qc-text);
            font-family: "HarmonyOS Sans SC", "MiSans", "PingFang SC", "Microsoft YaHei", sans-serif;
        }
        .main .block-container {
            padding-top: 22px;
            padding-bottom: 48px;
            max-width: none;
            padding-left: .1875rem;
            padding-right: .1875rem;
        }
        [data-testid="stSidebar"] {
            background: #ffffff;
            border-right: 1px solid var(--qc-line);
            box-shadow: 10px 0 28px rgba(15,23,42,.04);
            min-width: 300px;
            width: 300px;
        }
        [data-testid="stSidebar"] > div:first-child {
            padding: 24px 20px 28px;
        }
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
            margin: 0;
        }
        [data-testid="stSidebar"] [data-testid="stWidgetLabel"] {
            margin: 18px 0 14px;
        }
        [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
            color: #1f2937;
            font-size: 16px;
            font-weight: 500;
        }
        [data-testid="stSidebar"] [role="radiogroup"] {
            display: flex;
            flex-direction: column;
            gap: 14px;
            align-items: stretch;
        }
        [data-testid="stSidebar"] [role="radiogroup"] label {
            width: 100% !important;
            box-sizing: border-box;
            min-height: 44px;
            border-radius: 16px;
            padding: 0 18px;
            margin: 0;
            display: flex;
            align-items: center;
            justify-content: flex-start;
            color: #334155;
            font-size: 17px;
            font-weight: 500;
            transition: background .16s ease, color .16s ease, transform .16s ease;
        }
        [data-testid="stSidebar"] [role="radiogroup"] label:hover {
            background: #f1f5f9;
            transform: translateX(2px);
        }
        [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
            background: #0f172a;
            color: #fff !important;
            font-weight: 900;
            box-shadow: 0 12px 24px rgba(15,23,42,.14);
        }
        [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p,
        [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) span {
            color: #fff !important;
        }
        [data-testid="stSidebar"] [role="radiogroup"] label > div:first-child {
            display: none;
        }
        [data-testid="stSidebar"] [role="radiogroup"] label p {
            color: inherit;
            font-size: inherit;
            font-weight: inherit;
            line-height: 1;
            white-space: nowrap;
        }
        h1, h2, h3 {
            letter-spacing: 0;
            color: #0f172a;
        }
        .qc-shell-title {
            background: linear-gradient(135deg,#102042 0%, #1f3c88 100%);
            color: #fff;
            border-radius: 28px;
            padding: 24px 20px;
            margin: 0 0 24px;
            box-shadow: 0 18px 36px rgba(30,58,138,.18);
        }
        .qc-shell-title .brand-name {
            font-size: 22px;
            line-height: 1.1;
            font-weight: 950;
            margin-bottom: 12px;
            letter-spacing: 0;
        }
        .qc-shell-title .brand-desc {
            color: #e0e7ff;
            font-size: 14px;
            line-height: 1.65;
            font-weight: 500;
        }
        .page-head {
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            gap: 18px;
            margin-bottom: 20px;
        }
        .page-title h2 {
            margin: 0;
            font-size: 28px;
            font-weight: 900;
            color: #0f172a;
        }
        .page-title p {
            margin: 6px 0 0;
            color: var(--qc-muted);
            font-size: 14px;
            line-height: 1.6;
        }
        .page-time {
            font-size: 13px;
            color: var(--qc-muted);
            background: #fff;
            border: 1px solid var(--qc-line);
            padding: 10px 14px;
            border-radius: 14px;
            box-shadow: var(--qc-shadow);
            white-space: nowrap;
        }
        .prototype-hero {
            display: grid;
            grid-template-columns: 1.2fr 1fr;
            gap: 16px;
            margin: 8px 0 16px;
        }
        .hero-card {
            padding: 22px 24px;
            border-radius: 24px;
            color: #fff;
            min-height: 132px;
            overflow: hidden;
            box-shadow: var(--qc-shadow);
        }
        .hero-card.blue { background: linear-gradient(135deg,#2563eb,#0ea5e9); }
        .hero-card.green { background: linear-gradient(135deg,#16a34a,#22c55e); }
        .hero-card h3 { margin: 0; font-size: 15px; font-weight: 700; opacity: .96; }
        .hero-card .big { font-size: 22px; font-weight: 900; margin-top: 10px; line-height: 1.35; }
        .hero-card .profit { font-size: 42px; font-weight: 950; margin-top: 10px; letter-spacing: 0; }
        .hero-card .sub { margin-top: 8px; font-size: 13px; color: rgba(255,255,255,.86); line-height: 1.55; }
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
            margin: 12px 0 18px;
        }
        .boss-card {
            border: 1px solid var(--qc-line);
            background: #fff;
            color: var(--qc-text);
            border-radius: 20px;
            padding: 16px;
            box-shadow: var(--qc-shadow);
            min-height: 118px;
        }
        .boss-card .label {
            color: var(--qc-muted);
            font-size: 13px;
            margin-bottom: 8px;
        }
        .boss-card .value {
            font-size: 28px;
            line-height: 1.05;
            font-weight: 900;
            overflow-wrap: anywhere;
            color: #0f172a;
        }
        .boss-card .hint {
            color: var(--qc-muted);
            margin-top: 10px;
            font-size: 12px;
            line-height: 1.5;
        }
        .accent-teal { background: var(--qc-green-50); border-color: #bbf7d0; }
        .accent-gold { background: var(--qc-orange-50); border-color: #fed7aa; }
        .accent-rose { background: var(--qc-red-50); border-color: #fecaca; }
        .accent-blue { background: var(--qc-blue-50); border-color: #bfdbfe; }
        .ops-band {
            border: 1px solid var(--line);
            background: linear-gradient(135deg, #ffffff, #f7fafc);
            border-radius: 18px;
            padding: 16px 18px;
            margin: 12px 0;
            box-shadow: var(--qc-shadow);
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
            border-radius: 18px;
            padding: 14px 16px;
            background: #fff;
            box-shadow: var(--qc-shadow);
        }
        .period-card .label { color: var(--muted); font-size: 13px; margin-bottom: 6px; }
        .period-card .value { color: var(--ink); font-size: 20px; font-weight: 720; overflow-wrap: anywhere; }
        .owner-block {
            border: 1px solid var(--line);
            border-radius: 22px;
            padding: 18px;
            background: #fff;
            margin: 14px 0;
            box-shadow: var(--qc-shadow);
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
            padding: 16px 18px;
            margin: 10px 0;
            background: #fff;
            border-radius: 20px;
            box-shadow: var(--qc-shadow);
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
        .import-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(min(100%, 320px), 1fr));
            gap: 16px;
            margin: 14px 0;
        }
        .import-panel {
            border: 1px solid var(--qc-line);
            border-radius: 24px;
            background: #fff;
            padding: 18px;
            box-shadow: var(--qc-shadow);
        }
        .import-panel h3 {
            margin: 0 0 8px;
            font-size: 18px;
            font-weight: 900;
        }
        .import-panel p {
            margin: 0 0 12px;
            color: var(--qc-muted);
            font-size: 13px;
            line-height: 1.6;
        }
        .section-title {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin: 16px 0 12px;
        }
        .section-title h3 { margin: 0; font-size: 18px; color: #0f172a; }
        .section-title small { color: #64748b; }
        .metric-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(min(100%, 170px), 1fr));
            gap: 12px;
            margin: 0 0 16px;
        }
        .metric-card {
            border: 1px solid #e2e8f0;
            background: #fff;
            border-radius: 22px;
            padding: 16px;
            box-shadow: var(--qc-shadow);
        }
        .metric-card .label { font-size: 12px; color: #64748b; margin-bottom: 8px; }
        .metric-card .value { font-size: 24px; font-weight: 900; color: #0f172a; line-height: 1.15; overflow-wrap: anywhere; }
        .metric-card .note { font-size: 12px; color: #64748b; margin-top: 8px; line-height: 1.5; }
        .metric-card.blue { background: var(--qc-blue-50); }
        .metric-card.green { background: var(--qc-green-50); }
        .metric-card.orange { background: var(--qc-orange-50); }
        .metric-card.purple { background: var(--qc-purple-50); }
        .metric-card.amber { background: var(--qc-amber-50); }
        .action-list, .task-list { display: grid; gap: 14px; margin: 12px 0 16px; }
        .action-card {
            padding: 18px;
            border-radius: 20px;
            border: 1px solid var(--qc-line);
            background: #fff;
            display: grid;
            grid-template-columns: 56px 1fr;
            gap: 14px;
            align-items: start;
            box-shadow: var(--qc-shadow);
        }
        .action-no {
            width: 56px;
            height: 56px;
            border-radius: 18px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 900;
            font-size: 18px;
            color: #fff;
            background: linear-gradient(135deg,#2563eb,#1d4ed8);
        }
        .action-no.green { background: linear-gradient(135deg,#16a34a,#15803d); }
        .action-no.orange { background: linear-gradient(135deg,#f97316,#ea580c); }
        .action-title { font-size: 18px; font-weight: 900; margin: 0 0 5px; color: #0f172a; line-height: 1.45; }
        .action-desc { font-size: 14px; color: #475569; line-height: 1.65; margin: 0; }
        .chips { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
        .chip { font-size: 12px; padding: 7px 10px; border-radius: 999px; font-weight: 800; }
        .chip.owner { background: #eef2ff; color: #4338ca; }
        .chip.time { background: #fff7ed; color: #c2410c; }
        .chip.status { background: #dcfce7; color: #166534; }
        .chip.condition { background: #eff6ff; color: #1d4ed8; }
        .smart-focus-list { display: grid; gap: 14px; margin: 12px 0 16px; }
        .focus-task {
            padding: 18px 20px;
            border-radius: 22px;
            display: grid;
            grid-template-columns: 1fr 260px;
            gap: 18px;
            align-items: center;
            border: 1px solid #e2e8f0;
            background: #fff;
            box-shadow: var(--qc-shadow);
        }
        .focus-task.main-focus { border: 2px solid #2563eb; background: linear-gradient(135deg,#ffffff,#eff6ff); }
        .focus-left { display: flex; gap: 16px; align-items: flex-start; }
        .focus-no {
            width: 54px;
            height: 54px;
            flex: 0 0 54px;
            border-radius: 18px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: #fff;
            font-weight: 900;
            font-size: 18px;
            background: linear-gradient(135deg,#2563eb,#1d4ed8);
        }
        .focus-no.mid { background: linear-gradient(135deg,#f97316,#ea580c); }
        .focus-type { font-size: 13px; font-weight: 900; color: #2563eb; margin-bottom: 6px; }
        .focus-task h3 { margin: 0; font-size: 19px; line-height: 1.45; color: #0f172a; }
        .focus-task p { margin: 8px 0 0; font-size: 14px; line-height: 1.75; color: #475569; }
        .focus-side { display: flex; flex-direction: column; gap: 9px; align-items: flex-start; }
        .focus-badge { font-size: 13px; font-weight: 900; border-radius: 999px; padding: 8px 12px; background: #eef2ff; color: #3730a3; white-space: nowrap; }
        .focus-badge.green { background: #dcfce7; color: #166534; }
        .focus-badge.orange { background: #ffedd5; color: #c2410c; }
        .focus-badge.blue { background: #dbeafe; color: #1d4ed8; }
        .source-chip { display: inline-block; margin-top: 10px; border-radius: 999px; background: #f1f5f9; color: #334155; padding: 7px 10px; font-size: 12px; font-weight: 800; }
        .import-hero, .material-hero, .boost-hero, .next-plan-panel {
            border: none;
            color: #fff;
            border-radius: 28px;
            padding: 24px;
            box-shadow: var(--qc-shadow);
            margin-bottom: 16px;
        }
        .import-hero { background: linear-gradient(135deg,#0f172a,#0369a1); }
        .material-hero { background: linear-gradient(135deg,#0f172a,#7c3aed); }
        .boost-hero { background: linear-gradient(135deg,#0f172a,#1d4ed8); }
        .next-plan-panel { background: linear-gradient(135deg,#0f172a,#1e3a8a); }
        .import-hero h3, .material-hero h3, .boost-hero h3, .next-plan-panel h3 { margin: 0; font-size: 28px; font-weight: 900; color: #fff; }
        .import-hero p, .material-hero p, .boost-hero p, .next-plan-panel p { margin: 10px 0 0; font-size: 14px; line-height: 1.7; max-width: 980px; }
        .import-hero p { color: #e0f2fe; }
        .material-hero p { color: #ede9fe; }
        .boost-hero p { color: #dbeafe; }
        .next-plan-panel p { color: #dbeafe; }
        .import-types, .module-link-panel, .material-link, .boost-linkage {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(min(100%, 300px), 1fr));
            gap: 16px;
            margin-bottom: 16px;
        }
        .import-card {
            border: 2px solid #bae6fd;
            background: linear-gradient(135deg,#fff,#f0f9ff);
            border-radius: 28px;
            padding: 20px;
            box-shadow: var(--qc-shadow);
        }
        .import-card.purple { border-color: #ddd6fe; background: linear-gradient(135deg,#fff,#f5f3ff); }
        .import-card h3 { margin: 0; font-size: 22px; color: #0f172a; }
        .import-card p { margin: 8px 0 0; font-size: 14px; color: #475569; line-height: 1.65; }
        .import-meta {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(min(100%, 150px), 1fr));
            gap: 10px;
            margin-top: 14px;
        }
        .import-meta-item { border: 1px solid #e2e8f0; background: #fff; border-radius: 16px; padding: 12px; }
        .import-meta-item .label { font-size: 12px; color: #64748b; font-weight: 800; }
        .import-meta-item .value { font-size: 14px; color: #0f172a; font-weight: 900; margin-top: 6px; line-height: 1.45; overflow-wrap: anywhere; }
        .upload-box {
            margin-top: 14px;
            border: 2px dashed #93c5fd;
            border-radius: 22px;
            background: #eff6ff;
            padding: 18px;
            text-align: center;
        }
        .upload-box.purple { border-color: #c4b5fd; background: #f5f3ff; }
        .upload-box .title { font-size: 16px; font-weight: 900; color: #0f172a; }
        .upload-box .hint { font-size: 13px; color: #64748b; margin-top: 6px; }
        .batch-upload-zone {
            margin-top: 16px;
        }
        .batch-upload-zone [data-testid="stFileUploader"],
        .st-key-upload_material [data-testid="stFileUploader"],
        .st-key-upload_control [data-testid="stFileUploader"],
        .st-key-realtime_screenshot [data-testid="stFileUploader"] {
            border: 2px dashed #93c5fd;
            border-radius: 24px;
            background: #eff6ff;
            padding: 18px 22px 16px;
            min-height: 112px;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            text-align: center;
        }
        .batch-upload-zone.purple [data-testid="stFileUploader"],
        .st-key-upload_control [data-testid="stFileUploader"] {
            border-color: #c4b5fd;
            background: #f5f3ff;
        }
        .st-key-realtime_screenshot [data-testid="stFileUploader"] {
            border-color: #86efac;
            background: #f0fdf4;
            min-height: 138px;
        }
        .batch-upload-zone [data-testid="stFileUploader"] label,
        .st-key-upload_material [data-testid="stFileUploader"] label,
        .st-key-upload_control [data-testid="stFileUploader"] label,
        .st-key-realtime_screenshot [data-testid="stFileUploader"] label {
            width: 100%;
            justify-content: center;
            text-align: center;
            color: #0f172a;
            font-size: 20px;
            font-weight: 950;
            margin-bottom: 6px;
        }
        .batch-upload-zone [data-testid="stFileUploader"] small,
        .st-key-upload_material [data-testid="stFileUploader"] small,
        .st-key-upload_control [data-testid="stFileUploader"] small,
        .st-key-realtime_screenshot [data-testid="stFileUploader"] small {
            display: none;
        }
        .batch-upload-zone [data-testid="stFileUploaderDropzone"],
        .st-key-upload_material [data-testid="stFileUploaderDropzone"],
        .st-key-upload_control [data-testid="stFileUploaderDropzone"],
        .st-key-realtime_screenshot [data-testid="stFileUploaderDropzone"] {
            border: 0;
            background: transparent;
            padding: 0;
            min-height: 36px;
            width: 100%;
            justify-content: center;
        }
        .batch-upload-zone [data-testid="stFileUploaderDropzone"] button,
        .st-key-upload_material [data-testid="stFileUploaderDropzone"] button,
        .st-key-upload_control [data-testid="stFileUploaderDropzone"] button,
        .st-key-realtime_screenshot [data-testid="stFileUploaderDropzone"] button {
            border: 0;
            background: transparent;
            color: #64748b;
            padding: 0;
            box-shadow: none;
            font-size: 0;
            pointer-events: auto;
        }
        .batch-upload-zone [data-testid="stFileUploaderDropzone"] button::after,
        .st-key-upload_material [data-testid="stFileUploaderDropzone"] button::after,
        .st-key-upload_control [data-testid="stFileUploaderDropzone"] button::after,
        .st-key-realtime_screenshot [data-testid="stFileUploaderDropzone"] button::after {
            content: "选择文件";
            font-size: 14px;
            font-weight: 700;
            color: #64748b;
        }
        .batch-upload-zone [data-testid="stFileUploaderDropzone"] button:hover::after,
        .st-key-upload_material [data-testid="stFileUploaderDropzone"] button:hover::after,
        .st-key-upload_control [data-testid="stFileUploaderDropzone"] button:hover::after,
        .st-key-realtime_screenshot [data-testid="stFileUploaderDropzone"] button:hover::after {
            color: #2563eb;
        }
        .batch-upload-zone [data-testid="stFileUploaderDropzone"] div,
        .batch-upload-zone [data-testid="stFileUploaderDropzone"] span,
        .st-key-upload_material [data-testid="stFileUploaderDropzone"] div,
        .st-key-upload_material [data-testid="stFileUploaderDropzone"] span,
        .st-key-upload_control [data-testid="stFileUploaderDropzone"] div,
        .st-key-upload_control [data-testid="stFileUploaderDropzone"] span,
        .st-key-realtime_screenshot [data-testid="stFileUploaderDropzone"] div,
        .st-key-realtime_screenshot [data-testid="stFileUploaderDropzone"] span {
            color: #64748b;
            font-size: 13px;
        }
        .st-key-upload_material [data-testid="stFileUploader"]::after,
        .st-key-upload_control [data-testid="stFileUploader"]::after,
        .st-key-realtime_screenshot [data-testid="stFileUploader"]::after {
            content: "选择文件后点击下方按钮完成本次分析导入";
            display: block;
            color: #64748b;
            font-size: 13px;
            margin-top: 4px;
        }
        .st-key-realtime_screenshot [data-testid="stFileUploader"]::after {
            content: "上传中午实时投放截图，作为今日SMART和老板驾驶舱的实时证据";
        }
        .realtime-input-panel {
            border: 1px solid #dbeafe;
            background: linear-gradient(135deg,#ffffff,#f8fbff);
            border-radius: 24px;
            padding: 18px;
            height: 100%;
        }
        .realtime-input-title {
            color: #0f172a;
            font-size: 20px;
            font-weight: 950;
            margin: 0 0 8px;
        }
        .realtime-input-note {
            color: #64748b;
            font-size: 13px;
            line-height: 1.6;
            margin-bottom: 14px;
        }
        .import-flow, .material-flow, .boost-record, .goal-review-card, .archive-panel {
            border: 1px solid #e2e8f0;
            background: #fff;
            border-radius: 26px;
            padding: 20px;
            box-shadow: var(--qc-shadow);
            margin-bottom: 16px;
        }
        .material-flow { border: 2px solid #7c3aed; background: linear-gradient(135deg,#fff,#f5f3ff); }
        .boost-record { border: 2px solid #2563eb; background: linear-gradient(135deg,#fff,#eff6ff); }
        .import-flow h3, .material-flow h3, .boost-record h3, .goal-review-card h3 { margin: 0; font-size: 22px; color: #0f172a; }
        .import-flow p, .material-flow p, .boost-record p, .goal-review-card p { margin: 8px 0 0; color: #475569; font-size: 14px; line-height: 1.7; }
        .import-steps, .material-steps, .sync-steps, .next-flow, .review-actions {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(min(100%, 150px), 1fr));
            gap: 10px;
            margin-top: 16px;
        }
        .import-step, .material-step, .sync-step, .next-step, .review-action {
            border-radius: 18px;
            border: 1px solid #e2e8f0;
            background: #f8fafc;
            padding: 13px;
        }
        .import-step .step, .material-step .step, .sync-step .step, .next-step .step, .review-action .label {
            font-size: 12px;
            font-weight: 900;
            color: #0369a1;
        }
        .material-step .step { color: #6d28d9; }
        .import-step .title, .material-step .title, .sync-step .title, .next-step .title {
            font-size: 15px;
            font-weight: 900;
            color: #0f172a;
            margin-top: 6px;
        }
        .import-step .desc, .material-step .desc, .sync-step .desc, .next-step .desc, .review-action .text {
            font-size: 12px;
            color: #64748b;
            line-height: 1.55;
            margin-top: 6px;
        }
        .review-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(min(100%, 220px), 1fr));
            gap: 12px;
            margin-bottom: 16px;
        }
        .review-goal {
            border: 1px solid #e2e8f0;
            background: #fff;
            border-radius: 22px;
            padding: 18px;
            box-shadow: var(--qc-shadow);
        }
        .review-goal h3 { margin: 0; font-size: 18px; color: #0f172a; }
        .review-goal p { margin: 8px 0 0; font-size: 13px; line-height: 1.65; color: #64748b; }
        .progress-track { height: 10px; background: #e2e8f0; border-radius: 999px; overflow: hidden; margin-top: 14px; }
        .progress-bar { height: 100%; background: linear-gradient(90deg,#2563eb,#22c55e); border-radius: 999px; }
        .profit-strip {
            display: grid;
            grid-template-columns: minmax(240px,1.1fr) repeat(auto-fit, minmax(150px, 1fr));
            gap: 12px;
            margin-bottom: 16px;
        }
        .profit-main {
            border-radius: 24px;
            padding: 18px;
            background: linear-gradient(135deg,#16a34a,#22c55e);
            color: #fff;
            box-shadow: var(--qc-shadow);
        }
        .profit-main .label { font-size: 13px; opacity: .86; }
        .profit-main .value { font-size: 34px; font-weight: 900; margin-top: 6px; }
        .profit-main .note { font-size: 13px; opacity: .86; margin-top: 6px; line-height: 1.5; }
        .status-flow-box {
            border: 1px solid #dbeafe;
            background: linear-gradient(135deg,#ffffff,#eff6ff);
            border-radius: 26px;
            padding: 20px;
            box-shadow: var(--qc-shadow);
            margin: 14px 0;
        }
        .status-steps {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(128px, 1fr));
            gap: 10px;
            margin-top: 12px;
        }
        .status-step {
            border: 1px solid #e2e8f0;
            border-radius: 18px;
            background: #fff;
            padding: 12px;
            text-align: center;
            font-size: 13px;
            font-weight: 800;
            color: #0f172a;
        }
        .dont-panel {
            margin-top: 16px;
            padding: 16px 18px;
            border-radius: 18px;
            background: var(--qc-red-50);
            border: 1px solid #fecaca;
            color: #7f1d1d;
            line-height: 1.8;
        }
        .boss-v2 {
            display: grid;
            gap: 20px;
        }
        .boss-v2-hero {
            display: grid;
            grid-template-columns: 1.2fr 1fr;
            gap: 20px;
        }
        .boss-v2-hero-card {
            border-radius: 28px;
            padding: 28px 32px;
            color: #fff;
            min-height: 156px;
            box-shadow: 0 20px 42px rgba(15, 23, 42, .10);
            display: flex;
            flex-direction: column;
            justify-content: center;
        }
        .boss-v2-hero-card.blue { background: linear-gradient(135deg, #2563eb 0%, #0ea5e9 100%); }
        .boss-v2-hero-card.green { background: linear-gradient(135deg, #16a34a 0%, #22c55e 100%); }
        .boss-v2-eyebrow {
            font-size: 18px;
            font-weight: 900;
            margin-bottom: 14px;
        }
        .boss-v2-judgement {
            font-size: 28px;
            line-height: 1.25;
            font-weight: 950;
            margin-bottom: 10px;
        }
        .boss-v2-profit {
            font-size: 52px;
            line-height: 1.05;
            font-weight: 950;
            margin-bottom: 14px;
            letter-spacing: 0;
        }
        .boss-v2-hero-note {
            color: rgba(255,255,255,.90);
            font-size: 15px;
            line-height: 1.65;
        }
        .boss-v2-kpis {
            display: grid;
            grid-template-columns: repeat(5, minmax(0, 1fr));
            gap: 20px;
        }
        .boss-v2-kpi {
            border: 1px solid #e2e8f0;
            border-radius: 24px;
            padding: 22px 20px;
            min-height: 142px;
            box-shadow: 0 18px 38px rgba(15, 23, 42, .06);
        }
        .boss-v2-kpi.sky { background: #eff6ff; }
        .boss-v2-kpi.lavender { background: #f5f3ff; }
        .boss-v2-kpi.mint { background: #ecfdf5; }
        .boss-v2-kpi.peach { background: #fff7ed; }
        .boss-v2-kpi.cream { background: #fffbeb; }
        .boss-v2-kpi-label {
            color: #64748b;
            font-size: 15px;
            margin-bottom: 14px;
        }
        .boss-v2-kpi-value {
            color: #0f172a;
            font-size: 34px;
            font-weight: 950;
            line-height: 1;
            margin-bottom: 14px;
            overflow-wrap: anywhere;
        }
        .boss-v2-kpi-note {
            color: #64748b;
            font-size: 14px;
            line-height: 1.5;
        }
        .boss-v2-main {
            display: grid;
            grid-template-columns: 1.04fr .96fr;
            gap: 20px;
            align-items: start;
        }
        .boss-v2-column {
            display: grid;
            gap: 20px;
        }
        .boss-v2-panel {
            background: #fff;
            border: 1px solid #e2e8f0;
            border-radius: 24px;
            padding: 24px;
            box-shadow: 0 18px 42px rgba(15, 23, 42, .07);
        }
        .boss-v2-panel-head {
            display: flex;
            justify-content: space-between;
            gap: 16px;
            align-items: center;
            margin-bottom: 18px;
        }
        .boss-v2-panel-title {
            font-size: 24px;
            line-height: 1.2;
            font-weight: 950;
            color: #0f172a;
        }
        .boss-v2-panel-meta {
            color: #64748b;
            font-size: 14px;
            white-space: nowrap;
        }
        .boss-v2-profit-box {
            border: 1px solid #dbe3ee;
            background: #f8fafc;
            border-radius: 20px;
            padding: 26px;
        }
        .boss-v2-profit-title {
            font-size: 23px;
            font-weight: 950;
            color: #0f172a;
            margin-bottom: 10px;
        }
        .boss-v2-profit-number {
            color: #16a34a;
            font-size: 38px;
            font-weight: 950;
            line-height: 1.15;
            margin-bottom: 16px;
        }
        .boss-v2-copy {
            color: #475569;
            font-size: 15px;
            line-height: 1.85;
        }
        .boss-v2-copy strong { color: #0f172a; }
        .boss-v2-issue-list {
            display: grid;
            gap: 14px;
        }
        .boss-v2-issue {
            border: 1px solid #dbe3ee;
            background: #f8fafc;
            border-radius: 18px;
            padding: 16px 18px;
        }
        .boss-v2-tag {
            display: inline-flex;
            align-items: center;
            border-radius: 999px;
            background: #dbeafe;
            color: #1d4ed8;
            font-size: 12px;
            font-weight: 900;
            padding: 6px 10px;
            margin-bottom: 10px;
        }
        .boss-v2-issue-text {
            color: #334155;
            font-size: 15px;
            line-height: 1.75;
        }
        .boss-v2-actions {
            display: grid;
            gap: 18px;
        }
        .boss-v2-action {
            display: grid;
            grid-template-columns: 72px 1fr;
            gap: 18px;
            border: 1px solid #e2e8f0;
            border-radius: 24px;
            padding: 22px;
            background: #fff;
        }
        .boss-v2-action-no {
            width: 64px;
            height: 64px;
            border-radius: 20px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: #fff;
            font-size: 22px;
            font-weight: 950;
            background: linear-gradient(135deg, #2563eb, #1d4ed8);
        }
        .boss-v2-action-no.green { background: linear-gradient(135deg, #16a34a, #15803d); }
        .boss-v2-action-no.orange { background: linear-gradient(135deg, #f97316, #ea580c); }
        .boss-v2-action-title {
            color: #0f172a;
            font-size: 22px;
            font-weight: 950;
            line-height: 1.35;
            margin-bottom: 8px;
        }
        .boss-v2-action-desc {
            color: #334155;
            font-size: 15px;
            line-height: 1.75;
        }
        .boss-v2-chips {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            margin-top: 14px;
        }
        .boss-v2-chip {
            border-radius: 999px;
            padding: 8px 12px;
            font-size: 13px;
            font-weight: 900;
        }
        .boss-v2-chip.owner { background: #eef2ff; color: #3730a3; }
        .boss-v2-chip.time { background: #fff7ed; color: #c2410c; }
        .boss-v2-chip.condition { background: #eff6ff; color: #1d4ed8; }
        .boss-v2-dont {
            background: #fef2f2;
            border: 1px solid #fecaca;
            border-radius: 22px;
            padding: 22px 24px;
            color: #991b1b;
        }
        .boss-v2-dont-title {
            font-size: 21px;
            font-weight: 950;
            margin-bottom: 12px;
        }
        .boss-v2-dont ul {
            margin: 0;
            padding-left: 22px;
            line-height: 1.9;
            font-size: 15px;
        }
        .proto-banner {
            border: 2px solid #3b82f6;
            background: #eff6ff;
            color: #1e3a8a;
            border-radius: 22px;
            padding: 14px 18px;
            box-shadow: var(--qc-shadow);
            font-size: 14px;
            line-height: 1.7;
            margin-bottom: 16px;
        }
        .proto-hero {
            border: 0;
            border-radius: 28px;
            color: #fff;
            padding: 26px;
            box-shadow: var(--qc-shadow);
            margin-bottom: 16px;
        }
        .proto-hero.navy { background: linear-gradient(135deg,#0f172a,#1e40af); }
        .proto-hero.indigo { background: linear-gradient(135deg,#0f172a,#3730a3); }
        .proto-hero.cyan { background: linear-gradient(135deg,#0f172a,#0369a1); }
        .proto-hero.purple { background: linear-gradient(135deg,#0f172a,#7c3aed); }
        .proto-hero.blue { background: linear-gradient(135deg,#0f172a,#1d4ed8); }
        .proto-hero.green { background: linear-gradient(135deg,#064e3b,#16a34a); }
        .proto-hero-grid {
            display: grid;
            grid-template-columns: 1.25fr .75fr;
            gap: 20px;
            align-items: center;
        }
        .proto-hero.no-side .proto-hero-grid {
            grid-template-columns: 1fr;
        }
        .proto-hero-kicker { font-size: 13px; color: rgba(255,255,255,.76); font-weight: 800; margin-bottom: 10px; }
        .proto-hero-title { font-size: 30px; line-height: 1.25; font-weight: 950; margin-bottom: 10px; color: #fff; max-width: 1120px; }
        .proto-hero-desc { color: rgba(255,255,255,.88); font-size: 15px; line-height: 1.75; max-width: 1180px; }
        .proto-hero.no-side .proto-hero-title,
        .proto-hero.no-side .proto-hero-desc {
            max-width: 1240px;
        }
        .proto-hero-side {
            display: grid;
            grid-template-columns: repeat(2,1fr);
            gap: 10px;
        }
        .proto-hero-stat {
            background: rgba(255,255,255,.13);
            border: 1px solid rgba(255,255,255,.18);
            border-radius: 18px;
            padding: 14px;
        }
        .proto-hero-stat .k { font-size: 12px; color: rgba(255,255,255,.72); font-weight: 800; }
        .proto-hero-stat .v { font-size: 24px; color: #fff; font-weight: 950; margin-top: 6px; line-height: 1.2; }
        .proto-summary {
            display: grid;
            grid-template-columns: repeat(auto-fit,minmax(min(100%,220px),1fr));
            gap: 14px;
            margin-bottom: 16px;
        }
        .proto-mini {
            background: #fff;
            border: 1px solid #e2e8f0;
            border-radius: 20px;
            padding: 16px 18px;
            box-shadow: var(--qc-shadow);
        }
        .proto-mini .k { color: #64748b; font-size: 13px; margin-bottom: 9px; }
        .proto-mini .v { color: #0f172a; font-size: 20px; line-height: 1.35; font-weight: 950; }
        .proto-section {
            background: #fff;
            border: 1px solid #e2e8f0;
            border-radius: 26px;
            padding: 22px;
            box-shadow: var(--qc-shadow);
            margin-bottom: 16px;
        }
        .proto-section.highlight { border: 2px solid #3b82f6; background: linear-gradient(135deg,#fff,#eff6ff); }
        .proto-section.purple { border: 2px solid #8b5cf6; background: linear-gradient(135deg,#fff,#f5f3ff); }
        .proto-section.green { border: 0; color: #fff; background: linear-gradient(135deg,#064e3b,#16a34a); }
        .proto-section h3 { margin: 0 0 10px; color: #0f172a; font-size: 24px; font-weight: 950; }
        .proto-section.green h3 { color: #fff; }
        .proto-section p { margin: 0; color: #475569; font-size: 15px; line-height: 1.75; }
        .proto-section.green p { color: #dcfce7; }
        .proto-steps {
            display: grid;
            grid-template-columns: repeat(auto-fit,minmax(min(100%,180px),1fr));
            gap: 12px;
            margin-top: 18px;
        }
        .proto-step {
            border: 1px solid #e2e8f0;
            background: #fff;
            border-radius: 18px;
            padding: 15px;
        }
        .proto-section.green .proto-step { background: rgba(255,255,255,.12); border-color: rgba(255,255,255,.18); }
        .proto-step .step { color: #2563eb; font-size: 12px; font-weight: 950; }
        .proto-section.green .proto-step .step { color: #d1fae5; }
        .proto-step .title { color: #0f172a; font-size: 17px; font-weight: 950; margin-top: 6px; }
        .proto-section.green .proto-step .title { color: #fff; }
        .proto-step .desc { color: #64748b; font-size: 13px; line-height: 1.6; margin-top: 7px; }
        .proto-section.green .proto-step .desc { color: #d1fae5; }
        .proto-task {
            background: #fff;
            border: 1px solid #e2e8f0;
            border-radius: 26px;
            padding: 24px;
            box-shadow: var(--qc-shadow);
            margin-bottom: 16px;
        }
        .proto-task.main { border: 2px solid #3b82f6; background: linear-gradient(135deg,#fff,#eff6ff); }
        .proto-task-grid {
            display: grid;
            grid-template-columns: minmax(0, 1fr) 360px;
            gap: 20px;
            align-items: start;
        }
        .proto-task-left { display: flex; gap: 18px; align-items: flex-start; }
        .proto-num {
            width: 58px;
            height: 58px;
            flex: 0 0 58px;
            border-radius: 18px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: #fff;
            font-size: 19px;
            font-weight: 950;
            background: linear-gradient(135deg,#2563eb,#1d4ed8);
        }
        .proto-num.orange { background: linear-gradient(135deg,#f97316,#ea580c); }
        .proto-task-type { color: #2563eb; font-size: 13px; font-weight: 950; margin-bottom: 8px; }
        .proto-task h3 { margin: 0; font-size: 21px; color: #0f172a; line-height: 1.35; font-weight: 950; max-width: 980px; }
        .proto-task p { margin: 10px 0 0; font-size: 14px; line-height: 1.75; color: #475569; }
        .proto-side { display: flex; flex-direction: column; gap: 9px; align-items: flex-start; }
        .proto-pill {
            display: inline-flex;
            border-radius: 999px;
            padding: 8px 12px;
            font-size: 12px;
            line-height: 1.2;
            font-weight: 950;
            background: #eef2ff;
            color: #3730a3;
            white-space: nowrap;
        }
        .proto-pill.green { background: #dcfce7; color: #166534; }
        .proto-pill.blue { background: #dbeafe; color: #1d4ed8; }
        .proto-pill.orange { background: #ffedd5; color: #c2410c; }
        .proto-pill.red { background: #fee2e2; color: #991b1b; }
        .proto-buttons {
            display: flex;
            gap: 10px;
            flex-wrap: wrap;
            margin-top: 16px;
            border-top: 1px dashed #cbd5e1;
            padding-top: 14px;
        }
        .proto-button {
            border: 0;
            border-radius: 999px;
            padding: 8px 12px;
            font-size: 12px;
            font-weight: 950;
        }
        .proto-button.blue { background:#dbeafe; color:#1d4ed8; }
        .proto-button.green { background:#dcfce7; color:#166534; }
        .proto-button.red { background:#fee2e2; color:#991b1b; }
        .proto-button.orange { background:#ffedd5; color:#c2410c; }
        .smart-status-panel {
            border: 2px solid #2563eb;
            border-radius: 24px;
            background: linear-gradient(135deg,#fff,#eff6ff);
            padding: 24px 26px;
            margin-bottom: 18px;
            box-shadow: 0 14px 38px rgba(15,23,42,.06);
        }
        .smart-status-panel h3 {
            margin: 0 0 10px;
            color: #06152f;
            font-size: 24px;
            line-height: 1.25;
            font-weight: 950;
        }
        .smart-status-panel p {
            margin: 0;
            color: #334155;
            font-size: 15px;
            line-height: 1.75;
        }
        .smart-action-row {
            display: flex;
            gap: 10px;
            flex-wrap: nowrap;
            margin: 22px 0 18px;
            overflow-x: auto;
            padding-bottom: 2px;
        }
        .smart-action-pill {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            white-space: nowrap;
            border-radius: 999px;
            padding: 8px 13px;
            font-size: 12px;
            font-weight: 950;
        }
        .smart-action-pill.blue { background:#dbeafe; color:#1d4ed8; }
        .smart-action-pill.green { background:#dcfce7; color:#166534; }
        .smart-action-pill.red { background:#fee2e2; color:#991b1b; }
        .smart-action-pill.orange { background:#ffedd5; color:#c2410c; }
        .smart-status-grid {
            display: grid;
            grid-template-columns: repeat(6, minmax(150px, 1fr));
            gap: 12px;
            overflow-x: auto;
            padding-bottom: 2px;
        }
        .smart-status-card {
            min-width: 150px;
            border: 1px solid #dbe3ef;
            border-radius: 18px;
            background: #fff;
            padding: 16px 12px;
            text-align: center;
        }
        .smart-status-dot {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 30px;
            height: 30px;
            border-radius: 999px;
            background: #081225;
            color: #fff;
            font-size: 13px;
            font-weight: 950;
            margin-bottom: 10px;
        }
        .smart-status-title {
            color: #06152f;
            font-size: 15px;
            font-weight: 950;
            white-space: nowrap;
        }
        .smart-status-desc {
            color: #64748b;
            font-size: 13px;
            margin-top: 5px;
            white-space: nowrap;
        }
        .smart-status-bottom {
            display: grid;
            grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
            gap: 14px;
            margin-top: 16px;
        }
        .smart-note-box {
            border: 1px solid #dbe3ef;
            border-radius: 18px;
            background: rgba(255,255,255,.78);
            padding: 16px 18px;
        }
        .smart-note-box h4 {
            margin: 0 0 8px;
            color: #06152f;
            font-size: 17px;
            font-weight: 950;
        }
        .smart-note-box p {
            font-size: 14px;
            line-height: 1.7;
        }
        .smart-example-grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(130px, 1fr));
            gap: 10px;
        }
        .smart-example-chip {
            border: 1px solid #dbe3ef;
            border-radius: 14px;
            background: #f8fafc;
            color: #475569;
            font-size: 13px;
            font-weight: 800;
            padding: 10px 12px;
            white-space: nowrap;
        }
        .smart-task-card {
            background: #fff;
            border: 1px solid #e2e8f0;
            border-bottom: 0;
            border-radius: 26px;
            border-bottom-left-radius: 0;
            border-bottom-right-radius: 0;
            padding: 14px 16px 14px;
            box-shadow: var(--qc-shadow);
            margin-bottom: 0;
        }
        .smart-task-card.main {
            border: 1px solid #e2e8f0;
            border-bottom: 0;
            background: #fff;
        }
        .smart-task-grid {
            display: grid;
            grid-template-columns: minmax(0, 1fr) 230px;
            gap: 12px;
            align-items: start;
        }
        .smart-task-main {
            display: grid;
            grid-template-columns: 54px minmax(0, 1fr);
            gap: 12px;
            align-items: start;
        }
        .smart-task-no {
            width: 50px;
            height: 50px;
            border-radius: 15px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: #fff;
            font-size: 17px;
            font-weight: 950;
            background: linear-gradient(135deg,#2563eb,#1d4ed8);
        }
        .smart-task-no.orange { background: linear-gradient(135deg,#f97316,#ea580c); }
        .smart-task-type {
            color: #2563eb;
            font-size: 13px;
            font-weight: 950;
            margin: 0 0 8px;
            white-space: nowrap;
        }
        .smart-source-chip {
            display: inline-flex;
            align-items: center;
            border-radius: 999px;
            padding: 7px 11px;
            margin-bottom: 7px;
            background: #f1f5f9;
            color: #0f172a;
            font-size: 12px;
            font-weight: 950;
            white-space: nowrap;
        }
        .smart-task-title {
            margin: 0;
            color: #06152f;
            font-size: 14px !important;
            line-height: 1.38 !important;
            font-weight: 950;
            max-width: 100%;
            display: -webkit-box;
            -webkit-line-clamp: 2;
            -webkit-box-orient: vertical;
            overflow: hidden;
        }
        .smart-task-desc {
            margin: 8px 0 0;
            color: #334155;
            font-size: 13px;
            line-height: 1.5;
            max-width: 1080px;
        }
        .smart-task-actions {
            display: flex;
            gap: 10px;
            flex-wrap: nowrap;
            border-top: 1px dashed #cbd5e1;
            margin-top: 16px;
            padding-top: 12px;
            overflow-x: auto;
        }
        .smart-task-side {
            display: flex;
            flex-direction: column;
            gap: 8px;
            align-items: flex-start;
        }
        .smart-side-chip {
            display: inline-flex;
            border-radius: 999px;
            padding: 7px 11px;
            font-size: 12px;
            line-height: 1.2;
            font-weight: 950;
            background: #eef2ff;
            color: #3730a3;
            white-space: nowrap;
        }
        .smart-side-chip.green { background: #dcfce7; color: #166534; }
        .smart-side-chip.blue { background: #dbeafe; color: #1d4ed8; }
        .smart-side-chip.orange { background: #ffedd5; color: #c2410c; }
        a.smart-action-pill {
            text-decoration: none !important;
            cursor: pointer;
            transition: transform .14s ease, filter .14s ease;
        }
        a.smart-action-pill:hover {
            transform: translateY(-1px);
            filter: saturate(1.05);
        }
        div[class*="st-key-smart_action_bar_"] {
            background: #fff;
            border: 1px solid #e2e8f0;
            border-top: 0;
            border-radius: 0 0 26px 26px;
            padding: 0 16px 16px 70px;
            margin: 0 0 10px;
            box-shadow: 0 16px 34px rgba(15,23,42,.055);
            max-width: none;
        }
        div[class*="st-key-smart_action_bar_main_"] {
            border-color: #e2e8f0;
            border-width: 0 1px 1px 1px;
        }
        div[class*="st-key-smart_action_bar_"] div[data-testid="stHorizontalBlock"] {
            gap: 8px;
            border-top: 1px dashed #cbd5e1;
            padding-top: 12px;
            display: flex;
            flex-wrap: nowrap;
            max-width: 430px;
        }
        div[class*="st-key-smart_action_bar_"] div[data-testid="stButton"] > button {
            border: 0;
            border-radius: 999px;
            min-height: 34px;
            padding: 0 10px;
            font-size: 12px;
            font-weight: 950;
            box-shadow: none;
            white-space: nowrap;
            width: 100% !important;
            min-width: 0 !important;
            line-height: 1;
            overflow: hidden;
        }
        div[class*="st-key-smart_action_bar_"] div[data-testid="stButton"] > button:hover {
            border: 0;
            filter: saturate(1.06);
            transform: translateY(-1px);
        }
        div[class*="st-key-smart_action_bar_"] div[data-testid="stButton"] > button:focus {
            border: 0;
            box-shadow: none;
        }
        div[class*="st-key-smart_start_"] button {
            background: #dbeafe;
            color: #1d4ed8;
        }
        div[class*="st-key-smart_result_open_"] button {
            background: #dcfce7;
            color: #166534;
        }
        div[class*="st-key-smart_incomplete_"] button {
            background: #fee2e2;
            color: #991b1b;
        }
        div[class*="st-key-smart_next_week_"] button {
            background: #ffedd5;
            color: #c2410c;
        }
        .smart-result-panel {
            background: #fff;
            border: 1px solid #dbe3ef;
            border-radius: 18px;
            padding: 14px 16px;
            margin: -6px 0 16px 84px;
            box-shadow: var(--qc-shadow);
        }
        .smart-owner-section {
            margin: 12px 0 14px;
        }
        .smart-owner-head {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            padding: 4px 2px 8px;
        }
        .smart-owner-title {
            color: #0f172a;
            font-size: 18px;
            font-weight: 950;
        }
        .smart-owner-meta {
            color: #64748b;
            font-size: 13px;
            font-weight: 800;
            white-space: nowrap;
        }
        .week-owner-section {
            margin: 12px 0 10px;
        }
        .week-owner-head {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            padding: 2px 2px 8px;
        }
        .week-owner-title {
            color: #0f172a;
            font-size: 18px;
            font-weight: 950;
        }
        .week-owner-meta {
            color: #64748b;
            font-size: 13px;
            font-weight: 850;
            white-space: nowrap;
        }
        .week-goal-card {
            background: #fff;
            border: 1px solid #e2e8f0;
            border-radius: 24px;
            padding: 20px 22px;
            box-shadow: var(--qc-shadow);
            margin-bottom: 10px;
        }
        .week-goal-grid {
            display: grid;
            grid-template-columns: minmax(0, 1fr) 300px;
            gap: 18px;
            align-items: start;
        }
        .week-goal-main {
            display: grid;
            grid-template-columns: 64px minmax(0, 1fr);
            gap: 16px;
            align-items: start;
        }
        .week-goal-no {
            width: 58px;
            height: 58px;
            border-radius: 18px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: #fff;
            font-size: 19px;
            font-weight: 950;
            background: linear-gradient(135deg,#2563eb,#1d4ed8);
        }
        .week-goal-no.orange { background: linear-gradient(135deg,#f97316,#ea580c); }
        .week-goal-type {
            color: #2563eb;
            font-size: 13px;
            font-weight: 950;
            margin-bottom: 8px;
            white-space: nowrap;
        }
        .week-goal-title {
            margin: 0;
            color: #06152f;
            font-size: 20px;
            line-height: 1.38;
            font-weight: 950;
        }
        .week-goal-desc {
            margin: 12px 0 0;
            color: #334155;
            font-size: 14px;
            line-height: 1.65;
        }
        .week-linked-row {
            display: flex;
            align-items: center;
            gap: 8px;
            flex-wrap: nowrap;
            margin-top: 12px;
            overflow-x: auto;
            padding-bottom: 2px;
        }
        .week-linked-label {
            color: #64748b;
            font-size: 12px;
            font-weight: 950;
            white-space: nowrap;
        }
        .week-side {
            display: flex;
            flex-direction: column;
            gap: 9px;
            align-items: flex-start;
        }
        .proto-link-box {
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 20px;
            padding: 14px;
            margin: -6px 0 16px;
        }
        .proto-table-card {
            background: #fff;
            border: 1px solid #e2e8f0;
            border-radius: 26px;
            box-shadow: var(--qc-shadow);
            overflow: hidden;
            margin-bottom: 16px;
        }
        .proto-table-head {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 12px;
            padding: 20px 22px;
            border-bottom: 1px solid #e2e8f0;
        }
        .proto-table-head h3 { margin:0; font-size: 22px; color:#0f172a; font-weight:950; }
        .material-kpi-grid {
            display: grid;
            grid-template-columns: repeat(6, minmax(150px, 1fr));
            gap: 14px;
            margin-bottom: 16px;
            overflow-x: auto;
            padding-bottom: 2px;
        }
        .material-kpi-grid .proto-mini {
            min-width: 150px;
        }
        .material-sync-grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(260px, 1fr));
            gap: 14px;
            margin-bottom: 16px;
            overflow-x: auto;
            padding-bottom: 2px;
        }
        .material-result-table-wrap {
            width: 100%;
            overflow-x: auto;
            border: 1px solid #e2e8f0;
            border-radius: 18px;
            background: #fff;
        }
        .material-result-table {
            width: max-content;
            min-width: 100%;
            border-collapse: collapse;
            table-layout: auto;
        }
        .material-result-table th {
            background: #f8fafc;
            color: #64748b;
            font-size: 13px;
            font-weight: 950;
            padding: 14px 16px;
            text-align: left;
            white-space: nowrap;
            border-bottom: 1px solid #e2e8f0;
        }
        .material-result-table td {
            color: #0f172a;
            font-size: 14px;
            font-weight: 700;
            padding: 18px 16px;
            border-bottom: 1px solid #eef2f7;
            white-space: nowrap;
            vertical-align: middle;
        }
        .material-result-table tr:last-child td {
            border-bottom: 0;
        }
        .material-result-table .material-name {
            max-width: 360px;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .material-result-table .diagnosis,
        .material-result-table .next-plan {
            max-width: 260px;
            overflow: hidden;
            text-overflow: ellipsis;
            color: #334155;
            font-weight: 600;
        }
        .material-level-pill {
            display: inline-flex;
            align-items: center;
            border-radius: 999px;
            padding: 7px 12px;
            font-size: 12px;
            font-weight: 950;
            white-space: nowrap;
            background: #dbeafe;
            color: #1d4ed8;
        }
        .material-level-pill.low { background: #fee2e2; color: #991b1b; }
        .material-level-pill.watch { background: #ffedd5; color: #c2410c; }
        .material-level-pill.strong { background: #dcfce7; color: #166534; }
        .proto-map-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit,minmax(min(100%,240px),1fr));
            gap: 12px;
            margin-top: 16px;
        }
        .proto-map-item {
            border: 1px solid #e2e8f0;
            border-radius: 18px;
            background: #fff;
            padding: 14px 16px;
        }
        .proto-map-item .label { color:#64748b; font-size:13px; font-weight:800; }
        .proto-map-item .value { color:#0f172a; font-size:17px; font-weight:950; margin-top:6px; }
        .proto-upload-zone {
            border: 2px dashed #93c5fd;
            background: #eff6ff;
            border-radius: 22px;
            padding: 20px;
            text-align: center;
            margin-top: 16px;
        }
        .proto-upload-zone.purple { border-color:#c4b5fd; background:#f5f3ff; }
        .proto-actions-row { display:flex; gap:10px; flex-wrap:wrap; justify-content:flex-end; }
        @media (max-width: 1000px) {
            .proto-hero-grid, .proto-task-grid, .smart-task-grid, .smart-status-bottom { grid-template-columns: 1fr; }
            .proto-hero-side { grid-template-columns: 1fr 1fr; }
        }
        @media (max-width: 720px) {
            .proto-hero-side { grid-template-columns: 1fr; }
            .proto-task-left { flex-direction: column; }
            .smart-task-main { grid-template-columns: 1fr; }
            .smart-example-grid { grid-template-columns: 1fr; }
        }
        @media (max-width: 1200px) {
            .boss-v2-hero, .boss-v2-main { grid-template-columns: 1fr; }
            .boss-v2-kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); }
        }
        @media (max-width: 760px) {
            .boss-v2-kpis { grid-template-columns: 1fr; }
            .boss-v2-action { grid-template-columns: 1fr; }
            .boss-v2-profit { font-size: 38px; }
        }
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


def render_page_header(title: str, subtitle: str, meta: str | None = None) -> None:
    right = f"<div class='page-time'>{safe_text(meta)}</div>" if meta else ""
    st.markdown(
        f"<div class='page-head'><div class='page-title'><h2>{safe_text(title)}</h2><p>{safe_text(subtitle)}</p></div>{right}</div>",
        unsafe_allow_html=True,
    )


def render_hero_cards(left_title: str, left_value: str, left_note: str, right_title: str, right_value: str, right_note: str) -> None:
    st.markdown(
        f"<div class='prototype-hero'>"
        f"<div class='hero-card blue'><h3>{safe_text(left_title)}</h3><div class='big'>{safe_text(left_value)}</div><div class='sub'>{safe_text(left_note)}</div></div>"
        f"<div class='hero-card green'><h3>{safe_text(right_title)}</h3><div class='profit'>{safe_text(right_value)}</div><div class='sub'>{safe_text(right_note)}</div></div>"
        f"</div>",
        unsafe_allow_html=True,
    )


def render_status_flow() -> None:
    steps = ["未开始", "执行中", "待决策", "已完成-有效", "已完成-无效", "结转下周"]
    st.markdown(
        "<div class='status-flow-box'><div class='ops-title'>动作状态流</div>"
        "<div class='ops-note'>采用人工确认 + 系统校验。每个动作必须记录状态、结果、证据和下一步。</div>"
        "<div class='status-steps'>" + "".join(f"<div class='status-step'>{safe_text(step)}</div>" for step in steps) + "</div></div>",
        unsafe_allow_html=True,
    )


def render_import_panel(title: str, body: str, meta: list[tuple[str, str]]) -> None:
    meta_html = "".join(
        f"<div class='period-card'><div class='label'>{safe_text(k)}</div><div class='value'>{safe_text(v)}</div></div>"
        for k, v in meta
    )
    st.markdown(
        f"<div class='import-panel'><h3>{safe_text(title)}</h3><p>{safe_text(body)}</p><div class='period-grid'>{meta_html}</div></div>",
        unsafe_allow_html=True,
    )


def render_feature_hero(css_class: str, title: str, body: str) -> None:
    st.markdown(
        f"<div class='{safe_text(css_class)}'><h3>{safe_text(title)}</h3><p>{safe_text(body)}</p></div>",
        unsafe_allow_html=True,
    )


def render_metric_grid(items: list[dict[str, str]]) -> None:
    cards = []
    for item in items:
        color = item.get("color", "blue")
        cards.append(
            f"<div class='metric-card {safe_text(color)}'>"
            f"<div class='label'>{safe_text(item.get('label'))}</div>"
            f"<div class='value'>{safe_text(item.get('value'))}</div>"
            f"<div class='note'>{safe_text(item.get('note'))}</div>"
            f"</div>"
        )
    st.markdown(f"<div class='metric-grid'>{''.join(cards)}</div>", unsafe_allow_html=True)


def render_section_title(title: str, note: str = "") -> None:
    st.markdown(
        f"<div class='section-title'><h3>{safe_text(title)}</h3><small>{safe_text(note)}</small></div>",
        unsafe_allow_html=True,
    )


def render_proto_banner(text: str) -> None:
    st.markdown(f"<div class='proto-banner'>{safe_text(text)}</div>", unsafe_allow_html=True)


def render_proto_hero(theme: str, kicker: str, title: str, desc: str, stats: list[tuple[str, str]] | None = None) -> None:
    side = ""
    no_side = "" if stats else " no-side"
    if stats:
        stat_html = "".join(
            f"<div class='proto-hero-stat'><div class='k'>{safe_text(label)}</div><div class='v'>{safe_text(value)}</div></div>"
            for label, value in stats
        )
        side = f"<div class='proto-hero-side'>{stat_html}</div>"
    st.markdown(
        f"<div class='proto-hero {safe_text(theme)}{no_side}'><div class='proto-hero-grid'>"
        f"<div><div class='proto-hero-kicker'>{safe_text(kicker)}</div>"
        f"<div class='proto-hero-title'>{safe_text(title)}</div>"
        f"<div class='proto-hero-desc'>{safe_text(desc)}</div></div>{side}</div></div>",
        unsafe_allow_html=True,
    )


def render_proto_summary(items: list[tuple[str, str]]) -> None:
    html_items = "".join(
        f"<div class='proto-mini'><div class='k'>{safe_text(label)}</div><div class='v'>{safe_text(value)}</div></div>"
        for label, value in items
    )
    st.markdown(f"<div class='proto-summary'>{html_items}</div>", unsafe_allow_html=True)


def render_proto_steps(title: str, desc: str, steps: list[tuple[str, str, str]], theme: str = "highlight") -> None:
    step_html = "".join(
        f"<div class='proto-step'><div class='step'>{safe_text(step)}</div>"
        f"<div class='title'>{safe_text(name)}</div><div class='desc'>{safe_text(body)}</div></div>"
        for step, name, body in steps
    )
    st.markdown(
        f"<div class='proto-section {safe_text(theme)}'><h3>{safe_text(title)}</h3><p>{safe_text(desc)}</p>"
        f"<div class='proto-steps'>{step_html}</div></div>",
        unsafe_allow_html=True,
    )


def render_proto_buttons() -> str:
    return (
        "<div class='proto-buttons'>"
        "<span class='proto-button blue'>开始执行</span>"
        "<span class='proto-button green'>填写结果</span>"
        "<span class='proto-button red'>标记未完成</span>"
        "<span class='proto-button orange'>同步下周</span>"
        "</div>"
    )


def render_proto_task(
    index: int,
    task_type: str,
    title: str,
    desc: str,
    owner: str,
    deadline: str,
    status: str,
    source: str = "",
    evidence: str = "",
    main: bool = False,
    orange: bool = False,
    show_buttons: bool = True,
) -> None:
    classes = ["proto-task"]
    if main:
        classes.append("main")
    num_class = "proto-num orange" if orange else "proto-num"
    link = ""
    if source:
        link = f"<div class='proto-link-box'><span class='proto-pill blue'>{safe_text(source)}</span></div>"
    buttons = render_proto_buttons() if show_buttons else ""
    st.markdown(
        f"<div class='{' '.join(classes)}'><div class='proto-task-grid'>"
        f"<div><div class='proto-task-left'><div class='{num_class}'>{index:02d}</div>"
        f"<div><div class='proto-task-type'>{safe_text(task_type)}</div><h3>{safe_text(title)}</h3>"
        f"<p>{safe_text(desc)}</p></div></div>{buttons}{link}</div>"
        f"<div class='proto-side'>"
        f"<span class='proto-pill'>负责人：{safe_text(owner)}</span>"
        f"<span class='proto-pill green'>时限：{safe_text(deadline)}</span>"
        f"<span class='proto-pill blue'>状态：{safe_text(status)}</span>"
        f"<span class='proto-pill orange'>验收证据：{safe_text(evidence or '执行结果 / 数据截图')}</span>"
        f"</div></div></div>",
        unsafe_allow_html=True,
    )


def render_smart_status_flow() -> None:
    steps = [
        ("1", "未开始", "计划已生成"),
        ("2", "执行中", "已开始操作"),
        ("3", "待决策", "等待实时数据"),
        ("4", "已完成-有效", "达到正确标准"),
        ("5", "已完成-无效", "做了但未达标"),
        ("6", "未完成/结转", "同步到下周"),
    ]
    step_html = "".join(
        f"<div class='smart-status-card'><div class='smart-status-dot'>{safe_text(no)}</div>"
        f"<div class='smart-status-title'>{safe_text(title)}</div>"
        f"<div class='smart-status-desc'>{safe_text(desc)}</div></div>"
        for no, title, desc in steps
    )
    examples = ["实际消耗：¥168", "追投ROI：5.3", "新增订单：7单", "退款率：6.5%", "证据：追投报告截图", "系统判断：已完成-有效"]
    example_html = "".join(f"<div class='smart-example-chip'>{safe_text(item)}</div>" for item in examples)
    st.markdown(
        "<div class='smart-status-panel'>"
        "<h3>动作执行状态如何改变</h3>"
        "<p>采用“人工确认 + 系统校验”。运营/老板先点击开始执行，执行后填写结果；系统根据正确标准判断为有效、无效、未完成或结转下周，并同步影响7日计划与周复盘。</p>"
        "<div class='smart-action-row'>"
        "<span class='smart-action-pill blue'>开始执行</span>"
        "<span class='smart-action-pill green'>填写结果</span>"
        "<span class='smart-action-pill red'>标记未完成</span>"
        "<span class='smart-action-pill orange'>同步下周</span>"
        "</div>"
        f"<div class='smart-status-grid'>{step_html}</div>"
        "<div class='smart-status-bottom'>"
        "<div class='smart-note-box'><h4>如何界定“完成”</h4>"
        "<p>不是点了按钮就算完成，而是必须满足：动作已执行、结果已填写、有验收证据、系统或人工判断是否达标，并记录下一步。</p></div>"
        f"<div class='smart-note-box'><h4>结果录入示例</h4><div class='smart-example-grid'>{example_html}</div></div>"
        "</div></div>",
        unsafe_allow_html=True,
    )


def render_smart_task_card(
    index: int,
    task_id: Any,
    task_type: str,
    title: str,
    desc: str,
    owner: str,
    deadline: str,
    status: str,
    source: str = "",
    evidence: str = "",
    main: bool = False,
    orange: bool = False,
) -> None:
    card_class = "smart-task-card main" if main else "smart-task-card"
    num_class = "smart-task-no orange" if orange else "smart-task-no"
    source_html = f"<span class='smart-source-chip'>来源7日目标：{safe_text(source)}</span>" if source else ""
    st.markdown(
        f"<div class='{card_class}'><div class='smart-task-grid'>"
        "<div>"
        f"<div class='smart-task-main'><div class='{num_class}'>{index:02d}</div><div>"
        f"<div class='smart-task-type'>{safe_text(task_type)}</div>{source_html}"
        f"<h3 class='smart-task-title'>{safe_text(title)}</h3>"
        f"<p class='smart-task-desc'>{safe_text(desc)}</p></div></div>"
        "</div>"
        "<div class='smart-task-side'>"
        f"<span class='smart-side-chip'>负责人：{safe_text(owner)}</span>"
        f"<span class='smart-side-chip green'>时限：{safe_text(deadline)}</span>"
        f"<span class='smart-side-chip blue'>状态：{safe_text(status)}</span>"
        f"<span class='smart-side-chip orange'>验收证据：{safe_text(evidence or '执行结果 / 数据截图')}</span>"
        "</div></div></div>",
        unsafe_allow_html=True,
    )


def render_proto_table(title: str, note: str = "", actions: list[str] | None = None) -> None:
    action_html = ""
    if actions:
        action_html = "<div class='proto-actions-row'>" + "".join(
            f"<span class='proto-button {safe_text(color)}'>{safe_text(text)}</span>"
            for text, color in zip(actions, ["blue", "green", "orange", "red"])
        ) + "</div>"
    st.markdown(
        f"<div class='proto-table-card'><div class='proto-table-head'><div><h3>{safe_text(title)}</h3>"
        f"<p>{safe_text(note)}</p></div>{action_html}</div>",
        unsafe_allow_html=True,
    )


def close_proto_card() -> None:
    st.markdown("</div>", unsafe_allow_html=True)


def render_action_cards(actions: list[dict[str, str]]) -> None:
    color_cycle = ["blue", "green", "orange"]
    cards = []
    for idx, action in enumerate(actions, start=1):
        color = action.get("color") or color_cycle[(idx - 1) % len(color_cycle)]
        chips = "".join(
            f"<span class='chip {safe_text(chip.get('class', 'condition'))}'>{safe_text(chip.get('text'))}</span>"
            for chip in action.get("chips", [])
        )
        cards.append(
            f"<div class='action-card'>"
            f"<div class='action-no {safe_text(color)}'>{idx}</div>"
            f"<div><div class='action-title'>{safe_text(action.get('title'))}</div>"
            f"<p class='action-desc'>{safe_text(action.get('desc'))}</p>"
            f"<div class='chips'>{chips}</div></div></div>"
        )
    st.markdown(f"<div class='action-list'>{''.join(cards)}</div>", unsafe_allow_html=True)


def render_focus_task(index: int, task_type: str, title: str, desc: str, owner: str, status: str, due: str = "", source: str = "", main: bool = False) -> None:
    icon_class = "high" if main or index == 1 else "mid"
    main_class = " main-focus" if main else ""
    side = [
        f"<span class='focus-badge blue'>{safe_text(owner or '未分配')}</span>",
        f"<span class='focus-badge orange'>{safe_text(due or '今日')}</span>",
        f"<span class='focus-badge green'>{safe_text(status or '待执行')}</span>",
    ]
    source_html = f"<span class='source-chip'>{safe_text(source)}</span>" if source else ""
    st.markdown(
        f"<div class='focus-task{main_class}'>"
        f"<div class='focus-left'><div class='focus-no {icon_class}'>{index}</div>"
        f"<div><div class='focus-type'>{safe_text(task_type)}</div><h3>{safe_text(title)}</h3>"
        f"<p>{safe_text(desc)}</p>{source_html}</div></div>"
        f"<div class='focus-side'>{''.join(side)}</div></div>",
        unsafe_allow_html=True,
    )


def render_import_card(title: str, body: str, meta: list[tuple[str, str]], purple: bool = False) -> None:
    meta_html = "".join(
        f"<div class='import-meta-item'><div class='label'>{safe_text(k)}</div><div class='value'>{safe_text(v)}</div></div>"
        for k, v in meta
    )
    klass = "import-card purple" if purple else "import-card"
    upload_class = "upload-box purple" if purple else "upload-box"
    st.markdown(
        f"<div class='{klass}'><h3>{safe_text(title)}</h3><p>{safe_text(body)}</p>"
        f"<div class='import-meta'>{meta_html}</div>"
        f"<div class='{upload_class}'><div class='title'>上传导入</div><div class='hint'>选择文件后点击下方按钮完成本次分析导入</div></div></div>",
        unsafe_allow_html=True,
    )


def render_import_card_content(title: str, body: str, meta: list[tuple[str, str]], purple: bool = False) -> None:
    meta_html = "".join(
        f"<div class='import-meta-item'><div class='label'>{safe_text(k)}</div><div class='value'>{safe_text(v)}</div></div>"
        for k, v in meta
    )
    st.markdown(
        f"<h3 style='margin:0 0 12px;color:#0f172a;font-size:22px;font-weight:950'>{safe_text(title)}</h3>"
        f"<p style='margin:0 0 16px;color:#475569;line-height:1.7'>{safe_text(body)}</p>"
        f"<div class='import-meta'>{meta_html}</div>",
        unsafe_allow_html=True,
    )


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
        accent_map = {
            "accent-blue": "blue",
            "accent-teal": "green",
            "accent-gold": "orange",
            "accent-rose": "amber",
        }
        accent = accent_map.get(item.get("accent", "accent-blue"), item.get("accent", "blue"))
        cards.append(
            f"<div class='metric-card {accent}'>"
            f"<div class='label'>{safe_text(item.get('label'))}</div>"
            f"<div class='value'>{safe_text(item.get('value'))}</div>"
            f"<div class='note'>{safe_text(item.get('hint') or item.get('note'))}</div>"
            f"</div>"
        )
    st.markdown(f"<div class='metric-grid'>{''.join(cards)}</div>", unsafe_allow_html=True)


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


def rule_parameter_df() -> pd.DataFrame:
    rows = []
    default_product_row = default_product()
    product_overrides = {
        "customer_price": float(default_product_row.get("actual_price") or default_product_row.get("sale_price") or 126),
        "product_cost": float(default_product_row.get("product_cost") or 50),
        "freight_insurance": float(default_product_row.get("freight_insurance") or 3),
        "shipping_fee": float(default_product_row.get("shipping_fee") or 3),
        "platform_rate": float(default_product_row.get("platform_rate") or 0.05),
    }
    for item in DEFAULT_RULE_PARAMETERS:
        key = item["key"]
        default_value = product_overrides.get(key, item["value"])
        saved = get_setting(f"rule_param_{key}", str(default_value))
        rows.append(
            {
                "参数": item["parameter"],
                "数值": parse_number(saved) if parse_number(saved) is not None else default_value,
                "单位": item["unit"],
                "说明": item["description"],
                "_key": key,
            }
        )
    return pd.DataFrame(rows)


def rule_param_value(key: str, default: float = 0.0) -> float:
    row = rule_parameter_df()
    if row.empty:
        return default
    match = row[row["_key"] == key]
    if match.empty:
        return default
    value = parse_number(match.iloc[0]["数值"])
    return float(default if value is None else value)


def core_rules_df() -> pd.DataFrame:
    saved = get_setting("core_rules_json", "")
    if saved:
        try:
            rows = json.loads(saved)
            if isinstance(rows, list) and rows:
                return pd.DataFrame(rows)
        except Exception:
            pass
    return pd.DataFrame(DEFAULT_CORE_RULES)


def save_rule_parameters(edited: pd.DataFrame) -> None:
    for _, row in edited.iterrows():
        key = str(row.get("_key") or "").strip()
        if not key:
            continue
        value = parse_number(row.get("数值"))
        if value is None:
            value = 0
        set_setting(f"rule_param_{key}", value)


def save_core_rules(edited: pd.DataFrame) -> None:
    columns = ["rule_id", "trigger_condition", "execution_action", "purpose"]
    rows = []
    for _, row in edited.iterrows():
        rule_id = str(row.get("规则ID") or row.get("rule_id") or "").strip()
        if not rule_id:
            continue
        rows.append(
            {
                "rule_id": rule_id,
                "trigger_condition": str(row.get("触发条件") or row.get("trigger_condition") or "").strip(),
                "execution_action": str(row.get("执行动作") or row.get("execution_action") or "").strip(),
                "purpose": str(row.get("目的") or row.get("purpose") or "").strip(),
            }
        )
    if not rows:
        rows = DEFAULT_CORE_RULES
    set_setting("core_rules_json", json.dumps(rows, ensure_ascii=False))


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
    status = status_text(df["order_status"])
    text = status + " " + aftersale
    return text.str.contains("退款成功|待退货|待收退货|已完成后退款|退货|退款", na=False)


def closed_cancel_mask_from_orders(df: pd.DataFrame) -> pd.Series:
    status = status_text(df["order_status"])
    aftersale = status_text(df["aftersale_status"])
    return status.str.contains("已关闭", na=False) & aftersale.isin(["", "-", "nan", "None"])


def shipped_mask_from_orders(df: pd.DataFrame) -> pd.Series:
    shipped_dt = clean_datetime_series(df["shipped_at"])
    status = status_text(df["order_status"])
    return shipped_dt.notna() | status.str.contains("已发货|已完成|待收货", na=False)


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


def save_realtime_snapshot(uploaded_file: Any, values: dict[str, Any]) -> int:
    now = datetime.now().isoformat(timespec="seconds")
    batch_id = create_analysis_batch(f"实时截图 {date.today()}", "每日中午实时投放截图与人工指标")
    screenshot_name = getattr(uploaded_file, "name", "") if uploaded_file is not None else ""
    screenshot_path = ""
    if uploaded_file is not None:
        upload_dir = APP_DIR / "uploads" / "realtime"
        upload_dir.mkdir(parents=True, exist_ok=True)
        safe_name = re.sub(r"[^\w\u4e00-\u9fff.-]+", "_", screenshot_name)
        screenshot_path = str(upload_dir / f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{safe_name}")
        with open(screenshot_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
    with connect() as conn:
        cur = conn.execute(
            """
            insert into realtime_snapshots (
                batch_id, snapshot_date, screenshot_name, screenshot_path, input_time,
                today_spend, current_roi, net_gmv, orders, refund_rate_realtime,
                budget_progress, boost_status_summary, manual_notes
            ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                batch_id,
                str(values.get("snapshot_date") or date.today()),
                screenshot_name,
                screenshot_path,
                now,
                float(values.get("today_spend") or 0),
                float(values.get("current_roi") or 0),
                float(values.get("net_gmv") or 0),
                float(values.get("orders") or 0),
                float(values.get("refund_rate_realtime") or 0),
                float(values.get("budget_progress") or 0),
                str(values.get("boost_status_summary") or ""),
                str(values.get("manual_notes") or ""),
            ),
        )
        return int(cur.lastrowid)


def latest_realtime_snapshot() -> dict[str, Any] | None:
    df = read_table("select * from realtime_snapshots order by input_time desc, id desc limit 1")
    if df.empty:
        return None
    return df.iloc[0].to_dict()


def mvp_material_level(row: pd.Series | dict[str, Any]) -> str:
    spend = float(row.get("spend") or 0)
    net_roi = float(row.get("net_roi") or 0)
    net_orders = float(row.get("net_orders") or 0)
    refund = float(row.get("refund_rate") or 0)
    if spend < 50 or net_orders < 1:
        return "样本不足"
    if refund > 0.20:
        return "D级高退款"
    if net_roi >= 5 and spend >= 200 and net_orders >= 2 and refund <= 0.15:
        return "S级强素材"
    if net_roi >= 4.6 and spend >= 100 and refund <= 0.15:
        return "A级可追"
    if net_roi >= 3.68:
        return "B级观察"
    return "C级低效"


def material_diagnosis_df(materials: pd.DataFrame | None = None) -> pd.DataFrame:
    df = latest_materials() if materials is None else materials.copy()
    if df.empty:
        return pd.DataFrame()
    df = df.copy()
    df["mvp_level"] = df.apply(mvp_material_level, axis=1)
    problem_map = {
        "S级强素材": "强素材已验证，可重点追投并拆解复刻。",
        "A级可追": "ROI进入可追区，可小额追投并观察退款。",
        "B级观察": "达到保守观察线，暂不放大预算。",
        "C级低效": "消耗后ROI低于底线，不主动追投。",
        "D级高退款": "退款风险偏高，需排查承诺、尺码和人群。",
        "样本不足": "样本不足，继续观察，不生成强动作。",
    }
    action_map = {
        "S级强素材": "重点追投 / 生成3条复刻脚本",
        "A级可追": "小额追投50-100元 / 复刻观察",
        "B级观察": "自然跑量观察，补足样本",
        "C级低效": "不追投，重剪前3秒和成交理由",
        "D级高退款": "停止追投，优化承诺和售后风险表达",
        "样本不足": "继续观察",
    }
    df["problem_diagnosis"] = df["mvp_level"].map(problem_map)
    df["suggested_action"] = df["mvp_level"].map(action_map)
    df["source_weekly_goal"] = df["mvp_level"].map(
        lambda x: "W02 素材复刻" if x in {"S级强素材", "A级可追"} else ("W01 追投闭环" if x in {"C级低效", "D级高退款"} else "W03 利润控制")
    )
    return df


def boost_reviews_df() -> pd.DataFrame:
    controls = latest_controls()
    if controls.empty:
        return pd.DataFrame()
    df = controls.copy()
    if "date" in df.columns:
        # 千川导出常用“全部”作为追投任务汇总行；没有该值时保留全部行。
        summary = df[df["date"].astype(str).str.contains("全部", na=False)]
        if not summary.empty:
            df = summary.copy()
    def judge(row: pd.Series) -> str:
        roi = float(row.get("net_roi") or row.get("pay_roi") or 0)
        orders = float(row.get("orders") or 0)
        spend = float(row.get("spend") or 0)
        refund = float(row.get("refund_rate") or 0)
        if roi >= 5 and orders >= 5 and refund <= 0.10:
            return "强成功"
        if roi >= 4.6 and orders >= 2 and refund <= 0.15:
            return "边缘有效"
        if spend < 50 or orders == 0:
            return "待观察" if spend < 80 else "失败"
        return "失败"
    df["system_judgement"] = df.apply(judge, axis=1)
    df["next_rule"] = df["system_judgement"].map(
        {
            "强成功": "可二次追投100-150元，继续验证边际ROI。",
            "边缘有效": "保守延长观察，不直接放大全域预算。",
            "待观察": "补足消耗样本后再判断。",
            "失败": "停止二次追投，沉淀失败条件。",
        }
    )
    return df


def default_weekly_goals() -> list[dict[str, Any]]:
    return [
        {"id": "W01", "goal_type": "追投闭环", "owner": "老板/运营", "goal_summary": "本周至少完成5次追投复盘，强成功率≥40%。", "success_metric": "追投记录数≥5；成功率≥40%", "progress": 0.62, "evidence": "追投复盘沉淀表"},
        {"id": "W02", "goal_type": "素材复刻", "owner": "剪辑", "goal_summary": "拆解S/A级素材，产出5条复刻素材并上线测试。", "success_metric": "5条复刻；1条进入A级以上", "progress": 0.35, "evidence": "素材ID / 上线日期 / 数据"},
        {"id": "W03", "goal_type": "利润控制", "owner": "老板", "goal_summary": "每日记录ROI、退款率、预估利润，周末形成利润结论。", "success_metric": "每日利润记录；周复盘1次", "progress": 0.7, "evidence": "盈亏计算记录"},
        {"id": "W04", "goal_type": "预算纪律", "owner": "老板/运营", "goal_summary": "严格执行先追素材再加全域，违规放量次数为0。", "success_metric": "全域加预算前必须满足ROI≥4.6", "progress": 0.8, "evidence": "今日SMART执行记录"},
        {"id": "W05", "goal_type": "周复盘沉淀", "owner": "老板/运营", "goal_summary": "输出本周有效经验、失败经验和下周计划草案。", "success_metric": "更新至少3条规则", "progress": 0.45, "evidence": "周复盘看板"},
    ]


def _smart_metric(row: pd.Series, key: str, default: float = 0) -> float:
    value = row.get(key)
    try:
        if value is None or pd.isna(value):
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def smart_task_presentation(row: pd.Series) -> dict[str, str]:
    task_type = str(row.get("task_type") or "今日动作")
    material_id = str(row.get("material_id") or "").strip()
    short_material = f"素材ID：{material_id}。" if material_id else ""
    target_roi = 4.0
    net_roi = _smart_metric(row, "net_roi")
    orders = _smart_metric(row, "net_orders")
    refund_rate = _smart_metric(row, "refund_rate")
    spend = _smart_metric(row, "spend")

    if task_type == "追投":
        title = f"追投素材 ROI {net_roi:.2f}，高于全域 4.42，新增钱应优先给强素材" if net_roi else "追投素材已进入可追区，新增钱应优先给强素材"
        desc = (
            "让当前200元/12小时追投继续跑，14:30重点看追投消耗是否达到160-200、追投ROI是否仍≥5、订单是否≥6、"
            "1小时退款率是否≤10%。如果达标，说明强素材仍能吃量；如果消耗80-100无新增订单，则停止二次追投。"
        )
        return {
            "task_type": "素材追投观察",
            "source_goal": "W01 追投闭环",
            "owner": "运营",
            "status": str(row.get("status") or "待执行"),
            "sort": "10",
            "title": f"问题反馈：{title}",
            "desc": desc,
        }

    if task_type == "停止追投":
        title = f"退款风险偏高，先停止追投并补充承诺、尺码和人群说明。{short_material}"
        desc = "不要继续放量；先排查退货原因，把材质、版型、尺码、适用人群说清楚，再做降退款版本。下一次验证以退款率≤15%为准。"
        return {
            "task_type": "高退款风险处理",
            "source_goal": "W01 追投闭环",
            "owner": str(row.get("owner") or "运营"),
            "status": str(row.get("status") or "待决策"),
            "sort": "20",
            "title": f"问题反馈：{title}",
            "desc": desc,
        }

    if task_type == "素材池处理":
        title = f"消耗已经没有产出，不再复用这个素材。{short_material}"
        desc = "停止继续投放，把失败原因记录到素材池；除非重新剪出明确卖点和成交理由，否则不再进入追投候选。"
        return {
            "task_type": "素材池处理",
            "source_goal": "W02 素材复刻",
            "owner": str(row.get("owner") or "运营"),
            "status": str(row.get("status") or "待执行"),
            "sort": "40",
            "title": f"问题反馈：{title}",
            "desc": desc,
        }

    if task_type == "重剪":
        if spend > 0 and orders > 0 and net_roi > 0:
            title = f"有一定数据但未达到目标，建议优化前3秒、镜头顺序和成交理由。{short_material}"
            desc = f"新版素材上线后次日净ROI≥{target_roi:.1f}，点击率不低于当前均值。当前参考：消耗¥{spend:.0f}、ROI {net_roi:.2f}、订单{orders:.0f}、退款率{refund_rate:.1%}。"
        else:
            title = f"保留在素材池，不直接删除；用相同卖点复刻替代素材。{short_material}"
            desc = f"产出1条替代素材，目标净ROI≥{target_roi:.1f}。先复刻卖点、场景和成交理由，不急着扩大预算。"
        return {
            "task_type": "重剪",
            "source_goal": "W02 素材复刻",
            "owner": "剪辑",
            "status": str(row.get("status") or "待执行"),
            "sort": "30",
            "title": f"问题反馈：{title}",
            "desc": desc,
        }

    action = str(row.get("action") or row.get("action_summary") or "完成今日动作并记录结果。")
    smart_goal = str(row.get("smart_goal") or row.get("success_standard") or "执行后填写结果和证据。")
    return {
        "task_type": task_type,
        "source_goal": str(row.get("source_goal") or "7日计划"),
        "owner": str(row.get("owner") or "未分配"),
        "status": str(row.get("status") or "待执行"),
        "sort": "90",
        "title": f"问题反馈：{action}",
        "desc": smart_goal,
    }


def smart_actions_df() -> pd.DataFrame:
    latest_material_id = latest_material_import_id() or 0
    tasks = read_table(
        """
        select * from tasks
        where task_date=? or source_import_id=?
        order by updated_at desc, created_at desc, id desc
        """,
        (str(date.today()), int(latest_material_id)),
    )
    if tasks.empty:
        tasks = read_table("select * from tasks order by updated_at desc, created_at desc, id desc")
    if not tasks.empty:
        out = tasks.copy()
        material_metrics = latest_materials()
        if not material_metrics.empty:
            metric_cols = [
                "material_id", "net_roi", "net_orders", "refund_rate", "spend", "layer",
                "advice", "smart_goal", "task_type", "owner",
            ]
            metric_cols = [col for col in metric_cols if col in material_metrics.columns]
            material_metrics = material_metrics[metric_cols].drop_duplicates(subset=["material_id"], keep="first")
            rename_map = {
                "smart_goal": "material_smart_goal",
                "task_type": "material_task_type",
                "owner": "material_owner",
            }
            material_metrics = material_metrics.rename(columns=rename_map)
            out = out.merge(material_metrics, on="material_id", how="left")
        presentations = out.apply(smart_task_presentation, axis=1)
        out["display_task_type"] = presentations.map(lambda item: item["task_type"])
        out["source_goal"] = presentations.map(lambda item: item["source_goal"])
        out["display_owner"] = presentations.map(lambda item: item["owner"])
        out["display_status"] = presentations.map(lambda item: item["status"])
        out["display_sort"] = presentations.map(lambda item: item["sort"])
        out["action_summary"] = presentations.map(lambda item: item["title"])
        out["success_standard"] = presentations.map(lambda item: item["desc"])
        out["deadline"] = out["due_at"]
        out = out.sort_values(["display_sort", "due_at", "id"], ascending=[True, True, False])
        return out
    rows = [
        {"id": "D01", "owner": "老板/运营", "task_type": "余额 / 预算保障", "status": "待执行", "source_goal": "W04 预算纪律", "action_summary": "保障原预算和追投任务正常消耗，不把充值理解成全域放量。", "success_standard": "计划不因余额不足暂停。", "deadline": "今日 12:30", "material_name": "", "material_id": ""},
        {"id": "D02", "owner": "运营", "task_type": "素材追投观察", "status": "待执行", "source_goal": "W01 追投闭环", "action_summary": "观察当前追投素材是否仍有效，达标才考虑二次追投。", "success_standard": "消耗≥160、ROI≥5、订单≥6、退款率≤10%。", "deadline": "今日 14:30", "material_name": "", "material_id": ""},
        {"id": "D03", "owner": "剪辑", "task_type": "复刻脚本", "status": "待执行", "source_goal": "W02 素材复刻", "action_summary": "拆解S/A级素材前3秒、场景和成交理由，产出复刻脚本。", "success_standard": "至少1条复刻脚本可拍摄。", "deadline": "今日 18:00", "material_name": "", "material_id": ""},
        {"id": "D04", "owner": "老板", "task_type": "全域加预算判断", "status": "待执行", "source_goal": "W04 预算纪律", "action_summary": "晚高峰判断是否小额加全域预算。", "success_standard": "全域ROI≥4.6且退款率≤15%才执行。", "deadline": "今日 20:00", "material_name": "", "material_id": ""},
    ]
    out = pd.DataFrame(rows)
    out["due_at"] = out["deadline"]
    out["action"] = out["action_summary"]
    out["smart_goal"] = out["success_standard"]
    out["note"] = ""
    out["evidence"] = ""
    out["review_result"] = ""
    return out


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
    shipped_mask = shipped_mask_from_orders(aligned)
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
    shipped_refund_mask = shipped_mask & refund_mask
    unshipped_refund_mask = (~shipped_mask) & refund_mask
    shipped_settled_mask = shipped_mask & (confirmed_kept_mask | refund_mask)

    qty_all = aligned["quantity"].fillna(1).clip(lower=0).sum()
    shipped_settled_qty = aligned.loc[shipped_settled_mask, "quantity"].fillna(1).clip(lower=0).sum()
    shipped_refund_qty = aligned.loc[shipped_refund_mask, "quantity"].fillna(1).clip(lower=0).sum()
    unshipped_refund_qty = aligned.loc[unshipped_refund_mask, "quantity"].fillna(1).clip(lower=0).sum()
    refund_rate = float(shipped_refund_qty / shipped_settled_qty) if shipped_settled_qty else 0.0
    refund_rate = min(max(refund_rate, 0), 0.95)

    settled_qty = aligned.loc[settled_mask, "quantity"].fillna(1).clip(lower=0).sum()
    settled_loss_qty = aligned.loc[loss_mask, "quantity"].fillna(1).clip(lower=0).sum()
    loss_rate = refund_rate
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
    actual_refund_qty = aligned.loc[shipped_refund_mask, "quantity"].fillna(1).clip(lower=0).sum()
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
        "unshipped_refund_qty": float(unshipped_refund_qty),
        "shipped_settled_qty": float(shipped_settled_qty),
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
                    "label": "已发货退货率",
                    "value": fmt_pct(model["refund_rate"]),
                    "hint": f"已发货退货 {fmt_number(model['actual_refund_qty'], 0)} 件",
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
                f"<div class='ops-note'>已发货退货率：{model['loss_rate']:.1%}，仅用已发货且结果确定订单推算状态未确定订单。"
                f"周期内已识别已发货退货/退款 {model['actual_refund_qty']:.0f} 件，未发货退款 {model.get('unshipped_refund_qty', 0):.0f} 件，关闭未发货 {model['closed_cancel_qty']:.0f} 件。</div></div>",
                unsafe_allow_html=True,
            )
        else:
            q4.metric("已发货退货", f"{model['actual_refund_qty']:,.0f}")
            q5.metric("关闭未发货", f"{model['closed_cancel_qty']:,.0f}")
            st.markdown(
                f"<div class='ops-band'><div class='ops-title'>计算口径</div>"
                f"<div class='ops-note'>周期内已识别已发货退货/退款 {model['actual_refund_qty']:.0f} 件，未发货退款 {model.get('unshipped_refund_qty', 0):.0f} 件，关闭未发货 {model['closed_cancel_qty']:.0f} 件；"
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
                "只有状态未确定订单会进入预估；预估比例只取已发货且结果确定订单的退货率。未发货退款不计入已发货退货率。"
            )
        else:
            st.info("本次订单表均按确定状态处理，测算结果来自实际订单数据；未发货退款不计入已发货退货率，没有成熟期截止或最近10天预估。")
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


def material_task_due(task_type: str, now: datetime | None = None) -> datetime:
    base = now or datetime.now()
    if task_type == "追投":
        return base.replace(hour=14, minute=30, second=0, microsecond=0)
    if task_type in {"重剪", "停止追投"}:
        return base.replace(hour=18, minute=0, second=0, microsecond=0)
    return base.replace(hour=18, minute=30, second=0, microsecond=0)


def sync_material_tasks(import_id: int | None = None) -> dict[str, int]:
    materials = material_diagnosis_df()
    if materials.empty:
        return {"inserted": 0, "updated": 0}
    if import_id is None:
        latest_id = latest_material_import_id()
        if latest_id is not None:
            import_id = latest_id
    if import_id is not None and "import_id" in materials.columns:
        materials = materials[materials["import_id"].astype(int) == int(import_id)]
    now = datetime.now()
    inserted = 0
    updated = 0
    with connect() as conn:
        for _, row in materials.iterrows():
            task_type = str(row.get("task_type") or "")
            if not task_type or task_type == "观察":
                continue
            material_id = str(row.get("material_id") or "").strip()
            if not material_id:
                continue
            due = material_task_due(task_type, now)
            owner = "剪辑" if task_type == "重剪" else (row.get("owner") or "老板/运营")
            action = f"{row.get('advice') or row.get('suggested_action') or ''} 素材ID：{material_id}。"
            existing = conn.execute(
                """
                select id from tasks
                where material_id=? and task_type=? and status in ('待执行','进行中','待验证','逾期')
                order by id desc limit 1
                """,
                (material_id, task_type),
            ).fetchone()
            payload = (
                str(date.today()),
                row.get("product_name"),
                material_id,
                row.get("material_name"),
                task_type,
                owner,
                row.get("smart_goal") or "",
                action,
                due.isoformat(timespec="minutes"),
                int(row.get("import_id") or import_id or 0),
                now.isoformat(timespec="seconds"),
            )
            if existing:
                conn.execute(
                    """
                    update tasks
                    set task_date=?, product_name=?, material_name=?, owner=?, smart_goal=?,
                        action=?, due_at=?, source_import_id=?, updated_at=?
                    where id=?
                    """,
                    (
                        payload[0],
                        payload[1],
                        payload[3],
                        payload[5],
                        payload[6],
                        payload[7],
                        payload[8],
                        payload[9],
                        payload[10],
                        int(existing["id"]),
                    ),
                )
                updated += 1
            else:
                conn.execute(
                    """
                    insert into tasks (
                        task_date, product_name, material_id, material_name, task_type, owner,
                        smart_goal, action, due_at, status, source_import_id, created_at, updated_at
                    ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, '待执行', ?, ?, ?)
                    """,
                    payload + (now.isoformat(timespec="seconds"),),
                )
                inserted += 1
    return {"inserted": inserted, "updated": updated}


def ensure_latest_material_tasks_synced() -> dict[str, int]:
    latest_id = latest_material_import_id()
    if latest_id is None:
        return {"inserted": 0, "updated": 0}
    latest_task = read_table("select max(source_import_id) as source_import_id from tasks")
    current = int(latest_task.iloc[0]["source_import_id"] or 0) if not latest_task.empty else 0
    if current >= int(latest_id):
        return {"inserted": 0, "updated": 0}
    return sync_material_tasks(latest_id)


def format_deadline(value: Any) -> str:
    text = str(value or "").strip()
    if not text:
        return "今日"
    parsed = pd.to_datetime(text, errors="coerce")
    if pd.isna(parsed):
        return text.replace("T", " ")
    if parsed.date() == date.today():
        return f"今日 {parsed.strftime('%H:%M')}"
    return parsed.strftime("%Y-%m-%d %H:%M")


def update_task(task_id: int, status: str, note: str, evidence: str) -> None:
    execute(
        "update tasks set status=?, note=?, evidence=?, updated_at=? where id=?",
        (status, note, evidence, datetime.now().isoformat(timespec="seconds"), task_id),
    )


def apply_task_quick_action(task_id: int, action: str) -> None:
    df = read_table("select * from tasks where id=?", (task_id,))
    if df.empty:
        return
    task = df.iloc[0]
    note = str(task.get("note") or "")
    evidence = str(task.get("evidence") or "")
    now_text = datetime.now().strftime("%m-%d %H:%M")
    if action == "start":
        update_task(task_id, "进行中", note or f"{now_text} 已开始执行。", evidence)
    elif action == "incomplete":
        update_task(task_id, "未完成", (note + f"\n{now_text} 标记未完成，等待补充原因。").strip(), evidence)
    elif action == "next_week":
        update_task(task_id, "未完成/结转", (note + f"\n{now_text} 已同步到下周计划候选。").strip(), evidence)


def render_smart_result_form(task: pd.Series) -> None:
    task_id = int(task["id"])
    with st.form(f"smart_result_{task_id}"):
        st.markdown("<div class='smart-result-panel'><b>填写执行结果</b></div>", unsafe_allow_html=True)
        c1, c2 = st.columns([1, 2])
        status = c1.selectbox("结果状态", ["待验证", "已验证有效", "无效", "已完成"], key=f"result_status_{task_id}")
        evidence = c2.text_input("验收证据", value=str(task.get("evidence") or "执行结果 / 数据截图"), key=f"result_evidence_{task_id}")
        note = st.text_area("结果说明", value=str(task.get("note") or ""), key=f"result_note_{task_id}", height=80)
        b1, b2 = st.columns([1, 5])
        if b1.form_submit_button("保存结果"):
            update_task(task_id, status, note, evidence)
            st.session_state.pop("smart_result_task_id", None)
            st.success("结果已保存")
            st.rerun()
        if b2.form_submit_button("取消"):
            st.session_state.pop("smart_result_task_id", None)
            st.rerun()


def render_smart_task_controls(task: pd.Series, main: bool = False) -> None:
    task_id = int(task["id"])
    bar_key = f"smart_action_bar_main_{task_id}" if main else f"smart_action_bar_{task_id}"
    with st.container(key=bar_key):
        c1, c2, c3, c4 = st.columns([1.0, 1.0, 1.28, 1.05], gap="small")
        if c1.button("开始执行", key=f"smart_start_{task_id}"):
            apply_task_quick_action(task_id, "start")
            st.session_state["task_action_notice"] = "已开始执行，任务状态更新为进行中。"
            st.rerun()
        if c2.button("填写结果", key=f"smart_result_open_{task_id}"):
            st.session_state["smart_result_task_id"] = task_id
            st.rerun()
        if c3.button("标记未完成", key=f"smart_incomplete_{task_id}"):
            apply_task_quick_action(task_id, "incomplete")
            st.session_state["task_action_notice"] = "已标记未完成。"
            st.rerun()
        if c4.button("同步下周", key=f"smart_next_week_{task_id}"):
            apply_task_quick_action(task_id, "next_week")
            st.session_state["task_action_notice"] = "已同步到下周计划候选。"
            st.rerun()


def render_week_goal_card(index: int, goal: dict[str, Any], linked: pd.DataFrame) -> None:
    linked_chips = ""
    if linked.empty:
        linked_chips = "<span class='proto-pill blue'>待生成</span>"
    else:
        linked_chips = "".join(
            f"<span class='proto-pill blue'>{safe_text(row['id'])} {safe_text(row['task_type'])}</span>"
            for _, row in linked.head(6).iterrows()
        )
    num_class = "week-goal-no orange" if index in {3, 4} else "week-goal-no"
    deadline = f"{date.today().strftime('%m-%d')} ~ {(date.today() + timedelta(days=6)).strftime('%m-%d')}"
    st.markdown(
        f"<div class='week-goal-card'><div class='week-goal-grid'>"
        f"<div class='week-goal-main'><div class='{num_class}'>{index:02d}</div><div>"
        f"<div class='week-goal-type'>目标类型：{safe_text(goal['goal_type'])}</div>"
        f"<h3 class='week-goal-title'>本周核心问题：{safe_text(goal['goal_summary'])}</h3>"
        f"<p class='week-goal-desc'>正确结果是本周至少完成对应目标，并留下可复盘证据。验收标准：{safe_text(goal['success_metric'])}</p>"
        f"<div class='week-linked-row'><span class='week-linked-label'>拆解今日动作</span>{linked_chips}</div>"
        f"</div></div>"
        f"<div class='week-side'>"
        f"<span class='proto-pill'>负责人：{safe_text(goal['owner'])}</span>"
        f"<span class='proto-pill green'>时限：{safe_text(deadline)}</span>"
        f"<span class='proto-pill blue'>状态：进度：{goal['progress']:.0%} | 进行中</span>"
        f"<span class='proto-pill orange'>验收证据：{safe_text(goal['evidence'])}</span>"
        f"</div></div></div>",
        unsafe_allow_html=True,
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
    render_page_header(
        "数据导入",
        "统一上传素材Excel、调控/追投Excel和每日中午实时截图，所有诊断、计划与复盘都读取最新导入记录。",
        "导入模式 | 上传分析",
    )
    render_proto_banner("当前页面：数据导入模块。这里统一上传素材投放Excel和调控/追投Excel；素材诊断与追投复盘都从最新导入记录读取。")
    render_proto_hero(
        "cyan",
        "导入主线",
        "先导入数据，再由各模块读取分析结果",
        "数据导入模块只负责接收、校验、清洗和保存导入记录；素材诊断读取最新素材投放数据，追投复盘读取最新调控/追投数据。订单表和手工推广费用保留在盈亏计算中，避免和日常分析导入混在一起。",
    )

    batch_name = f"导入记录 {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    batch_note = ""

    render_section_title("本次上传", "重点操作区")
    col_a, col_b = st.columns(2)
    with col_a:
        with st.container(border=True):
            render_import_card_content(
                "素材投放 Excel 导入",
                "用于素材诊断模块，自动识别素材等级、问题、下一步动作，并同步到7日计划和今日SMART。",
                [("必需字段", "素材ID、日期、消耗、净ROI、订单、退款率"), ("输出模块", "素材诊断 / 今日SMART / 周复盘")],
            )
            st.markdown("<div class='batch-upload-zone'>", unsafe_allow_html=True)
            uploaded_material = st.file_uploader("上传导入", type=["xlsx", "csv"], key="upload_material", help="选择素材投放 Excel 后点击下方按钮完成本次分析导入。")
            st.markdown("</div>", unsafe_allow_html=True)
            if st.button("导入素材并生成诊断", type="primary", disabled=uploaded_material is None, use_container_width=True):
                try:
                    batch_id = create_analysis_batch(batch_name, "素材投放数据导入")
                    import_id = import_material_file(uploaded_material, uploaded_material.name, batch_id)
                    sync_result = sync_material_tasks(import_id)
                    st.success(
                        f"素材数据已导入：文件 #{import_id}。"
                        f"已同步今日SMART动作：新增 {sync_result['inserted']} 条，更新 {sync_result['updated']} 条。"
                    )
                    st.rerun()
                except Exception as exc:
                    st.error(f"素材导入失败：{exc}")
    with col_b:
        with st.container(border=True):
            render_import_card_content(
                "调控 / 追投 Excel 导入",
                "用于追投复盘沉淀模块，自动分析每次追投的消耗、订单、ROI、退款率和系统判定。",
                [("必需字段", "调控任务ID、消耗、净成交、ROI、退款率"), ("输出模块", "追投复盘 / 7日计划 / 周复盘")],
                purple=True,
            )
            st.markdown("<div class='batch-upload-zone purple'>", unsafe_allow_html=True)
            uploaded_control = st.file_uploader("上传导入", type=["xlsx", "csv"], key="upload_control", help="选择调控 / 追投 Excel 后点击下方按钮完成本次分析导入。")
            st.markdown("</div>", unsafe_allow_html=True)
            if st.button("导入追投并生成复盘", type="primary", disabled=uploaded_control is None, use_container_width=True):
                try:
                    batch_id = create_analysis_batch(batch_name, "调控追投数据导入")
                    import_id = import_control_file(uploaded_control, uploaded_control.name, batch_id)
                    st.success(f"追投数据已导入：文件 #{import_id}。请到“追投复盘”查看结果。")
                    st.rerun()
                except Exception as exc:
                    st.error(f"追投导入失败：{exc}")

    render_proto_steps(
        "导入数据如何流向各业务模块",
        "素材诊断和追投复盘不再单独手动录入，而是读取这里的导入记录。用户在每日中午上传Excel后，系统自动生成诊断结果和计划建议。",
        [
            ("STEP 01", "上传Excel", "选择素材表或追投调控表"),
            ("STEP 02", "字段校验", "检查必需字段是否存在，识别日期与数值信息"),
            ("STEP 03", "生成导入记录", "保存原始文件和清洗后的数据"),
            ("STEP 04", "模块读取分析", "素材诊断/追投复盘读取最新记录"),
            ("STEP 05", "同步计划复盘", "自动更新今日SMART、7日目标和周复盘"),
        ],
    )
    render_proto_summary(
        [
            ("素材诊断读取素材记录", "material_import"),
            ("追投复盘读取调控记录", "boost_import"),
            ("计划与复盘读取分析结果", "analysis_result"),
        ]
    )
    render_section_title("每日中午实时截图与人工指标", "今日SMART输入")
    with st.container(border=True):
        snap_col, metric_col = st.columns([1, 1.25])
        with snap_col:
            render_import_card_content(
                "实时投放截图导入",
                "当天完整Excel有延迟，中午截图是今日SMART的关键输入。第一版不做OCR，先上传截图并手工录入核心指标。",
                [("支持格式", "PNG / JPG / JPEG"), ("输出模块", "老板驾驶舱 / 今日SMART")],
            )
            st.markdown("<div class='batch-upload-zone realtime'>", unsafe_allow_html=True)
            screenshot = st.file_uploader("上传实时投放截图", type=["png", "jpg", "jpeg"], key="realtime_screenshot", help="上传中午实时投放截图，作为今日判断证据。")
            st.markdown("</div>", unsafe_allow_html=True)
            snapshot_date = st.date_input("数据日期", value=date.today(), key="snapshot_date")
        with metric_col:
            st.markdown(
                "<div class='realtime-input-panel'><div class='realtime-input-title'>实时指标录入</div>"
                "<div class='realtime-input-note'>录入截图中最关键的经营指标，保存后老板驾驶舱和今日SMART会读取最新结果。</div>",
                unsafe_allow_html=True,
            )
            m1, m2, m3 = st.columns(3)
            today_spend = m1.number_input("今日消耗", min_value=0.0, step=100.0, key="rt_spend")
            current_roi = m2.number_input("当前净ROI", min_value=0.0, step=0.1, key="rt_roi")
            net_gmv = m3.number_input("净成交金额", min_value=0.0, step=100.0, key="rt_gmv")
            m4, m5, m6 = st.columns(3)
            orders = m4.number_input("订单数", min_value=0.0, step=1.0, key="rt_orders")
            refund_rate_realtime = m5.number_input("实时退款率", min_value=0.0, max_value=1.0, step=0.01, key="rt_refund")
            budget_progress = m6.number_input("预算消耗进度", min_value=0.0, max_value=1.0, step=0.05, key="rt_budget")
            boost_status_summary = st.text_input("追投任务实时表现", key="rt_boost_summary")
            manual_notes = st.text_area("人工备注", key="rt_notes")
            st.markdown("</div>", unsafe_allow_html=True)
        if st.button("保存实时截图指标并同步今日SMART", disabled=screenshot is None, type="primary", use_container_width=True):
            snapshot_id = save_realtime_snapshot(
                screenshot,
                {
                    "snapshot_date": snapshot_date,
                    "today_spend": today_spend,
                    "current_roi": current_roi,
                    "net_gmv": net_gmv,
                    "orders": orders,
                    "refund_rate_realtime": refund_rate_realtime,
                    "budget_progress": budget_progress,
                    "boost_status_summary": boost_status_summary,
                    "manual_notes": manual_notes,
                },
            )
            st.success(f"实时截图指标已保存：#{snapshot_id}。老板驾驶舱和今日SMART会读取最新指标。")
            st.rerun()

    imports = read_table("select id, kind, source_name, imported_at, row_count from imports order by imported_at desc, id desc limit 20")
    with st.expander("查看最近导入文件明细"):
        st.dataframe(imports, use_container_width=True, hide_index=True)


def page_products() -> None:
    render_page_header(
        "规则和配置",
        "配置放后面，日常不优先看；但所有动作必须服从规则库，防止执行跑偏。",
        "参数配置与规则库",
    )
    render_proto_hero(
        "cyan",
        "配置主线",
        "参数先统一，动作再判断",
        "这里统一维护商品成本、盈亏测算参数、ROI分层线、追投/加预算规则和复盘沉淀要求。老板驾驶舱、盈亏计算、今日SMART和周复盘都应该围绕这些规则做判断。",
    )

    st.markdown("**参数配置**")
    st.caption("截图中的参数表统一放在这里。商品相关参数会优先读取默认商品配置，其他阈值保存到系统设置。")
    params = rule_parameter_df()
    edited_params = st.data_editor(
        params.drop(columns=["_key"], errors="ignore"),
        use_container_width=True,
        hide_index=True,
        num_rows="fixed",
        column_config={
            "数值": st.column_config.NumberColumn("数值", format="%.4f"),
            "单位": st.column_config.TextColumn("单位"),
            "说明": st.column_config.TextColumn("说明"),
        },
        key="rule_params_editor",
    )
    edited_params["_key"] = params["_key"].values
    if st.button("保存参数配置", type="primary"):
        save_rule_parameters(edited_params)
        st.success("参数配置已保存。老板驾驶舱会读取最新阈值。")
        st.rerun()

    st.markdown("**核心规则库**")
    st.caption("所有今日SMART动作、追投复盘和周复盘沉淀，都应回到这张规则表。")
    rules = core_rules_df().rename(
        columns={
            "rule_id": "规则ID",
            "trigger_condition": "触发条件",
            "execution_action": "执行动作",
            "purpose": "目的",
        }
    )
    edited_rules = st.data_editor(
        rules,
        use_container_width=True,
        hide_index=True,
        num_rows="dynamic",
        key="core_rules_editor",
    )
    c1, c2 = st.columns([1, 3])
    if c1.button("保存核心规则"):
        save_core_rules(edited_rules)
        st.success("核心规则库已保存。")
        st.rerun()
    if c2.button("恢复默认规则"):
        set_setting("core_rules_json", json.dumps(DEFAULT_CORE_RULES, ensure_ascii=False))
        st.success("已恢复默认核心规则。")
        st.rerun()

    st.markdown("**商品成本配置**")
    st.caption("原商品配置模块已整合到这里。盈亏计算仍使用默认商品的成本、快递费、运费险、平台扣点等字段。")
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


def page_boss_dashboard() -> None:
    render_page_header(
        "老板驾驶舱",
        "把明面数据翻译成盈利判断、问题定位和今日动作。首页只回答：赚不赚钱、问题是什么、今天做什么。",
        str(snapshot_time := (latest_realtime_snapshot() or {}).get("input_time") or "未录入实时截图"),
    )
    snapshot = latest_realtime_snapshot()
    materials = material_diagnosis_df()
    boost = boost_reviews_df()
    orders = latest_orders()

    today_spend = float(snapshot.get("today_spend") or 0) if snapshot else float(materials["spend"].fillna(0).sum() if not materials.empty else 0)
    current_roi = float(snapshot.get("current_roi") or 0) if snapshot else float((materials["net_revenue"].fillna(0).sum() / materials["spend"].fillna(0).sum()) if not materials.empty and materials["spend"].fillna(0).sum() else 0)
    net_gmv = float(snapshot.get("net_gmv") or 0) if snapshot else float(materials["net_revenue"].fillna(0).sum() if not materials.empty else 0)
    realtime_refund = float(snapshot.get("refund_rate_realtime") or 0) if snapshot else float(materials["refund_rate"].fillna(0).mean() if not materials.empty else 0)
    roi_floor = 3.68
    roi_watch = rule_param_value("roi_watch_line", 4.2)
    small_boost_line = rule_param_value("small_boost_line", 4.6)
    stable_boost_line = rule_param_value("stable_boost_line", 5.0)
    long_refund = rule_param_value("final_refund_rate", 0.329)
    kept_revenue = net_gmv * (1 - long_refund)
    estimated_profit = kept_revenue - today_spend
    decision = "追素材，不急追全域" if current_roi >= roi_watch else "保守观察，先控成本"
    if current_roi >= stable_boost_line:
        decision = "优先追强素材，可小额延续"
    elif current_roi < roi_floor:
        decision = "不追投，先排查低效流量"

    profit_abs = abs(estimated_profit)
    profit_low = max(0, profit_abs - 100)
    profit_high = profit_abs + 100
    if estimated_profit >= 0:
        profit_display = f"+￥{profit_low:,.0f} ~ +￥{profit_high:,.0f}"
        profit_title = "结论：今天预估盈利为正"
        profit_tone = "今天仍然有利润空间，但不属于激进放量区。"
    else:
        profit_display = f"-￥{profit_low:,.0f} ~ -￥{profit_high:,.0f}"
        profit_title = "结论：今天盈利风险偏高"
        profit_tone = "优先控制消耗，先排查低效流量和高退款素材。"

    issues = []
    issues.append("全域 ROI 有利润，但未达到全域放量启动线，现在不适合直接放大全域预算。" if current_roi < small_boost_line else "全域 ROI 已进入可追区，但新增预算仍应优先给已验证强素材。")
    issues.append("实时退货率较低，但近40天退货率仍偏高，今天可追投，但仍需保守放量。" if realtime_refund <= 0.15 else "实时退货率偏高，先排查素材承诺、人群和落地承接，暂缓放量。")
    if not materials.empty:
        strong_count = int(materials["mvp_level"].isin(["S级强素材", "A级可追"]).sum())
        issues.append(f"追投素材 ROI 明显高于全域 ROI：强素材有效，弱流量拖累整体，可追/可复刻素材 {strong_count} 条。")
    if not boost.empty:
        success_count = int(boost["system_judgement"].isin(["强成功", "边缘有效"]).sum())
        issues.append(f"本批追投 {len(boost)} 条，其中有效 {success_count} 条，需要继续沉淀成功条件。")

    actions = smart_actions_df().head(3)
    action_colors = ["", "green", "orange"]
    action_html = []
    for idx, (_, action) in enumerate(actions.iterrows(), start=1):
        color = action_colors[idx - 1] if idx - 1 < len(action_colors) else ""
        action_html.append(
            f"<div class='boss-v2-action'>"
            f"<div class='boss-v2-action-no {safe_text(color)}'>{idx:02d}</div>"
            f"<div><div class='boss-v2-action-title'>{safe_text(action.get('action_summary') or action.get('task_type'))}</div>"
            f"<div class='boss-v2-action-desc'>{safe_text(action.get('success_standard') or action.get('action') or '')}</div>"
            f"<div class='boss-v2-chips'>"
            f"<span class='boss-v2-chip owner'>负责人：{safe_text(action.get('owner'))}</span>"
            f"<span class='boss-v2-chip time'>时限：{safe_text(action.get('deadline'))}</span>"
            f"<span class='boss-v2-chip condition'>条件：{safe_text(action.get('task_type'))}</span>"
            f"</div></div></div>"
        )

    issue_html = "".join(
        f"<div class='boss-v2-issue'><div class='boss-v2-tag'>问题 {idx:02d}</div><div class='boss-v2-issue-text'>{safe_text(issue)}</div></div>"
        for idx, issue in enumerate(issues[:3], start=1)
    )
    actions_block = "".join(action_html) or "<div class='boss-v2-issue'><div class='boss-v2-issue-text'>暂无必须执行动作。请先导入素材或追投数据生成 SMART 动作。</div></div>"

    st.markdown(
        f"""
<div class="boss-v2">
  <div class="boss-v2-hero">
    <div class="boss-v2-hero-card blue">
      <div class="boss-v2-eyebrow">今日总判断</div>
      <div class="boss-v2-judgement">{safe_text(decision)}</div>
      <div class="boss-v2-hero-note">当前强素材追投 ROI 明显高于全域 ROI，新增预算应优先给有效素材，而不是整体放大全域。</div>
    </div>
    <div class="boss-v2-hero-card green">
      <div class="boss-v2-eyebrow">今日预估盈利</div>
      <div class="boss-v2-profit">{safe_text(profit_display)}</div>
      <div class="boss-v2-hero-note">基于今日净成交金额、近40天退货率、当前成本模型估算</div>
    </div>
  </div>
  <div class="boss-v2-kpis">
    <div class="boss-v2-kpi sky"><div class="boss-v2-kpi-label">今日消耗</div><div class="boss-v2-kpi-value">{fmt_money(today_spend)}</div><div class="boss-v2-kpi-note">今日广告总花费</div></div>
    <div class="boss-v2-kpi lavender"><div class="boss-v2-kpi-label">净成交ROI</div><div class="boss-v2-kpi-value">{current_roi:.2f}</div><div class="boss-v2-kpi-note">未到全域放量线</div></div>
    <div class="boss-v2-kpi mint"><div class="boss-v2-kpi-label">净成交金额</div><div class="boss-v2-kpi-value">{fmt_money(net_gmv)}</div><div class="boss-v2-kpi-note">剔除退款后的成交金额</div></div>
    <div class="boss-v2-kpi peach"><div class="boss-v2-kpi-label">实时退货率</div><div class="boss-v2-kpi-value">{fmt_pct(realtime_refund)}</div><div class="boss-v2-kpi-note">当日短期退款健康</div></div>
    <div class="boss-v2-kpi cream"><div class="boss-v2-kpi-label">近40天退货率</div><div class="boss-v2-kpi-value">{fmt_pct(long_refund)}</div><div class="boss-v2-kpi-note">长期退货率偏高</div></div>
  </div>
  <div class="boss-v2-main">
    <div class="boss-v2-column">
      <div class="boss-v2-panel">
        <div class="boss-v2-panel-head"><div class="boss-v2-panel-title">今天赚不赚钱</div><div class="boss-v2-panel-meta">系统自动判断</div></div>
        <div class="boss-v2-profit-box">
          <div class="boss-v2-profit-title">{safe_text(profit_title)}</div>
          <div class="boss-v2-profit-number">{safe_text(profit_display)}</div>
          <div class="boss-v2-copy">依据：当前净ROI <strong>{current_roi:.2f}</strong>，底线 <strong>{roi_floor:.2f}</strong>，小额追投线 <strong>{small_boost_line:.2f}</strong>；实时退货率 <strong>{fmt_pct(realtime_refund)}</strong>，考虑近40天真实退货率后，{safe_text(profit_tone)}</div>
        </div>
      </div>
      <div class="boss-v2-panel">
        <div class="boss-v2-panel-head"><div class="boss-v2-panel-title">数据反馈了什么问题</div><div class="boss-v2-panel-meta">弱化展示，只保留判断要点</div></div>
        <div class="boss-v2-issue-list">{issue_html}</div>
      </div>
    </div>
    <div class="boss-v2-column">
      <div class="boss-v2-panel">
        <div class="boss-v2-panel-head"><div class="boss-v2-panel-title">今天必须执行哪些动作</div><div class="boss-v2-panel-meta">首页最重要的 3 个动作</div></div>
        <div class="boss-v2-actions">{actions_block}</div>
        <div class="boss-v2-dont">
          <div class="boss-v2-dont-title">今天不该做什么</div>
          <ul>
            <li>不直接放大全域预算</li>
            <li>不追低 ROI 素材</li>
            <li>不因短时高点冲动放量</li>
          </ul>
        </div>
      </div>
    </div>
  </div>
</div>
        """,
        unsafe_allow_html=True,
    )


def page_profit() -> None:
    render_page_header(
        "盈亏计算",
        "集中处理订单/退款表、推广费用和真实利润测算，尽量保留原有核算口径。",
        "订单盈亏专用",
    )

    st.markdown("**订单表与推广费**")
    uploaded_order = st.file_uploader("上传订单/退款表（可单独上传，用于计算盈亏）", type=["xlsx", "csv"], key="profit_order_upload")
    if st.button("导入订单表并刷新盈亏", type="primary", disabled=uploaded_order is None):
        try:
            batch_id = create_analysis_batch(f"盈亏计算 {datetime.now().strftime('%Y-%m-%d %H:%M')}", "订单表用于盈亏计算")
            order_id = import_order_file(uploaded_order, uploaded_order.name, batch_id)
            st.success(f"订单表已导入：#{order_id}，盈亏计算将使用最新订单表。")
            st.rerun()
        except Exception as exc:
            st.error(f"订单表导入失败：{exc}")

    orders = latest_orders()
    df = latest_materials()

    if orders.empty:
        st.warning("请先上传订单/退款表。盈亏计算以订单表支付日期为核算周期。")
        return

    source = profit_ad_spend_source(orders)
    order_start = source["order_start"]
    order_end = source["order_end"]
    if order_start is None or order_end is None:
        st.warning("订单表已导入，但支付时间无法识别，暂不能计算盈亏。")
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
            f"素材表：{material_text}。请在这里录入该订单周期对应的推广费用。"
        )
        manual_fee = st.number_input(
            f"手动推广费用（对应订单周期：{order_start.date()} 至 {order_end.date()}）",
            value=float(source["manual_fee"]),
            min_value=0.0,
            step=100.0,
        )
        if st.button("保存推广费并重新计算"):
            set_setting("manual_ad_spend", manual_fee)
            st.success("推广费已保存，盈亏计算会使用这个费用。")
            st.rerun()
        source["ad_spend"] = float(manual_fee)
        source["ready"] = manual_fee > 0
        if not source["ready"]:
            st.info("请输入推广费用后再查看完整盈亏结果。")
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


def page_materials() -> None:
    render_page_header(
        "素材诊断",
        "读取数据导入模块中的素材Excel数据，自动诊断素材等级、问题和下一步计划，并同步到7日计划与今日SMART。",
        "数据来源 | 千川素材投放数据",
    )
    df = material_diagnosis_df()
    if df.empty:
        st.info("请先在“数据导入”上传素材投放Excel。")
        return
    render_proto_hero(
        "purple",
        "素材诊断主线",
        "素材诊断不是看素材表，而是自动生成“问题 → 动作 → 计划同步”",
        "本模块读取数据导入模块中的素材投放数据，自动计算素材消耗、净ROI、订单、退款率，并把素材分为可追、观察、低效、高退款、样本不足。诊断结果会同步到7日计划「素材复刻 / 追投闭环」，同时更新今日SMART的实时动作。",
    )

    total_spend = df["spend"].fillna(0).sum()
    total_net = df["net_revenue"].fillna(0).sum()
    total_orders = df["net_orders"].fillna(0).sum()
    level_counts = df["mvp_level"].value_counts().to_dict()
    kpis = [
        ("素材总数", fmt_number(len(df), 0)),
        ("总消耗", fmt_money(total_spend)),
        ("净成交金额", fmt_money(total_net)),
        ("聚合净ROI", f"{(total_net / total_spend if total_spend else 0):.2f}"),
        ("可追/可复刻", f"{level_counts.get('S级强素材', 0) + level_counts.get('A级可追', 0)}条"),
        ("低效/高退款", f"{level_counts.get('C级低效', 0) + level_counts.get('D级高退款', 0)}条"),
    ]
    st.markdown(
        "<div class='material-kpi-grid'>"
        + "".join(f"<div class='proto-mini'><div class='k'>{safe_text(k)}</div><div class='v'>{safe_text(v)}</div></div>" for k, v in kpis)
        + "</div>",
        unsafe_allow_html=True,
    )
    render_proto_steps(
        "导入后系统如何更新计划",
        "周计划以周为单位固定方向，每日计划根据导入数据实时更新。素材数据导入后，系统不会改变本周方向，但会动态调整今日要追谁、复刻谁、不追谁。",
        [
            ("STEP 01", "导入素材Excel", "读取素材ID、消耗、净ROI、订单、退款率"),
            ("STEP 02", "自动诊断等级", "按S/A/B/C/D和样本不足分层，识别问题"),
            ("STEP 03", "同步今日SMART", "实时生成追投、复刻、淘汰、观察动作"),
            ("STEP 04", "影响周计划进度", "更新素材复制候选池、追投对象池和周复盘证据"),
        ],
        "purple",
    )
    sync_items = [
        ("同步到7日计划", "素材复刻 / 追投闭环"),
        ("同步到今日SMART", "实时更新"),
        ("同步到周复盘", "证据沉淀"),
    ]
    st.markdown(
        "<div class='material-sync-grid'>"
        + "".join(f"<div class='proto-mini'><div class='k'>{safe_text(k)}</div><div class='v'>{safe_text(v)}</div></div>" for k, v in sync_items)
        + "</div>",
        unsafe_allow_html=True,
    )

    view = df.copy()
    if "mvp_level" in view.columns:
        level_order = {
            "S级强素材": 0,
            "A级可追": 1,
            "B级观察": 2,
            "C级低效": 3,
            "D级高退款": 4,
            "样本不足": 5,
        }
        view["_level_order"] = view["mvp_level"].map(level_order).fillna(9)
        view = view.sort_values(["_level_order", "spend"], ascending=[True, False]).drop(columns=["_level_order"])
    table = pd.DataFrame(
        {
            "素材ID": view.get("material_id", pd.Series(dtype=str)).astype(str),
            "素材名称": view.get("material_name", pd.Series(dtype=str)).astype(str),
            "消耗": view.get("spend", pd.Series(dtype=float)).fillna(0).map(lambda x: f"¥{float(x):,.0f}"),
            "净ROI": view.get("net_roi", pd.Series(dtype=float)).fillna(0).map(lambda x: f"{float(x):.2f}"),
            "订单": view.get("net_orders", pd.Series(dtype=float)).fillna(0).map(lambda x: f"{float(x):,.0f}"),
            "退款率": view.get("refund_rate", pd.Series(dtype=float)).fillna(0).map(lambda x: f"{float(x):.2%}"),
            "等级": view.get("mvp_level", pd.Series(dtype=str)).astype(str),
            "问题诊断": view.get("problem_diagnosis", pd.Series(dtype=str)).astype(str),
            "下一步计划": view.get("suggested_action", pd.Series(dtype=str)).astype(str),
        }
    )
    render_proto_table("素材诊断结果 Top / 风险清单", "重点看等级、问题诊断和下一步计划。")
    rows = []
    for _, row in table.head(80).iterrows():
        level = str(row["等级"])
        level_class = "strong" if level.startswith(("S", "A")) else "low" if level.startswith(("C", "D")) else "watch"
        rows.append(
            "<tr>"
            f"<td>{safe_text(row['素材ID'])}</td>"
            f"<td class='material-name' title='{safe_text(row['素材名称'])}'>{safe_text(row['素材名称'])}</td>"
            f"<td>{safe_text(row['消耗'])}</td>"
            f"<td>{safe_text(row['净ROI'])}</td>"
            f"<td>{safe_text(row['订单'])}</td>"
            f"<td>{safe_text(row['退款率'])}</td>"
            f"<td><span class='material-level-pill {level_class}'>{safe_text(level)}</span></td>"
            f"<td class='diagnosis' title='{safe_text(row['问题诊断'])}'>{safe_text(row['问题诊断'])}</td>"
            f"<td class='next-plan' title='{safe_text(row['下一步计划'])}'>{safe_text(row['下一步计划'])}</td>"
            "</tr>"
        )
    st.markdown(
        "<div class='material-result-table-wrap'><table class='material-result-table'>"
        "<thead><tr><th>素材ID</th><th>素材名称</th><th>消耗</th><th>净ROI</th><th>订单</th><th>退款率</th><th>等级</th><th>问题诊断</th><th>下一步计划</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table></div>",
        unsafe_allow_html=True,
    )
    close_proto_card()


def page_boost_review() -> None:
    render_page_header(
        "追投复盘沉淀",
        "读取调控/追投Excel批次，自动判断成功、边缘有效、失败或待观察，并沉淀到周目标和周复盘。",
        "导入来源 | 千川调控数据 Excel",
    )
    render_proto_hero(
        "blue",
        "追投复盘升级",
        "追投复盘从“手动填表”升级为“导入调控数据自动分析”",
        "你每天或每周从千川导出调控数据后，系统只读取日期=全部的任务汇总行，自动生成追投复盘记录，并同步更新今日SMART动作状态、7日计划进度和周复盘成功率。",
    )
    render_proto_steps(
        "导入流程",
        "上传千川调控Excel后，系统按任务ID去重，提取汇总行，自动判定成功/失败/边缘有效，并生成复盘数据。",
        [
            ("STEP 01", "上传调控excel", "用户上传千川导出的调控任务数据"),
            ("STEP 02", "系统清洗去重", "只取日期=全部汇总行，按调控任务ID去重"),
            ("STEP 03", "自动判定结果", "根据ROI、订单、退款率判断成功/失败/边缘有效"),
            ("STEP 04", "同步计划复盘", "更新7日计划、今日SMART状态和周复盘指标"),
        ],
        "green",
    )
    df = boost_reviews_df()
    if df.empty:
        st.info("请先在“数据导入”上传调控 / 追投 Excel。")
        return
    total_spend = df["spend"].fillna(0).sum()
    total_net = df["net_revenue"].fillna(0).sum()
    total_orders = df["orders"].fillna(0).sum()
    roi = total_net / total_spend if total_spend else 0
    judgement_counts = df["system_judgement"].value_counts().to_dict()
    strong_rate = judgement_counts.get("强成功", 0) / len(df)
    render_proto_summary(
        [
            ("本次导入任务", f"{len(df)}条"),
            ("总消耗", fmt_money(total_spend)),
            ("净成交金额", fmt_money(total_net)),
            ("聚合净ROI", f"{roi:.2f}"),
            ("强成功率", fmt_pct(strong_rate)),
        ]
    )
    render_proto_steps(
        "字段映射与判定规则",
        "系统会把千川字段自动映射到复盘字段，不需要手动填写实际消耗、订单、ROI、退款率。",
        [
            ("调控任务名称", "→ 追投任务名称 / 动作日期", "作为复盘主记录"),
            ("调控任务ID", "→ 复盘唯一ID / 对象ID", "用于去重和关联"),
            ("调控消耗", "→ 实际消耗", "判断是否达到观察样本"),
            ("调控净成交ROI", "→ 系统判定核心指标", "ROI≥5、订单≥2、退款≤15%为成功"),
            ("关联7日目标", "→ W01 追投闭环", "同步周计划进度"),
            ("验证证据", "→ 原始调控Excel", "周复盘可追溯"),
        ],
    )
    render_proto_table("本次自动生成的追投复盘记录", "系统自动判断成功、边缘有效、失败和下一步规则。", ["导入Excel", "系统分析", "同步到计划"])
    columns = ["control_name", "control_id", "control_status", "spend", "orders", "net_revenue", "net_roi", "refund_rate", "system_judgement", "next_rule"]
    columns = [col for col in columns if col in df.columns]
    st.dataframe(df[columns], use_container_width=True, hide_index=True)
    render_proto_steps(
        "导入数据如何驱动周计划和周复盘",
        "导入后的追投数据会自动成为7日计划与周复盘的证据，而不是靠手工填写。",
        [
            ("STEP 01", "导入调控Excel", "系统生成追投复盘导入表"),
            ("STEP 02", "更新周目标", "W01追投闭环记录数、成功率自动更新"),
            ("STEP 03", "回写今日动作", "相关今日SMART动作状态自动变更"),
            ("STEP 04", "进入周复盘", "成功条件、失败原因进入周复盘和规则库"),
        ],
        "green",
    )


def page_week_plan() -> None:
    render_page_header(
        "7日 SMART 计划",
        "先有7日计划，再拆今日计划；周复盘直接看这里的完成结果和验收证据。",
        f"周期 | {date.today()} ~ {(date.today() + timedelta(days=6))}",
    )
    ensure_latest_material_tasks_synced()
    goals = default_weekly_goals()
    actions = smart_actions_df()
    done_rate = 0.0
    render_proto_hero(
        "indigo",
        "本周主线",
        "建立“追投-复刻-利润-预算-复盘”闭环",
        "7日计划管方向，今日SMART管执行。今天的随机动作可以有，但必须服务本周目标；周复盘时直接看这些周目标是否完成、证据是否充分、经验是否沉淀。",
        [
            ("本周目标", f"{len(goals)}项"),
            ("当前进度", f"{done_rate:.0%}"),
            ("拆解关系", "7日 → 今日"),
            ("复盘依据", "证据 + 状态"),
        ],
    )
    render_proto_summary(
        [
            ("本周核心问题", "强素材能赚钱，但追投不稳定"),
            ("周计划状态", f"{len(goals)}项已启动"),
            ("执行原则", "先追素材，再加全域"),
            ("周复盘方式", "看完成率 + 看证据"),
        ]
    )
    goals_df = pd.DataFrame(goals)
    for owner_name, owner_goals in goals_df.groupby("owner", sort=False):
        linked_count = 0
        for _, goal_row in owner_goals.iterrows():
            linked_count += len(actions[actions["source_goal"].astype(str).str.contains(str(goal_row["id"]), na=False)])
        st.markdown(
            f"<div class='week-owner-section'><div class='week-owner-head'>"
            f"<div class='week-owner-title'>负责人：{safe_text(owner_name)}</div>"
            f"<div class='week-owner-meta'>7日目标 {len(owner_goals)} 项｜拆解今日动作 {linked_count} 项</div>"
            f"</div></div>",
            unsafe_allow_html=True,
        )
        for idx, (_, goal_row) in enumerate(owner_goals.iterrows(), start=1):
            goal = goal_row.to_dict()
            linked = actions[actions["source_goal"].astype(str).str.contains(goal["id"], na=False)]
            render_week_goal_card(idx, goal, linked)


def page_tasks() -> None:
    render_page_header(
        "今日 SMART 计划",
        "先看数据反馈的问题，再看今天必须做什么；每个动作只保留一句核心执行标准。",
        f"计划日期 | {date.today()}",
    )
    notice = st.session_state.pop("task_action_notice", "")
    if notice:
        st.success(notice)
    ensure_latest_material_tasks_synced()
    tasks = smart_actions_df()
    render_proto_hero(
        "navy",
        "今日主线",
        "先解决“强素材有效，但全域不够强”的问题",
        "今天不是盲目加预算，而是围绕已经验证有效的追投素材继续验证边际转化；达标再小额延续，不达标就停止，所有结果沉淀到复盘表。",
        [("今日正确标准", "追投ROI ≥ 5"), ("风险线", "退款率 ≤15%")],
    )
    render_proto_summary(
        [
            ("核心问题", "强素材有效，全域仍弱"),
            ("今日动作数量", f"{len(tasks)}项"),
            ("执行重点", "追素材，不急追全域"),
            ("复盘要求", "每个动作必须有结果"),
        ]
    )
    render_smart_status_flow()
    task_view = tasks.head(20).copy()
    task_view["owner_group"] = task_view.apply(lambda row: str(row.get("display_owner") or row.get("owner") or "未分配"), axis=1)
    for owner_name, owner_tasks in task_view.groupby("owner_group", sort=False):
        open_count = int(owner_tasks["status"].astype(str).isin(["待执行", "进行中", "待验证", "逾期", "未完成", "未完成/结转"]).sum())
        st.markdown(
            f"<div class='smart-owner-section'><div class='smart-owner-head'>"
            f"<div class='smart-owner-title'>负责人：{safe_text(owner_name)}</div>"
            f"<div class='smart-owner-meta'>今日任务 {len(owner_tasks)} 项｜未完成 {open_count} 项</div>"
            f"</div></div>",
            unsafe_allow_html=True,
        )
        for idx, (_, task) in enumerate(owner_tasks.iterrows(), start=1):
            due_text = format_deadline(task.get("deadline") or task.get("due_at") or "今日")
            render_smart_task_card(
                idx,
                task.get("id"),
                str(task.get("display_task_type") or task.get("task_type") or "今日动作"),
                str(task.get("action_summary") or task.get("action") or "问题反馈：完成今日动作并记录结果。"),
                str(task.get("success_standard") or task.get("smart_goal") or "执行后填写消耗、ROI、订单、退款率和证据。"),
                str(task.get("display_owner") or task.get("owner") or "未分配"),
                due_text,
                str(task.get("display_status") or task.get("status") or "待执行"),
                source=str(task.get("source_goal") or "7日计划"),
                evidence=str(task.get("evidence") or "执行结果 / 数据截图"),
                main=False,
                orange=idx >= 3,
            )
            render_smart_task_controls(task, main=False)
            if st.session_state.get("smart_result_task_id") == int(task["id"]):
                render_smart_result_form(task)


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
    render_page_header(
        "周复盘",
        "周一上午复盘本周盈亏、7日目标完成情况，并把未完成任务同步到下周计划。",
        "复盘时间 | 周一 10:00",
    )
    orders = latest_orders()
    profit = None
    if not orders.empty:
        source = profit_ad_spend_source(orders)
        if source["order_start"] is not None and source["order_end"] is not None:
            profit = order_profit_model(orders, float(source["ad_spend"]), source["order_start"], source["order_end"])
    boost = boost_reviews_df()
    actions = smart_actions_df()
    goals = default_weekly_goals()
    estimated_profit = float(profit.get("profit") or 0) if profit else 0
    ad_spend = float(profit.get("ad_spend") or 0) if profit else 0
    net_sales = float(profit.get("estimated_sales") or 0) if profit else 0
    refund_rate = float(profit.get("refund_rate") or 0) if profit else 0
    render_proto_summary(
        [
            ("本周盈亏总判断", f"预估盈利 {fmt_money(estimated_profit)}"),
            ("本周消耗", fmt_money(ad_spend)),
            ("周净ROI", f"{(net_sales / ad_spend if ad_spend else 0):.2f}"),
            ("净成交金额", fmt_money(net_sales)),
            ("1小时退款率", fmt_pct(refund_rate)),
        ]
    )
    render_proto_hero(
        "green",
        "周复盘总判断",
        "先看盈亏，再看7日目标完成质量",
        "周复盘不只看ROI，更看每个7日目标是否完成、证据是否齐全、哪些动作有效、哪些该砍，以及未完成目标如何同步到下周。",
        [
            ("7日目标完成率", "42%"),
            ("追投成功率", "50%"),
            ("需同步下周", "2项"),
            ("新增经验", "3条"),
        ],
    )

    st.markdown("**按7日目标复盘**")
    for goal in goals:
        linked = actions[actions["source_goal"].astype(str).str.contains(goal["id"], na=False)]
        total = len(linked)
        done = int(linked["status"].astype(str).str.contains("已完成|已验证有效", na=False).sum()) if total else 0
        completion = done / total if total else goal["progress"]
        render_proto_task(
            int(re.sub(r"\D", "", str(goal["id"])) or 1),
            goal["goal_type"],
            goal["goal_summary"],
            f"本周证据：{goal['evidence']}。做得好的事和未完成原因会进入下周计划。",
            goal["owner"],
            "本周",
            f"完成率 {completion:.0%} | {'继续下周优化' if completion < 1 else '保留规则'}",
            source=f"目标：{goal['success_metric']}",
            evidence=goal["evidence"],
            main=completion < 0.7,
            orange=completion < 0.4,
            show_buttons=False,
        )
    if not boost.empty:
        st.markdown("**追投规则沉淀**")
        st.dataframe(boost[["control_name", "control_id", "spend", "orders", "net_roi", "refund_rate", "system_judgement", "next_rule"]], use_container_width=True, hide_index=True)
    render_proto_steps(
        "复盘结束后，一键开启下周计划",
        "复盘不是结束，而是把本周数据冻结、把未完成任务处理掉，再生成下周7日计划和周一今日SMART动作。",
        [
            ("STEP 01", "冻结本周数据", "锁定本周ROI、利润、追投、素材、动作完成率"),
            ("STEP 02", "处理未完成目标", "选择结转下周、拆分为新目标、取消并记录原因"),
            ("STEP 03", "生成下周7日计划", "系统带入未完成目标、有效经验和规则库"),
            ("STEP 04", "拆解下周今日动作", "周一当天自动生成第一批今日SMART动作"),
        ],
        "navy",
    )
    col1, col2, col3 = st.columns(3)
    col1.button("生成下周计划草案")
    col2.button("归档本周复盘")
    col3.button("查看历史周复盘")


def main() -> None:
    st.set_page_config(page_title="抖音全域推广智能复盘看板", layout="wide")
    init_db()
    inject_global_style()
    st.sidebar.markdown(
        "<div class='qc-shell-title'><div class='brand-name'>千川SMART系统</div>"
        "<div class='brand-desc'>围绕“今天赚不赚钱、数据反馈什么问题、今天必须执行哪些动作”做经营决策。</div></div>",
        unsafe_allow_html=True,
    )
    page = st.sidebar.radio("功能", ["老板驾驶舱", "今日SMART", "7日计划", "数据导入", "素材诊断", "追投复盘", "盈亏计算", "周复盘闭环", "规则和配置"])
    if page == "老板驾驶舱":
        page_boss_dashboard()
    elif page == "今日SMART":
        page_tasks()
    elif page == "7日计划":
        page_week_plan()
    elif page == "数据导入":
        page_import()
    elif page == "素材诊断":
        page_materials()
    elif page == "追投复盘":
        page_boost_review()
    elif page == "规则和配置":
        page_products()
    elif page == "盈亏计算":
        page_profit()
    else:
        page_review()


if __name__ == "__main__":
    main()
