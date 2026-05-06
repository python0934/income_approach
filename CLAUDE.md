# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

房地产收益法自动估价系统。输入房产证图片，通过 OCR 识别 → 参数采集 → 收益法计算 → 生成符合《房地产估价规范》(GB/T 50291) 格式的 Markdown 估价报告。

## Commands

```bash
# 运行完整端到端测试（含报告生成）
PYTHONUTF8=1 python test_full.py

# 运行计算逻辑验证（数值校验，无文件输出）
PYTHONUTF8=1 python test_case.py

# 运行主流程（交互式，需要图片路径和手动输入）
PYTHONUTF8=1 python main.py
```

Windows 环境必须设置 `PYTHONUTF8=1`，否则中文输出会乱码。main.py / test_full.py / test_restart.py 内置了自动重启机制（检测到未设置时会 subprocess 重启自身）。

## Architecture

数据流：`图片 → ocr.py → main.py(交互采集) → calculator.py → report.py → .md文件`

- **calculator.py** — 核心计算引擎。`PropertyInput`（dataclass）定义全部输入参数，`calculate()` 返回 `CalcResult`。两阶段 DCF：前 N 年等额年金 + 后段等比递增，加建筑物残值折现。收益期取土地剩余年限与建筑物剩余经济寿命的较短者。
- **report.py** — 报告生成。`generate()` 拼接各节 Markdown，格式严格对齐《房地产估价规范》案例模板（税率表、累加法说明、"式中："公式格式等）。`save_report()` 写入 `config.REPORT_OUTPUT_DIR`。
- **ocr.py** — 房产证图片 OCR。调用 SiliconFlow API（Qwen3-VL-8B-Instruct），返回结构化 JSON。依赖 `config.SILICONFLOW_API_KEY`，账户需有余额。
- **tax.py** — 税率计算。`compute_tax()` 根据产权性质、用途、区位、纳税人类型，按财税[2016]43号等法规计算房产税+增值税附加+印花税的合计有效税率。
- **search.py** — 手动数据采集（存款利率、市场租金、重置价格），纯 CLI 交互。
- **main.py** — 主流程入口，串联 OCR → 数据采集 → 计算 → 报告生成。
- **config.py** — API Key、输出目录、建筑结构耐用年限表。

## Key Domain Rules

- 收益期精度：`_years_remaining` 用 `days / 365`（非 365.25），与行业案例一致。
- 报酬率 = 无风险报酬率 + 投资风险 + 管理负担 + 缺乏流动性 - 投资优惠（累加法）。
- 房产税计税基数为不含增值税租金（财税[2016]43号），tax.py 已做含税口径换算。
- report.py 中的说明性文字、税率表格、公式格式均需与案例模板保持一致，修改时务必对照模板。
- `PropertyInput.location` 字段（市区/县城/农村）影响城建税附加率和报告中的税率说明。

## Working Rules

- 每次修改代码后必须验证功能正常运行，若失败则持续修复直到代码能成功运行并达成用户目标。

## Known Issue

- `main.py` 的 `process_one()` 调用了 `ask_location()` 但未将 `location` 传入 `PropertyInput` 构造函数，需要补充 `location=location`。
