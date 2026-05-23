# 抖音全域推广智能复盘与素材执行看板 V0.1

本项目是 3 天日用版 MVP：本地 Streamlit 应用，先完成 Excel 导入、商品配置、素材分层、经营看板、任务看板、微信提醒文案和次日复验。视频分析放在第二版。

## 启动方式

当前机器需要先安装 Python 3.10+。

```powershell
cd C:\Users\DELL\Documents\Codex\2026-05-22\files-mentioned-by-the-user-v0\douyin_review_dashboard
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

默认会读取这个目录里的样表：

```text
C:\Users\DELL\Desktop\ai数字员工\数据
```

也可以在页面里手动上传新的 Excel/CSV。

## 第一版功能

- 商品成本配置：售价、实收均价、商品成本、快递费、运费险、扣点、佣金、退款率、目标 ROI。
- 素材 Excel 导入：兼容当前全域素材分析表字段。
- 调控 Excel 导入：兼容当前追投/调控表字段。
- 素材分层：利润爆款、可追投、流量锚点、高退款风险、无效消耗、待重剪、样本不足。
- 经营看板：消耗、净成交、净 ROI、净订单、退款率、估算利润。
- 任务看板：从素材建议生成 SMART 任务，支持状态、责任人、备注。
- 微信提醒文案：一键复制给老板/运营/剪辑。
- 次日复验：新数据导入后，对待验证任务做有效/无效/待观察判断。

