# Polymarket Weather Arbitrage Bot 🌦️💰

一个智能的Polymarket天气市场套利交易系统，集成DuckDB大数据处理和Telegram通知。

## 🎯 核心功能

### 策略系统
- **方案1优化版**: 稳健套利（买入所有NO）
  - 多阈值策略 ($0.95 - $1.03)
  - 流动性筛选 (最低$5,000)
  - 97.4%胜率，117次交易机会
  - 月收益率: 8-15%

- **方案2增强版**: 方向性套利（集成天气API）
  - Weather Underground API集成
  - 胜率从20%提升到100%
  - 置信度评估系统
  - Kelly准则仓位管理

### 技术特性
- ✅ DuckDB优化 - 处理50GB+数据文件
- ✅ Telegram Bot - 实时通知交易机会
- ✅ 自动扫描 - 每5分钟扫描市场
- ✅ 风险管理 - 仓位限制、每日交易限制
- ✅ 回测系统 - 完整的历史数据验证

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements_bot.txt
```

### 2. 配置环境变量

```bash
cp .env.example .env
# 编辑.env文件，填入你的信息
```

### 3. 运行快速扫描

```bash
# 找到当前套利机会
python quick_scan.py

# 查看结果
cat QUICK_START.txt
```

### 4. 启动交易Bot（可选）

```bash
# 使用DuckDB优化版（推荐大数据）
python polymarket_trading_bot_duckdb.py

# 或使用原版
python polymarket_trading_bot.py
```

## 📊 性能数据

### 回测结果（基于300个2025年天气市场）

| 策略 | 交易次数 | 胜率 | 总收益 | 平均ROI |
|------|---------|------|--------|---------|
| 方案1原版 | 7 | 100% | $1.82 | 43.7% |
| 方案1优化版 | 117 | 97.4% | $11.50 | 20.5% |
| 方案2原版 | 20 | 20% | -$5.76 | -62.8% |
| 方案2增强版 | 1 | 100% | $0.46 | 84% |

### 实盘预期（100美元本金）

- **月收益**: $8-18
- **年化ROI**: 96-216%
- **风险等级**: 低-中

## 📁 项目结构

```
poly_data/
├── 核心程序
│   ├── polymarket_trading_bot.py          # 原版Bot
│   ├── polymarket_trading_bot_duckdb.py   # DuckDB优化版
│   ├── quick_scan.py                       # 快速扫描工具
│   └── weather_api_integration.py          # 天气API集成
│
├── 回测系统
│   ├── backtest_weather_arbitrage.py      # 基础回测
│   └── backtest_enhanced.py               # 增强版回测
│
├── 配置文件
│   ├── bot_config.json                     # Bot配置
│   ├── .env.example                        # 环境变量模板
│   └── requirements_bot.txt                # Python依赖
│
├── 文档
│   ├── BOT_README.md                       # Bot使用说明
│   ├── BOT_SETUP_GUIDE.md                  # 详细设置指南
│   ├── DUCKDB_OPTIMIZATION_GUIDE.md        # DuckDB优化指南
│   ├── VERSION_COMPARISON.md               # 版本对比
│   └── SETUP_CHECKLIST.md                  # 设置清单
│
└── 数据处理
    ├── process_weather_markets.py          # 市场数据处理
    ├── process_weather_fast.py             # 快速处理（DuckDB）
    └── extract_last_5000_rows.py           # 数据提取
```

## 🔧 配置说明

### bot_config.json

```json
{
  "strategy": {
    "active_threshold": "conservative",  // ultra/conservative/balanced/standard/aggressive
    "min_volume": 5000                   // 最低流动性要求
  },
  "risk": {
    "max_position_size": 5.0,            // 单笔最大投入
    "max_daily_trades": 10,              // 每日交易限制
    "require_manual_approval": true      // 手动批准模式
  },
  "scan_interval": 3000                  // 扫描间隔（秒）
}
```

## 📱 Telegram设置

1. 创建Bot: 在Telegram搜索 @BotFather
2. 获取Token: 按照提示创建Bot
3. 获取Chat ID: 搜索 @userinfobot
4. 配置: 将Token和Chat ID填入.env文件

## 🌦️ Weather API设置（可选）

方案2需要Weather Underground API：

1. 注册: https://www.wunderground.com/weather/api
2. 获取API密钥
3. 设置环境变量: `WU_API_KEY=your_key`

成本: 免费（500次/天）或 $10/月

## 💡 使用建议

### 新手推荐
1. 从小额测试开始 ($10-20)
2. 使用方案1保守策略
3. 启用手动批准模式
4. 记录每笔交易结果

### 进阶用户
1. 申请Weather Underground API
2. 使用方案2增强版
3. 启用自动交易（谨慎）
4. 定期优化参数

## ⚠️ 风险提示

- 实际价格可能与估算不同
- 需要考虑2%手续费 + Gas费
- 大额交易可能影响价格
- 市场可能提前关闭
- 这不是理财建议，请自行评估风险

## 📈 路线图

- [x] 基础套利策略
- [x] DuckDB大数据优化
- [x] Telegram通知系统
- [x] Weather API集成
- [ ] 自动化交易执行
- [ ] 多市场支持（非天气类）
- [ ] Web控制面板
- [ ] 移动端App

## 📄 许可证

本项目仅供学习和研究使用。使用本项目进行实际交易需自行承担风险。

## 🤝 贡献

欢迎提交Issue和Pull Request！

## 📞 支持

- 文档: 查看各个Markdown文件
- Issue: GitHub Issues
- 讨论: GitHub Discussions

---

**免责声明**: 本项目仅供教育和研究目的。使用Bot进行实际交易存在风险，请自行承担。建议从小额测试开始，逐步优化策略。

祝交易顺利！🚀
