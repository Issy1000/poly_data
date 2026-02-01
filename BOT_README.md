# Polymarket自动交易Bot

一个智能的Polymarket套利交易机器人，集成Telegram通知系统。

## 快速开始

### 1. 安装依赖
```bash
pip install -r requirements_bot.txt
```

### 2. 配置环境变量
```bash
# 复制示例文件
cp .env.example .env

# 编辑.env，填入您的信息
```

需要设置：
- `POLYMARKET_PRIVATE_KEY` - 您的Polymarket钱包私钥
- `TELEGRAM_BOT_TOKEN` - Telegram Bot Token（从@BotFather获取）
- `TELEGRAM_CHAT_ID` - 您的Telegram Chat ID（从@userinfobot获取）

### 3. 测试设置
```bash
python test_bot_setup.py
```

如果所有测试通过，继续下一步。

### 4. 运行Bot
```bash
python polymarket_trading_bot.py
```

## 功能特性

### ✅ 核心功能
- ✅ 实时扫描Polymarket套利机会
- ✅ 多阈值策略（ultra/conservative/balanced/standard/aggressive）
- ✅ 自动交易执行（可选）
- ✅ Telegram实时通知
- ✅ 风险管理系统
- ✅ 交易历史记录

### 📱 Telegram通知
- 🎯 发现套利机会时通知
- ✅ 交易执行后通知
- ❌ 错误和异常通知
- 📊 每日交易统计

### 🛡️ 风险管理
- 单次最大仓位限制
- 每日交易次数限制
- 滑点保护
- 手动批准模式

## 配置说明

### bot_config.json

```json
{
  "strategy": {
    "active_threshold": "conservative",  // 使用的策略
    "min_volume": 5000                   // 最低流动性要求
  },
  "risk": {
    "max_position_size": 20.0,           // 单次最大$20
    "max_daily_trades": 10,              // 每天最多10次
    "require_manual_approval": true      // 手动批准模式
  },
  "scan_interval": 300                   // 每5分钟扫描一次
}
```

### 策略选择

| 策略 | 阈值 | 风险 | 适合 |
|------|------|------|------|
| ultra | $0.95 | 极低 | 新手/保守投资者 |
| conservative | $0.98 | 低 | **推荐新手** |
| balanced | $1.00 | 中 | 有经验的用户 |
| standard | $1.01 | 中高 | 激进投资者 |
| aggressive | $1.03 | 高 | 高风险偏好 |

## 工作流程

### 自动模式（require_manual_approval: false）
```
扫描市场 → 发现机会 → Telegram通知 → 自动执行 → 结果通知
```

### 手动模式（require_manual_approval: true）推荐
```
扫描市场 → 发现机会 → Telegram通知 → 等待手动批准 → 手动执行 → 记录
```

## 示例通知

### 发现机会
```
🎯 New Arbitrage Opportunity

Market ID: 518410
Question: Will global temperature increase...

💰 Trade Details:
NO Total Cost: $0.7133
Expected Profit: $0.2867
Expected ROI: 40.18%

⚠️ Waiting for approval
```

### 交易执行
```
✅ Trade Executed

Market ID: 518410
Position Size: $20.00
Expected Profit: $0.2867
Expected ROI: 40.18%

📊 Daily trades: 1/10
```

## 安全建议

### 🔐 私钥安全
- ❌ 永远不要分享私钥
- ❌ 永远不要提交.env到Git
- ✅ 使用专门的交易钱包
- ✅ 定期更换私钥

### 💰 资金安全
- ✅ 从小额开始（$10-20）
- ✅ 设置合理的position_size
- ✅ 定期提取利润
- ✅ 监控账户余额

### 🤖 Bot安全
- ✅ 先用手动模式测试
- ✅ 监控日志和通知
- ✅ 定期更新依赖
- ✅ 在安全环境运行

## 文件说明

| 文件 | 说明 |
|------|------|
| `polymarket_trading_bot.py` | 主程序 |
| `bot_config.json` | 配置文件 |
| `.env` | 环境变量（敏感信息）|
| `test_bot_setup.py` | 设置测试脚本 |
| `BOT_SETUP_GUIDE.md` | 详细设置指南 |
| `requirements_bot.txt` | Python依赖 |

## 故障排除

### Bot无法启动
1. 运行 `python test_bot_setup.py` 检查设置
2. 确认所有依赖已安装
3. 检查.env文件配置

### 无法连接Polymarket
1. 检查私钥格式（0x开头）
2. 确认网络连接
3. 验证账户有足够余额

### 收不到Telegram通知
1. 确认Bot Token正确
2. 确认Chat ID正确
3. 确保已向Bot发送过 /start

## 性能优化

### 提高扫描效率
- 增加 `scan_interval` 减少扫描频率
- 过滤低流动性市场
- 使用更快的网络连接

### 降低成本
- 使用更保守的阈值
- 减小单次仓位
- 在gas费低时交易

## 监控和日志

### 实时监控
- 控制台输出详细日志
- Telegram实时通知
- 交易历史自动保存

### 日志文件
- `trade_history_*.json` - 交易记录
- 包含所有交易详情
- 用于分析和审计

## 下一步

1. **测试运行** - 先手动模式运行几天
2. **分析结果** - 查看实际ROI和成功率
3. **优化参数** - 调整阈值和仓位
4. **扩大规模** - 逐步增加投入

## 支持

详细文档：`BOT_SETUP_GUIDE.md`

---

**免责声明**: 此Bot仅供教育和研究目的。使用Bot进行实际交易存在风险，请自行承担。建议从小额测试开始，逐步优化策略。
