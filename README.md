# 抖音智能复盘

本项目是抖音全域推广智能复盘与素材执行看板 V0.1，本地 Streamlit 应用。

## 项目位置

```text
E:\CodexProjects\抖音智能复盘\douyin_review_dashboard
```

## 启动方式

```powershell
cd E:\CodexProjects\抖音智能复盘\douyin_review_dashboard
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

启动后访问：

```text
http://localhost:8501
```

## 当前功能

- 数据导入：素材表、调控表、订单/退款表。
- 经营测算配置：以订单表起止日期为准，校验素材表日期；不匹配时手动保存推广费用。
- 经营看板：只读取已导入数据和已保存配置，展示订单周期利润结果。
- 商品成本配置：售价、实收均价、商品成本、快递费、运费险、平台扣点、预计退款率、目标 ROI。
- 素材分析：素材分层、建议动作、任务生成。
- 任务看板：责任人、任务类型、SMART 目标、状态流转。
- 微信提醒：生成可复制的任务提醒文案。
- 效果复验：根据新数据复验任务结果。

## Git

本项目已经初始化 Git，并完成首次提交。

运行数据不会进入 Git：

- `.venv/`
- `data/*.sqlite3`
- `data/*.log`
- `uploads/*`
- `exports/*`
