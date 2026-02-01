# Bot设置清单

按照此清单快速完成Bot设置。

## ☑️ 前期准备

- [ ] Python 3.8+ 已安装
- [ ] 有Polymarket账号
- [ ] 钱包中有USDC余额（建议$100+用于测试）
- [ ] 钱包中有少量MATIC（gas费）
- [ ] 有Telegram账号

## ☑️ Polymarket设置

- [ ] 从钱包导出私钥
  - MetaMask: 账户详情 → 导出私钥
  - 记录私钥（格式：0x开头）
- [ ] 确认账户余额充足
  - USDC余额 ≥ $100
  - MATIC余额 ≥ $2

## ☑️ Telegram Bot设置

- [ ] 创建Telegram Bot
  1. 在Telegram搜索 @BotFather
  2. 发送 `/newbot`
  3. 按提示设置名称和用户名
  4. 记录Bot Token

- [ ] 获取Chat ID
  1. 在Telegram搜索 @userinfobot
  2. 点击开始
  3. 记录返回的Chat ID数字

- [ ] 启动Bot对话
  1. 搜索您的Bot
  2. 点击"开始"或发送 `/start`

## ☑️ 安装依赖

```bash
# 在poly_data目录下运行
pip install -r requirements_bot.txt
```

- [ ] py-clob-client 已安装
- [ ] python-telegram-bot 已安装
- [ ] pandas, numpy 已安装
- [ ] python-dotenv 已安装

## ☑️ 配置文件

- [ ] 创建 .env 文件
```bash
cp .env.example .env
```

- [ ] 填写 .env 内容
```env
POLYMARKET_PRIVATE_KEY=0x你的私钥
TELEGRAM_BOT_TOKEN=你的BotToken
TELEGRAM_CHAT_ID=你的ChatID
```

- [ ] 确认 bot_config.json 设置
  - active_threshold: "conservative" ✅
  - max_position_size: 20.0 ✅
  - require_manual_approval: true ✅

## ☑️ 测试

- [ ] 运行测试脚本
```bash
python test_bot_setup.py
```

- [ ] 所有测试通过
  - [x] Environment Variables
  - [x] Data Files
  - [x] Dependencies
  - [x] Configuration
  - [x] Polymarket Client
  - [x] Telegram Bot

## ☑️ 首次运行

- [ ] 运行Bot
```bash
python polymarket_trading_bot.py
# 或
start_bot.bat
```

- [ ] 确认收到Telegram启动消息
- [ ] 观察控制台日志输出
- [ ] 等待第一次扫描完成

## ☑️ 监控和测试

- [ ] 收到机会通知时
  1. 检查市场详情
  2. 访问Polymarket确认价格
  3. 决定是否手动执行

- [ ] 首次交易
  - 使用小额测试（$10-20）
  - 记录实际成本和利润
  - 对比预期ROI

## ☑️ 优化（首次测试后）

- [ ] 分析交易结果
  - 实际ROI vs 预期ROI
  - 成功率
  - 执行时间

- [ ] 调整参数
  - 考虑更改threshold策略
  - 调整position_size
  - 优化scan_interval

- [ ] 扩大规模（可选）
  - 增加max_position_size
  - 考虑启用自动交易（谨慎）

## 📋 完成！

全部完成后，您的Bot已准备好运行。

### 下一步建议：

1. **初期（第1周）**
   - 手动批准模式运行
   - 每天检查通知
   - 小额测试交易

2. **中期（第2-4周）**
   - 分析交易数据
   - 优化策略参数
   - 逐步增加仓位

3. **长期（1个月后）**
   - 考虑自动化
   - 扩大交易规模
   - 记录和分析收益

---

**需要帮助？**
- 查看 [BOT_SETUP_GUIDE.md](BOT_SETUP_GUIDE.md) 详细文档
- 查看 [BOT_README.md](BOT_README.md) 功能说明
- 运行 `python test_bot_setup.py` 检查设置
