# 房地产收益法自动估价系统

输入房产证图片，通过 OCR 识别 → 参数采集 → 收益法计算 → 生成符合《房地产估价规范》(GB/T 50291) 格式的 Markdown 估价报告。

## 功能特性

- **房产证 OCR**：调用 SiliconFlow / DashScope API 识别房产证图片，提取结构化信息
- **两阶段 DCF 计算**：前 N 年等额年金 + 后段等比递增 + 建筑物残值折现
- **税率自动计算**：依据财税[2016]43号等法规，按产权性质、用途、区位计算综合税率
- **规范格式报告**：生成含税率表、累加法说明、公式推导的完整 Markdown 估价报告

## 项目结构

```
├── main.py          # 主流程入口（OCR → 采集 → 计算 → 报告）
├── calculator.py    # 收益法计算引擎（PropertyInput / CalcResult）
├── report.py        # 报告生成（严格对齐估价规范模板）
├── ocr.py           # 房产证图片 OCR
├── tax.py           # 税率计算
├── search.py        # CLI 交互式参数采集
├── map_module.py    # 百度地图位置信息
├── config.py        # API Key 及配置（从环境变量读取）
└── test_case.py     # 计算逻辑数值验证
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env` 并填入实际 Key：

```bash
cp .env.example .env
```

```env
SILICONFLOW_API_KEY=your_siliconflow_api_key
DASHSCOPE_API_KEY=your_dashscope_api_key
BAIDU_MAP_AK=your_baidu_map_ak
```

### 3. 运行

```bash
# 完整端到端测试（含报告生成）
PYTHONUTF8=1 python test_full.py

# 仅验证计算逻辑
PYTHONUTF8=1 python test_case.py

# 主流程（交互式，需提供房产证图片路径）
PYTHONUTF8=1 python main.py
```

> Windows 环境必须设置 `PYTHONUTF8=1`，否则中文输出乱码。

## 计算方法

收益期取**土地剩余年限**与**建筑物剩余经济寿命**的较短者。

报酬率采用**累加法**：

```
Y = 无风险报酬率 + 投资风险 + 管理负担 + 缺乏流动性 - 投资优惠
```

估价公式分三段：

| 分段 | 说明 |
|------|------|
| V1 | 前 N 年租金稳定期（等额年金现值） |
| V2 | 后段租金等比递增期（递增年金现值） |
| V3 | 收益期末建筑物残值折现 |

## 依赖

- Python 3.8+
- `requests==2.32.3`
- SiliconFlow 或 DashScope API 账户（OCR 功能）
- 百度地图 API Key（地图模块）

## 规范依据

- 《房地产估价规范》GB/T 50291
- 财税[2016]43号（房产税计税基数）
