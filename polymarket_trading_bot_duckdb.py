#!/usr/bin/env python3
"""
Polymarket自动交易Bot - DuckDB优化版
使用DuckDB处理大数据文件，提升性能
"""

import asyncio
import os
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import duckdb
import requests
from dotenv import load_dotenv

# Polymarket API
try:
    from py_clob_client.client import ClobClient
    from py_clob_client.constants import POLYGON
except ImportError:
    print("[WARNING] py-clob-client not installed. Run: pip install py-clob-client")
    ClobClient = None

# Telegram Bot
try:
    from telegram import Bot
    from telegram.error import TelegramError
except ImportError:
    print("[WARNING] python-telegram-bot not installed. Run: pip install python-telegram-bot")
    Bot = None


class DuckDBDataManager:
    """DuckDB数据管理器 - 高效处理大数据文件"""

    def __init__(self, markets_file='filtered_weather_markets_sample.csv',
                 trades_file='weather_market_analysis_sample.csv'):
        self.markets_file = markets_file
        self.trades_file = trades_file
        self.conn = duckdb.connect(':memory:')
        self._init_database()

    def _init_database(self):
        """初始化数据库视图"""
        print("[DUCKDB] Initializing database views...")

        # 创建markets视图（无需加载到内存）
        self.conn.execute(f"""
            CREATE OR REPLACE VIEW markets AS
            SELECT *
            FROM read_csv_auto('{self.markets_file}')
        """)

        # 创建trades视图
        self.conn.execute(f"""
            CREATE OR REPLACE VIEW trades AS
            SELECT *
            FROM read_csv_auto('{self.trades_file}')
        """)

        print("[DUCKDB] Database views created")

    def get_markets_with_volume(self, min_volume=5000) -> List[Dict]:
        """
        获取符合流动性要求的市场列表
        使用DuckDB直接计算交易量，无需加载全部数据
        """
        query = f"""
            SELECT
                m.id,
                m.question,
                m.createdAt,
                m.closedTime,
                m.market_slug,
                COALESCE(SUM(t.usd_amount), 0) as total_volume,
                COUNT(t.id) as trade_count
            FROM markets m
            LEFT JOIN trades t ON m.id = t.market_id
            GROUP BY m.id, m.question, m.createdAt, m.closedTime, m.market_slug
            HAVING total_volume >= {min_volume}
            ORDER BY total_volume DESC
        """

        result = self.conn.execute(query).fetchall()

        markets = []
        for row in result:
            markets.append({
                'id': row[0],
                'question': row[1],
                'createdAt': row[2],
                'closedTime': row[3],
                'market_slug': row[4],
                'volume': row[5],
                'trade_count': row[6]
            })

        return markets

    def get_market_summary(self, market_id: int) -> Optional[Dict]:
        """获取单个市场的汇总信息"""
        query = f"""
            SELECT
                m.id,
                m.question,
                m.closedTime,
                COALESCE(SUM(t.usd_amount), 0) as volume,
                COUNT(t.id) as trades
            FROM markets m
            LEFT JOIN trades t ON m.id = t.market_id
            WHERE m.id = {market_id}
            GROUP BY m.id, m.question, m.closedTime
        """

        result = self.conn.execute(query).fetchone()

        if result:
            return {
                'market_id': result[0],
                'question': result[1],
                'closes_at': result[2],
                'volume': result[3],
                'trade_count': result[4]
            }
        return None

    def get_recent_trades(self, market_id: int, limit=100) -> List[Dict]:
        """获取市场最近的交易（用于价格估算）"""
        query = f"""
            SELECT
                price,
                usd_amount,
                timestamp,
                outcome
            FROM trades
            WHERE market_id = {market_id}
            ORDER BY timestamp DESC
            LIMIT {limit}
        """

        result = self.conn.execute(query).fetchall()

        trades = []
        for row in result:
            trades.append({
                'price': row[0],
                'amount': row[1],
                'timestamp': row[2],
                'outcome': row[3]
            })

        return trades

    def get_markets_count(self) -> int:
        """获取市场总数"""
        result = self.conn.execute("SELECT COUNT(*) FROM markets").fetchone()
        return result[0]

    def close(self):
        """关闭数据库连接"""
        self.conn.close()


class PolymarketTradingBot:
    """Polymarket自动交易机器人 - DuckDB优化版"""

    def __init__(self, config_file='bot_config.json'):
        """初始化Bot"""
        load_dotenv()

        # 加载配置
        self.config = self._load_config(config_file)

        # DuckDB数据管理器
        self.db = DuckDBDataManager(
            markets_file=self.config.get('markets', {}).get('data_file', 'filtered_weather_markets_sample.csv'),
            trades_file=self.config.get('markets', {}).get('trades_file', 'weather_market_analysis_sample.csv')
        )

        # 市场缓存
        self.markets_cache = []
        self.cache_timestamp = None
        self.cache_ttl = self.config.get('markets', {}).get('refresh_interval', 3600)

        # Polymarket客户端
        self.poly_client = None
        self._init_polymarket_client()

        # Telegram Bot
        self.telegram_bot = None
        self._init_telegram_bot()

        # 交易历史
        self.trade_history = []
        self.opportunities_cache = {}

        # 策略参数
        self.thresholds = self.config['strategy']['thresholds']
        self.min_volume = self.config['strategy']['min_volume']
        self.max_position_size = self.config['risk']['max_position_size']
        self.max_daily_trades = self.config['risk']['max_daily_trades']

        # 运行状态
        self.running = False
        self.daily_trade_count = 0
        self.last_reset_date = datetime.now().date()

        print(f"[DUCKDB] Loaded {self.db.get_markets_count()} markets from database")

    def _load_config(self, config_file):
        """加载配置文件"""
        if os.path.exists(config_file):
            with open(config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        else:
            print(f"[WARNING] Config file {config_file} not found, using defaults")
            return self._default_config()

    def _default_config(self):
        """默认配置"""
        return {
            "strategy": {
                "thresholds": {
                    "ultra": 0.95,
                    "conservative": 0.98,
                    "balanced": 1.00,
                    "standard": 1.01,
                    "aggressive": 1.03
                },
                "min_volume": 5000,
                "active_threshold": "conservative"
            },
            "risk": {
                "max_position_size": 20.0,
                "max_daily_trades": 10,
                "max_slippage": 0.02,
                "require_manual_approval": True
            },
            "telegram": {
                "notify_opportunities": True,
                "notify_trades": True,
                "notify_errors": True
            },
            "scan_interval": 300,
            "markets": {
                "data_file": "filtered_weather_markets_sample.csv",
                "trades_file": "weather_market_analysis_sample.csv",
                "refresh_interval": 3600
            }
        }

    def _init_polymarket_client(self):
        """初始化Polymarket客户端"""
        try:
            private_key = os.getenv('POLYMARKET_PRIVATE_KEY')

            if not private_key:
                print("[WARNING] POLYMARKET_PRIVATE_KEY not set in environment")
                return

            if ClobClient is None:
                print("[ERROR] py-clob-client not available")
                return

            self.poly_client = ClobClient(
                key=private_key,
                chain_id=POLYGON,
                signature_type=2,
                funder=os.getenv('POLYMARKET_FUNDER_ADDRESS')
            )

            print("[OK] Polymarket client initialized")

        except Exception as e:
            print(f"[ERROR] Failed to initialize Polymarket client: {e}")

    def _init_telegram_bot(self):
        """初始化Telegram Bot"""
        try:
            bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
            self.telegram_chat_id = os.getenv('TELEGRAM_CHAT_ID')

            if not bot_token or not self.telegram_chat_id:
                print("[WARNING] TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID not set")
                return

            if Bot is None:
                print("[ERROR] python-telegram-bot not available")
                return

            self.telegram_bot = Bot(token=bot_token)
            print("[OK] Telegram bot initialized")

        except Exception as e:
            print(f"[ERROR] Failed to initialize Telegram bot: {e}")

    async def send_telegram_message(self, message: str, parse_mode='HTML'):
        """发送Telegram消息"""
        if not self.telegram_bot or not self.telegram_chat_id:
            print(f"[TELEGRAM] {message}")
            return

        try:
            await self.telegram_bot.send_message(
                chat_id=self.telegram_chat_id,
                text=message,
                parse_mode=parse_mode
            )
        except TelegramError as e:
            print(f"[ERROR] Failed to send Telegram message: {e}")

    def _refresh_markets_cache(self):
        """刷新市场缓存"""
        now = datetime.now()

        # 检查缓存是否过期
        if self.cache_timestamp and (now - self.cache_timestamp).seconds < self.cache_ttl:
            return

        print("[DUCKDB] Refreshing markets cache...")
        self.markets_cache = self.db.get_markets_with_volume(self.min_volume)
        self.cache_timestamp = now
        print(f"[DUCKDB] Cached {len(self.markets_cache)} markets with volume >= ${self.min_volume:,}")

    def estimate_no_cost_from_trades(self, market_id: int) -> Optional[float]:
        """
        从历史交易估算当前NO成本
        使用DuckDB查询最近交易，无需加载全部数据
        """
        recent_trades = self.db.get_recent_trades(market_id, limit=50)

        if not recent_trades:
            # 如果没有交易数据，返回默认值
            return None

        # 计算最近交易的平均YES价格
        avg_yes_price = sum(t['price'] for t in recent_trades) / len(recent_trades)

        # NO价格 = 1 - YES价格
        no_price = 1.0 - avg_yes_price

        # 假设多结果市场（2-3个结果）
        # 简化估算：NO总成本 = 主要NO + 其他NOs
        num_outcomes = 2  # 简化假设
        estimated_no_cost = no_price * num_outcomes

        return min(1.5, max(0.7, estimated_no_cost))

    def get_market_data(self, market_id: int) -> Optional[Dict]:
        """获取市场实时数据"""
        if not self.poly_client:
            return None

        try:
            market = self.poly_client.get_market(market_id)
            orderbook = self.poly_client.get_order_book(market_id)

            return {
                'market_id': market_id,
                'market': market,
                'orderbook': orderbook,
                'timestamp': datetime.now().isoformat()
            }

        except Exception as e:
            print(f"[ERROR] Failed to get market data for {market_id}: {e}")
            return None

    def calculate_no_total_cost(self, market_data: Dict) -> Optional[float]:
        """计算买入所有NO的总成本"""
        try:
            orderbook = market_data['orderbook']
            market = market_data['market']

            total_cost = 0.0

            for outcome in market.get('outcomes', []):
                outcome_id = outcome['id']
                yes_bids = orderbook.get(outcome_id, {}).get('bids', [])

                if yes_bids:
                    best_yes_bid = max([b['price'] for b in yes_bids])
                    no_ask = 1.0 - best_yes_bid
                    total_cost += no_ask
                else:
                    last_price = outcome.get('last_price', 0.5)
                    no_ask = 1.0 - last_price
                    total_cost += no_ask

            return total_cost

        except Exception as e:
            print(f"[ERROR] Failed to calculate NO cost: {e}")
            return None

    def scan_opportunities(self) -> List[Dict]:
        """
        扫描套利机会 - DuckDB优化版
        使用缓存减少数据库查询
        """
        print(f"\n[SCAN] Starting opportunity scan at {datetime.now()}")

        # 刷新市场缓存
        self._refresh_markets_cache()

        opportunities = []

        # 使用活跃阈值
        active_threshold_name = self.config['strategy']['active_threshold']
        threshold_value = self.thresholds[active_threshold_name]

        print(f"[SCAN] Using {active_threshold_name} threshold: ${threshold_value:.2f}")
        print(f"[SCAN] Scanning {len(self.markets_cache)} markets...")

        # 扫描每个市场
        for idx, market in enumerate(self.markets_cache):
            market_id = market['id']

            # 显示进度
            if (idx + 1) % 10 == 0:
                print(f"[SCAN] Progress: {idx + 1}/{len(self.markets_cache)} markets scanned")

            # 优先使用实时API数据
            market_data = self.get_market_data(market_id)

            if market_data:
                no_cost = self.calculate_no_total_cost(market_data)
            else:
                # 如果API失败，使用历史数据估算
                no_cost = self.estimate_no_cost_from_trades(market_id)

            if no_cost is None:
                continue

            # 检查是否符合阈值
            if no_cost <= threshold_value:
                profit = 1.0 - no_cost
                roi = (profit / no_cost) * 100 if no_cost > 0 else 0

                opportunity = {
                    'market_id': market_id,
                    'question': market['question'],
                    'threshold': active_threshold_name,
                    'threshold_value': threshold_value,
                    'no_cost': no_cost,
                    'profit': profit,
                    'roi': roi,
                    'volume': market['volume'],
                    'closes_at': market['closedTime'],
                    'timestamp': datetime.now().isoformat(),
                    'market_data': market_data
                }

                opportunities.append(opportunity)

                print(f"[OPPORTUNITY] Market {market_id}: NO=${no_cost:.4f}, Profit=${profit:.4f}, ROI={roi:.2f}%")

        print(f"[SCAN] Found {len(opportunities)} opportunities")

        return opportunities

    async def notify_opportunity(self, opportunity: Dict):
        """通知发现的机会"""
        if not self.config['telegram']['notify_opportunities']:
            return

        message = f"""
🎯 <b>New Arbitrage Opportunity</b>

Market ID: {opportunity['market_id']}
Question: {opportunity['question'][:100]}...

💰 <b>Trade Details:</b>
NO Total Cost: ${opportunity['no_cost']:.4f}
Threshold: ${opportunity['threshold_value']:.2f}
Expected Profit: ${opportunity['profit']:.4f}
Expected ROI: {opportunity['roi']:.2f}%

📊 <b>Market Info:</b>
Volume: ${opportunity['volume']:,.0f}
Closes: {opportunity['closes_at']}

Strategy: {opportunity['threshold'].upper()}
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

⚠️ Waiting for approval to execute
"""

        await self.send_telegram_message(message)

    def execute_trade(self, opportunity: Dict) -> Dict:
        """执行交易"""
        market_id = opportunity['market_id']
        no_cost = opportunity['no_cost']

        print(f"\n[TRADE] Executing trade for market {market_id}")

        # 检查每日交易限制
        if self.daily_trade_count >= self.max_daily_trades:
            return {
                'success': False,
                'reason': 'Daily trade limit reached',
                'market_id': market_id
            }

        # 计算仓位大小
        position_size = min(self.max_position_size, self.max_position_size * 0.1)

        if not self.poly_client:
            return {
                'success': False,
                'reason': 'Polymarket client not initialized',
                'market_id': market_id
            }

        try:
            market_data = opportunity['market_data']
            market = market_data['market']

            orders = []

            for outcome in market.get('outcomes', []):
                outcome_id = outcome['id']
                yes_price = outcome.get('last_price', 0.5)
                no_price = 1.0 - yes_price

                order = self.poly_client.create_order(
                    market_id=market_id,
                    outcome_id=outcome_id,
                    side='BUY',
                    size=position_size / len(market['outcomes']),
                    price=no_price,
                    order_type='LIMIT'
                )

                orders.append(order)
                print(f"[TRADE] Placed order for outcome {outcome_id}: {order}")

            self.daily_trade_count += 1

            trade_record = {
                'timestamp': datetime.now().isoformat(),
                'market_id': market_id,
                'question': opportunity['question'],
                'no_cost': no_cost,
                'expected_profit': opportunity['profit'],
                'expected_roi': opportunity['roi'],
                'position_size': position_size,
                'volume': opportunity['volume'],
                'orders': orders,
                'status': 'executed'
            }

            self.trade_history.append(trade_record)

            return {
                'success': True,
                'trade': trade_record,
                'orders': orders
            }

        except Exception as e:
            print(f"[ERROR] Trade execution failed: {e}")
            return {
                'success': False,
                'reason': str(e),
                'market_id': market_id
            }

    async def notify_trade_execution(self, result: Dict):
        """通知交易执行结果"""
        if not self.config['telegram']['notify_trades']:
            return

        if result['success']:
            trade = result['trade']
            message = f"""
✅ <b>Trade Executed</b>

Market ID: {trade['market_id']}
Question: {trade['question'][:100]}...

💵 <b>Execution Details:</b>
Position Size: ${trade['position_size']:.2f}
Expected Profit: ${trade['expected_profit']:.4f}
Expected ROI: {trade['expected_roi']:.2f}%

Orders: {len(trade['orders'])} orders placed
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

📊 Daily trades: {self.daily_trade_count}/{self.max_daily_trades}
"""
        else:
            message = f"""
❌ <b>Trade Failed</b>

Market ID: {result['market_id']}
Reason: {result['reason']}

Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""

        await self.send_telegram_message(message)

    async def run_scan_cycle(self):
        """运行一次扫描周期"""
        # 检查是否需要重置每日计数
        current_date = datetime.now().date()
        if current_date > self.last_reset_date:
            self.daily_trade_count = 0
            self.last_reset_date = current_date
            await self.send_telegram_message("🔄 Daily trade counter reset")

        # 扫描机会
        opportunities = self.scan_opportunities()

        # 处理每个机会
        for opportunity in opportunities:
            opp_id = f"{opportunity['market_id']}_{opportunity['threshold']}"

            # 检查是否已经通知过
            if opp_id in self.opportunities_cache:
                continue

            # 通知机会
            await self.notify_opportunity(opportunity)

            # 缓存机会
            self.opportunities_cache[opp_id] = opportunity

            # 如果不需要手动批准，自动执行
            if not self.config['risk']['require_manual_approval']:
                result = self.execute_trade(opportunity)
                await self.notify_trade_execution(result)
            else:
                print(f"[WAITING] Opportunity {opp_id} waiting for manual approval")

    async def start(self):
        """启动Bot"""
        print("\n" + "=" * 80)
        print("Polymarket Trading Bot Starting (DuckDB Optimized)")
        print("=" * 80)

        await self.send_telegram_message(f"""
🤖 <b>Polymarket Trading Bot Started</b>
<i>DuckDB Optimized Version</i>

Strategy: {self.config['strategy']['active_threshold']} (${self.thresholds[self.config['strategy']['active_threshold']]:.2f})
Min Volume: ${self.min_volume:,}
Max Position: ${self.max_position_size:.2f}
Max Daily Trades: {self.max_daily_trades}

Manual Approval: {'Yes' if self.config['risk']['require_manual_approval'] else 'No'}
Scan Interval: {self.config['scan_interval']}s

Markets Loaded: {self.db.get_markets_count()}
Status: ✅ Running
""")

        self.running = True

        while self.running:
            try:
                await self.run_scan_cycle()
                await asyncio.sleep(self.config['scan_interval'])

            except KeyboardInterrupt:
                print("\n[STOP] Keyboard interrupt received")
                break
            except Exception as e:
                error_msg = f"[ERROR] Scan cycle failed: {e}"
                print(error_msg)

                if self.config['telegram']['notify_errors']:
                    await self.send_telegram_message(f"⚠️ <b>Error</b>\n\n{error_msg}")

                await asyncio.sleep(60)

        await self.send_telegram_message("🛑 <b>Trading Bot Stopped</b>")
        self.save_trade_history()
        self.db.close()

    def stop(self):
        """停止Bot"""
        self.running = False

    def save_trade_history(self):
        """保存交易历史"""
        if self.trade_history:
            filename = f"trade_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(self.trade_history, f, indent=2, ensure_ascii=False)
            print(f"[OK] Trade history saved to {filename}")


async def main():
    """主函数"""
    bot = PolymarketTradingBot()

    try:
        await bot.start()
    except KeyboardInterrupt:
        print("\n[STOP] Bot stopped by user")
    finally:
        bot.save_trade_history()
        bot.db.close()


if __name__ == "__main__":
    asyncio.run(main())
