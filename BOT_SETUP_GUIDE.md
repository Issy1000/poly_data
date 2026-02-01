# Polymarket交易Bot设置指南

## 目录
1. [前置要求](#前置要求)
2. [Polymarket账号设置](#polymarket账号设置)
3. [Telegram Bot设置](#telegram-bot设置)
4. [Bot安装](#bot安装)
5. [配置Bot](#配置bot)
6. [运行Bot](#运行bot)
7. [手动交易审批](#手动交易审批)
8. [监控和日志](#监控和日志)
9. [故障排除](#故障排除)

---

## 前置要求

### 1. Python环境
- Python 3.8或更高版本
- pip包管理器

### 2. Polymarket账号
- 已注册的Polymarket账号
- 钱包地址和私钥
- 账户中有USDC余额（建议至少$100用于测试）

### 3. Telegram账号
- 有效的Telegram账号
- 能够创建Bot的权限

---

## Polymarket账号设置

### 步骤1：获取钱包私钥

1. 打开您的Web3钱包（MetaMask、WalletConnect等）
2. 导出私钥：
   - **MetaMask**: 账户详情 → 导出私钥
   - **重要**: 私钥必须保密，不要分享给任何人

3. 复制私钥（格式：0x开头的64位十六进制字符串）

### 步骤2：确保账户资金充足

1. 登录Polymarket.com
2. 确保Polygon网络上有足够的USDC
3. 准备少量MATIC用于gas费（约$1-2即可）

### 步骤3：测试API连接

```python
# 测试脚本：test_polymarket_connection.py
from py_clob_client.client import ClobClient
from py_clob_client.constants import POLYGON

private_key = "YOUR_PRIVATE_KEY"  # 替换为您的私钥

client = ClobClient(
    key=private_key,
    chain_id=POLYGON,
    signature_type=2
)

# 测试获取市场数据
market = client.get_market(518410)  # 测试市场ID
print(f"Connected! Market: {market['question']}")
```

---

## Telegram Bot设置

### 步骤1：创建Telegram Bot

1. 在Telegram中搜索 **@BotFather**
2. 发送 `/newbot` 命令
3. 按照提示设置：
   - Bot名称（例如：Polymarket Trading Bot）
   - Bot用户名（例如：your_poly_bot）
4. 保存BotFather返回的**Bot Token**（格式：`123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11`）

### 步骤2：获取Chat ID

1. 在Telegram中搜索 **@userinfobot**
2. 点击开始，Bot会返回您的Chat ID
3. 保存这个数字（例如：`123456789`）

### 步骤3：启动Bot对话

1. 在Telegram中搜索您刚创建的Bot
2. 点击"开始"或发送 `/start`
3. 这样Bot才能给您发送消息

---

## Bot安装

### 步骤1：安装依赖

在poly_data目录下运行：

```bash
# 激活虚拟环境（如果有）
.\.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/Mac

# 安装依赖
pip install -r requirements_bot.txt
```

### 步骤2：配置环境变量

1. 复制示例文件：
```bash
cp .env.example .env
```

2. 编辑 `.env` 文件，填入您的信息：
```env
POLYMARKET_PRIVATE_KEY=0x你的私钥
TELEGRAM_BOT_TOKEN=你的BotToken
TELEGRAM_CHAT_ID=你的ChatID
```

**重要**: `.env`文件包含敏感信息，确保它在`.gitignore`中，不要提交到Git！

---

## 配置Bot

### 编辑 `bot_config.json`

```json
{
  "strategy": {
    "thresholds": {
      "ultra": 0.95,
      "conservative": 0.98,
      "balanced": 1.00,
      "standard": 1.01,
      "aggressive": 1.03
    },
    "min_volume": 5000,
    "active_threshold": "conservative"  // 选择使用的策略
  },
  "risk": {
    "max_position_size": 20.0,           // 单次最大投入（美元）
    "max_daily_trades": 10,              // 每天最大交易次数
    "max_slippage": 0.02,                // 最大滑点2%
    "require_manual_approval": true      // 是否需要手动批准
  },
  "telegram": {
    "notify_opportunities": true,         // 发现机会时通知
    "notify_trades": true,                // 执行交易时通知
    "notify_errors": true                 // 错误时通知
  },
  "scan_interval": 300                    // 扫描间隔（秒）
}
```

### 配置说明

#### 策略参数
- **active_threshold**: 使用哪个阈值策略
  - `ultra`: 最保守（0.95）
  - `conservative`: 保守（0.98）- **推荐新手使用**
  - `balanced`: 平衡（1.00）
  - `standard`: 标准（1.01）
  - `aggressive`: 激进（1.03）

#### 风险管理
- **max_position_size**: 单次交易最大投入
  - 建议从$10-20开始测试
  - 逐步增加到$50-100

- **max_daily_trades**: 每日交易限制
  - 防止过度交易
  - 建议设置5-10次

- **require_manual_approval**: 手动批准模式
  - `true`: Bot发现机会后通知您，需要手动执行
  - `false`: Bot自动执行交易（风险较高，不推荐）

#### 通知设置
- 建议全部设为 `true`，这样您能实时了解Bot状态

---

## 运行Bot

### 测试模式（推荐）

第一次运行时，使用手动批准模式：

```bash
python polymarket_trading_bot.py
```

您会看到：
```
================================================================================
Polymarket Trading Bot Starting
================================================================================

[OK] Polymarket client initialized
[OK] Telegram bot initialized

[SCAN] Starting opportunity scan at 2026-01-31 18:00:00
...
```

同时Telegram会收到启动消息：
```
🤖 Polymarket Trading Bot Started

Strategy: Plan 1 Optimized
Threshold: conservative ($0.98)
Max Position: $20.00
Manual Approval: Yes

Status: ✅ Running
```

### 生产模式

确认测试正常后，可以修改配置允许自动交易：

1. 编辑 `bot_config.json`:
```json
"require_manual_approval": false
```

2. 重启Bot

**警告**: 自动交易模式会在发现机会时立即执行，请确保：
- 已充分测试
- 风险参数设置合理
- 账户资金充足

---

## 手动交易审批

### 当Bot发现机会时

如果启用了手动批准，Bot会发送Telegram通知：

```
🎯 New Arbitrage Opportunity

Market ID: 518410
Question: Will global temperature increase...

💰 Trade Details:
NO Total Cost: $0.7133
Threshold: $0.98
Expected Profit: $0.2867
Expected ROI: 40.18%

⚠️ Waiting for approval to execute
```

### 如何批准交易

**方法1：直接在Polymarket网站手动交易**
1. 访问 https://polymarket.com
2. 搜索市场ID或问题
3. 手动买入所有NO
4. 记录结果

**方法2：修改Bot支持交互式命令**（需要额外开发）
- 添加Telegram命令处理
- 发送 `/approve 518410` 来批准交易

目前推荐使用方法1，更安全可控。

---

## 监控和日志

### Bot运行日志

控制台输出实时日志：
```
[SCAN] Starting opportunity scan at 2026-01-31 18:00:00
[SCAN] Using conservative threshold: $0.98
[OPPORTUNITY] Market 518410: NO=$0.7133, Profit=$0.2867, ROI=40.18%
[SCAN] Found 1 opportunities
```

### Telegram通知

您会收到以下类型的消息：

1. **机会通知** - 发现套利机会时
2. **交易通知** - 执行交易后
3. **错误通知** - 出现问题时
4. **每日重置** - 交易计数重置时

### 交易历史

Bot自动保存交易记录到JSON文件：
- 文件名：`trade_history_YYYYMMDD_HHMMSS.json`
- 位置：poly_data目录下
- 内容：所有交易的详细信息

示例：
```json
[
  {
    "timestamp": "2026-01-31T18:00:00",
    "market_id": 518410,
    "question": "Will global temperature...",
    "no_cost": 0.7133,
    "expected_profit": 0.2867,
    "expected_roi": 40.18,
    "position_size": 20.0,
    "status": "executed"
  }
]
```

---

## 故障排除

### 问题1：无法连接Polymarket

**错误**: `Failed to initialize Polymarket client`

**解决方案**:
1. 检查私钥格式是否正确（0x开头）
2. 确认网络连接正常
3. 验证py-clob-client安装成功：
```bash
pip show py-clob-client
```

### 问题2：Telegram消息发送失败

**错误**: `Failed to send Telegram message`

**解决方案**:
1. 检查Bot Token是否正确
2. 确认Chat ID是否正确
3. 确保已向Bot发送过 `/start`
4. 测试连接：
```python
from telegram import Bot
bot = Bot(token="YOUR_TOKEN")
bot.send_message(chat_id="YOUR_CHAT_ID", text="Test")
```

### 问题3：找不到市场数据文件

**错误**: `filtered_weather_markets_sample.csv not found`

**解决方案**:
确保在poly_data目录下运行Bot，并且该文件存在：
```bash
ls filtered_weather_markets_sample.csv
```

### 问题4：交易执行失败

**可能原因**:
1. 账户USDC余额不足
2. MATIC余额不足（gas费）
3. 市场价格变动（滑点过大）
4. 订单簿流动性不足

**解决方案**:
1. 充值账户
2. 减小position_size
3. 增加max_slippage
4. 使用更保守的阈值

### 问题5：Bot运行缓慢

**解决方案**:
1. 增加scan_interval（减少扫描频率）
2. 减少扫描的市场数量
3. 使用更快的网络连接

---

## 安全建议

### 私钥安全
1. **永远不要**分享私钥
2. **永远不要**提交.env文件到Git
3. 考虑使用专门的交易钱包，与主钱包分离
4. 定期更换私钥

### 资金安全
1. 从小额开始测试（$10-20）
2. 设置合理的position_size上限
3. 定期提取利润
4. 监控账户余额

### Bot安全
1. 在可信的服务器上运行
2. 使用防火墙保护
3. 定期更新依赖包
4. 启用日志记录

---

## 下一步

完成设置后：

1. **小额测试** - 先用$10-20测试几次
2. **监控结果** - 记录实际ROI和成功率
3. **优化参数** - 根据结果调整阈值和仓位
4. **扩大规模** - 逐步增加投入

---

## 支持和反馈

如果遇到问题：
1. 检查本指南的故障排除部分
2. 查看控制台日志
3. 检查Telegram通知
4. 记录错误信息并寻求帮助

祝交易顺利！
