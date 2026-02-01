#!/usr/bin/env python3
"""
Polymarket鑷姩浜ゆ槗Bot
闆嗘垚Telegram閫氱煡鍜屽疄鏃朵氦鏄撴墽琛?"""

import asyncio
import os
import json
import time
from datetime import datetime
from typing import Dict, List, Optional
import pandas as pd
import requests
from dotenv import load_dotenv

# Polymarket API (浣跨敤瀹樻柟py-clob-client)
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


class PolymarketTradingBot:
    """Polymarket鑷姩浜ゆ槗鏈哄櫒浜?""

    def __init__(self, config_file='bot_config.json'):
        """鍒濆鍖朆ot"""
        load_dotenv()

        # 鍔犺浇閰嶇疆
        self.config = self._load_config(config_file)

        # Polymarket瀹㈡埛绔?        self.poly_client = None
        self._init_polymarket_client()

        # Telegram Bot
        self.telegram_bot = None
        self._init_telegram_bot()

        # 浜ゆ槗鍘嗗彶
        self.trade_history = []
        self.opportunities_cache = {}

        # 绛栫暐鍙傛暟
        self.thresholds = self.config['strategy']['thresholds']
        self.min_volume = self.config['strategy']['min_volume']
        self.max_position_size = self.config['risk']['max_position_size']
        self.max_daily_trades = self.config['risk']['max_daily_trades']

        # 杩愯鐘舵€?        self.running = False
        self.daily_trade_count = 0
        self.last_reset_date = datetime.now().date()

    def _load_config(self, config_file):
        """鍔犺浇閰嶇疆鏂囦欢"""
        if os.path.exists(config_file):
            with open(config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        else:
            print(f"[WARNING] Config file {config_file} not found, using defaults")
            return self._default_config()

    def _default_config(self):
        """榛樿閰嶇疆"""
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
            "scan_interval": 300
        }

    def _init_polymarket_client(self):
        """鍒濆鍖朠olymarket瀹㈡埛绔?""
        try:
            private_key = os.getenv('POLYMARKET_PRIVATE_KEY')

            if not private_key:
                print("[WARNING] POLYMARKET_PRIVATE_KEY not set in environment")
                print("Set it in .env file or environment variables")
                return

            if ClobClient is None:
                print("[ERROR] py-clob-client not available")
                return

            # 鍒濆鍖栧鎴风锛圥olygon缃戠粶锛?            self.poly_client = ClobClient(
                key=private_key,
                chain_id=POLYGON,
                signature_type=2,  # EOA wallet
                funder=os.getenv('POLYMARKET_FUNDER_ADDRESS')
            )

            print("[OK] Polymarket client initialized")

        except Exception as e:
            print(f"[ERROR] Failed to initialize Polymarket client: {e}")

    def _init_telegram_bot(self):
        """鍒濆鍖朤elegram Bot"""
        try:
            bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
            self.telegram_chat_id = os.getenv('TELEGRAM_CHAT_ID')

            if not bot_token or not self.telegram_chat_id:
                print("[WARNING] TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID not set")
                print("Telegram notifications will be disabled")
                return

            if Bot is None:
                print("[ERROR] python-telegram-bot not available")
                return

            self.telegram_bot = Bot(token=bot_token)
            print("[OK] Telegram bot initialized")

        except Exception as e:
            print(f"[ERROR] Failed to initialize Telegram bot: {e}")

    async def send_telegram_message(self, message: str, parse_mode='HTML'):
        """鍙戦€乀elegram娑堟伅"""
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

    def get_market_data(self, market_id: int) -> Optional[Dict]:
        """鑾峰彇甯傚満瀹炴椂鏁版嵁"""
        if not self.poly_client:
            return None

        try:
            # 鑾峰彇甯傚満淇℃伅
            market = self.poly_client.get_market(market_id)

            # 鑾峰彇璁㈠崟绨?            orderbook = self.poly_client.get_order_book(market_id)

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
        """璁＄畻涔板叆鎵€鏈塏O鐨勬€绘垚鏈?""
        try:
            orderbook = market_data['orderbook']
            market = market_data['market']

            total_cost = 0.0

            # 閬嶅巻鎵€鏈夌粨鏋滅殑NO璁㈠崟
            for outcome in market.get('outcomes', []):
                outcome_id = outcome['id']

                # 鑾峰彇璇ョ粨鏋滅殑NO asks
                # NO鐨刟sk = 1 - YES鐨刡id
                yes_bids = orderbook.get(outcome_id, {}).get('bids', [])

                if yes_bids:
                    best_yes_bid = max([b['price'] for b in yes_bids])
                    no_ask = 1.0 - best_yes_bid
                    total_cost += no_ask
                else:
                    # 濡傛灉娌℃湁璁㈠崟锛屼娇鐢╨ast price浼扮畻
                    last_price = outcome.get('last_price', 0.5)
                    no_ask = 1.0 - last_price
                    total_cost += no_ask

            return total_cost

        except Exception as e:
            print(f"[ERROR] Failed to calculate NO cost: {e}")
            return None

    def scan_opportunities(self) -> List[Dict]:
        """鎵弿濂楀埄鏈轰細"""
        print(f"\n[SCAN] Starting opportunity scan at {datetime.now()}")

        opportunities = []

        # 鍔犺浇甯傚満鍒楄〃
        try:
            markets_df = pd.read_csv('filtered_weather_markets_sample.csv')
        except FileNotFoundError:
            print("[ERROR] filtered_weather_markets_sample.csv not found")
            return opportunities

        # 浣跨敤娲昏穬闃堝€?        active_threshold_name = self.config['strategy']['active_threshold']
        threshold_value = self.thresholds[active_threshold_name]

        print(f"[SCAN] Using {active_threshold_name} threshold: ${threshold_value:.2f}")

        # 鎵弿姣忎釜甯傚満
        for idx, market in markets_df.iterrows():
            market_id = market['id']

            # 鑾峰彇瀹炴椂鏁版嵁
            market_data = self.get_market_data(market_id)

            if not market_data:
                continue

            # 璁＄畻NO鎬绘垚鏈?            no_cost = self.calculate_no_total_cost(market_data)

            if no_cost is None:
                continue

            # 妫€鏌ユ槸鍚︾鍚堥槇鍊?            if no_cost <= threshold_value:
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
                    'timestamp': datetime.now().isoformat(),
                    'market_data': market_data
                }

                opportunities.append(opportunity)

                print(f"[OPPORTUNITY] Market {market_id}: NO=${no_cost:.4f}, Profit=${profit:.4f}, ROI={roi:.2f}%")

        print(f"[SCAN] Found {len(opportunities)} opportunities")

        return opportunities

    async def notify_opportunity(self, opportunity: Dict):
        """閫氱煡鍙戠幇鐨勬満浼?""
        if not self.config['telegram']['notify_opportunities']:
            return

        message = f"""
馃幆 <b>New Arbitrage Opportunity</b>

Market ID: {opportunity['market_id']}
Question: {opportunity['question'][:100]}

馃挵 <b>Trade Details:</b>
NO Total Cost: ${opportunity['no_cost']:.4f}
Threshold: ${opportunity['threshold_value']:.2f}
Expected Profit: ${opportunity['profit']:.4f}
Expected ROI: {opportunity['roi']:.2f}%

Strategy: {opportunity['threshold'].upper()}
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

鈿狅笍 Waiting for approval to execute
"""

        await self.send_telegram_message(message)

    def execute_trade(self, opportunity: Dict) -> Dict:
        """鎵ц浜ゆ槗"""
        market_id = opportunity['market_id']
        no_cost = opportunity['no_cost']

        print(f"\n[TRADE] Executing trade for market {market_id}")

        # 妫€鏌ユ瘡鏃ヤ氦鏄撻檺鍒?        if self.daily_trade_count >= self.max_daily_trades:
            return {
                'success': False,
                'reason': 'Daily trade limit reached',
                'market_id': market_id
            }

        # 璁＄畻浠撲綅澶у皬
        position_size = min(self.max_position_size, self.max_position_size * 0.1)  # 淇濆畧璧疯鐢?0%

        if not self.poly_client:
            return {
                'success': False,
                'reason': 'Polymarket client not initialized',
                'market_id': market_id
            }

        try:
            market_data = opportunity['market_data']
            market = market_data['market']

            # 瀵规瘡涓粨鏋滀笅NO璁㈠崟
            orders = []

            for outcome in market.get('outcomes', []):
                outcome_id = outcome['id']

                # 璁＄畻NO浠锋牸锛? - YES浠锋牸锛?                yes_price = outcome.get('last_price', 0.5)
                no_price = 1.0 - yes_price

                # 涓嬮檺浠峰崟
                order = self.poly_client.create_order(
                    market_id=market_id,
                    outcome_id=outcome_id,
                    side='BUY',  # 涔癗O
                    size=position_size / len(market['outcomes']),
                    price=no_price,
                    order_type='LIMIT'
                )

                orders.append(order)
                print(f"[TRADE] Placed order for outcome {outcome_id}: {order}")

            # 鏇存柊浜ゆ槗璁℃暟
            self.daily_trade_count += 1

            # 璁板綍浜ゆ槗
            trade_record = {
                'timestamp': datetime.now().isoformat(),
                'market_id': market_id,
                'question': opportunity['question'],
                'no_cost': no_cost,
                'expected_profit': opportunity['profit'],
                'expected_roi': opportunity['roi'],
                'position_size': position_size,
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
        """閫氱煡浜ゆ槗鎵ц缁撴灉"""
        if not self.config['telegram']['notify_trades']:
            return

        if result['success']:
            trade = result['trade']
            message = f"""
鉁?<b>Trade Executed</b>

Market ID: {trade['market_id']}
Question: {trade['question'][:100]}

馃挼 <b>Execution Details:</b>
Position Size: ${trade['position_size']:.2f}
Expected Profit: ${trade['expected_profit']:.4f}
Expected ROI: {trade['expected_roi']:.2f}%

Orders: {len(trade['orders'])} orders placed
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

馃搳 Daily trades: {self.daily_trade_count}/{self.max_daily_trades}
"""
        else:
            message = f"""
鉂?<b>Trade Failed</b>

Market ID: {result['market_id']}
Reason: {result['reason']}

Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""

        await self.send_telegram_message(message)

    async def run_scan_cycle(self):
        """杩愯涓€娆℃壂鎻忓懆鏈?""
        # 妫€鏌ユ槸鍚﹂渶瑕侀噸缃瘡鏃ヨ鏁?        current_date = datetime.now().date()
        if current_date > self.last_reset_date:
            self.daily_trade_count = 0
            self.last_reset_date = current_date
            await self.send_telegram_message("馃攧 Daily trade counter reset")

        # 鎵弿鏈轰細
        opportunities = self.scan_opportunities()

        # 澶勭悊姣忎釜鏈轰細
        for opportunity in opportunities:
            opp_id = f"{opportunity['market_id']}_{opportunity['threshold']}"

            # 妫€鏌ユ槸鍚﹀凡缁忛€氱煡杩?            if opp_id in self.opportunities_cache:
                continue

            # 閫氱煡鏈轰細
            await self.notify_opportunity(opportunity)

            # 缂撳瓨鏈轰細
            self.opportunities_cache[opp_id] = opportunity

            # 濡傛灉涓嶉渶瑕佹墜鍔ㄦ壒鍑嗭紝鑷姩鎵ц
            if not self.config['risk']['require_manual_approval']:
                result = self.execute_trade(opportunity)
                await self.notify_trade_execution(result)
            else:
                print(f"[WAITING] Opportunity {opp_id} waiting for manual approval")

    async def start(self):
        """鍚姩Bot"""
        print("\n" + "=" * 80)
        print("Polymarket Trading Bot Starting")
        print("=" * 80)

        # 鍙戦€佸惎鍔ㄦ秷鎭?        await self.send_telegram_message("""
馃 <b>Polymarket Trading Bot Started</b>

Strategy: Plan 1 Optimized
Threshold: {threshold} (${value:.2f})
Min Volume: ${min_vol:,}
Max Position: ${max_pos:.2f}
Max Daily Trades: {max_trades}

Manual Approval: {approval}
Scan Interval: {interval}s

Status: 鉁?Running
""".format(
            threshold=self.config['strategy']['active_threshold'],
            value=self.thresholds[self.config['strategy']['active_threshold']],
            min_vol=self.min_volume,
            max_pos=self.max_position_size,
            max_trades=self.max_daily_trades,
            approval='Yes' if self.config['risk']['require_manual_approval'] else 'No',
            interval=self.config['scan_interval']
        ))

        self.running = True

        # 涓诲惊鐜?        while self.running:
            try:
                await self.run_scan_cycle()

                # 绛夊緟涓嬩竴娆℃壂鎻?                await asyncio.sleep(self.config['scan_interval'])

            except KeyboardInterrupt:
                print("\n[STOP] Keyboard interrupt received")
                break
            except Exception as e:
                error_msg = f"[ERROR] Scan cycle failed: {e}"
                print(error_msg)

                if self.config['telegram']['notify_errors']:
                    await self.send_telegram_message(f"鈿狅笍 <b>Error</b>\n\n{error_msg}")

                # 鐭殏绛夊緟鍚庨噸璇?                await asyncio.sleep(60)

        # 鍙戦€佸仠姝㈡秷鎭?        await self.send_telegram_message("馃洃 <b>Trading Bot Stopped</b>")

        # 淇濆瓨浜ゆ槗鍘嗗彶
        self.save_trade_history()

    def stop(self):
        """鍋滄Bot"""
        self.running = False

    def save_trade_history(self):
        """淇濆瓨浜ゆ槗鍘嗗彶"""
        if self.trade_history:
            filename = f"trade_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(self.trade_history, f, indent=2, ensure_ascii=False)
            print(f"[OK] Trade history saved to {filename}")


async def main():
    """涓诲嚱鏁?""
    bot = PolymarketTradingBot()

    try:
        await bot.start()
    except KeyboardInterrupt:
        print("\n[STOP] Bot stopped by user")
    finally:
        bot.save_trade_history()


if __name__ == "__main__":
    asyncio.run(main())

