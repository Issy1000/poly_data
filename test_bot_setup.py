#!/usr/bin/env python3
"""
Bot设置测试脚本
用于验证所有配置是否正确
"""

import os
import sys
from dotenv import load_dotenv

def test_environment_variables():
    """测试环境变量"""
    print("\n" + "=" * 80)
    print("1. Testing Environment Variables")
    print("=" * 80)

    load_dotenv()

    required_vars = {
        'POLYMARKET_PRIVATE_KEY': 'Polymarket私钥',
        'TELEGRAM_BOT_TOKEN': 'Telegram Bot Token',
        'TELEGRAM_CHAT_ID': 'Telegram Chat ID'
    }

    all_set = True

    for var, description in required_vars.items():
        value = os.getenv(var)
        if value:
            # 隐藏敏感信息
            if 'KEY' in var or 'TOKEN' in var:
                masked = value[:6] + '...' + value[-4:] if len(value) > 10 else '***'
                print(f"  [OK] {description}: {masked}")
            else:
                print(f"  [OK] {description}: {value}")
        else:
            print(f"  [FAIL] {description}: NOT SET")
            all_set = False

    return all_set


def test_polymarket_client():
    """测试Polymarket连接"""
    print("\n" + "=" * 80)
    print("2. Testing Polymarket Client")
    print("=" * 80)

    try:
        from py_clob_client.client import ClobClient
        from py_clob_client.constants import POLYGON
        print("  [OK] py-clob-client installed")

        private_key = os.getenv('POLYMARKET_PRIVATE_KEY')
        if not private_key:
            print("  [SKIP] Private key not set, skipping connection test")
            return False

        try:
            client = ClobClient(
                host="https://clob.polymarket.com",
                key=private_key,
                chain_id=POLYGON
            )
            print("  [OK] Polymarket client initialized")
            print("  [OK] Client ready for trading")
            return True
        except Exception as e:
            print(f"  [FAIL] Failed to initialize client: {e}")
            return False
    except ImportError:
        print("  [FAIL] py-clob-client not installed")
        return False


async def test_telegram_bot():
    """测试Telegram Bot"""
    print("\n" + "=" * 80)
    print("3. Testing Telegram Bot")
    print("=" * 80)

    try:
        from telegram import Bot
        print("  [OK] python-telegram-bot installed")

        bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
        chat_id = os.getenv('TELEGRAM_CHAT_ID')

        if not bot_token or not chat_id:
            print("  [SKIP] Bot token or chat ID not set")
            return False

        try:
            bot = Bot(token=bot_token)
            print("  [OK] Telegram bot initialized")

            # 发送测试消息
            await bot.send_message(
                chat_id=chat_id,
                text="🧪 <b>Test Message</b>\n\nYour Polymarket Bot is configured correctly!",
                parse_mode='HTML'
            )
            print("  [OK] Test message sent successfully")
            print(f"       Check your Telegram (Chat ID: {chat_id})")

            return True

        except Exception as e:
            print(f"  [FAIL] Failed to send message: {e}")
            print("         Make sure you've started a chat with your bot (/start)")
            return False

    except ImportError:
        print("  [FAIL] python-telegram-bot not installed")
        return False


def test_data_files():
    """测试数据文件"""
    print("\n" + "=" * 80)
    print("4. Testing Data Files")
    print("=" * 80)

    required_files = [
        'filtered_weather_markets_sample.csv',
        'bot_config.json'
    ]

    all_exist = True

    for filename in required_files:
        if os.path.exists(filename):
            size = os.path.getsize(filename)
            print(f"  [OK] {filename} ({size:,} bytes)")
        else:
            print(f"  [FAIL] {filename} not found")
            all_exist = False

    return all_exist


def test_dependencies():
    """测试Python依赖"""
    print("\n" + "=" * 80)
    print("5. Testing Python Dependencies")
    print("=" * 80)

    required_packages = {
        'pandas': 'pandas',
        'numpy': 'numpy',
        'requests': 'requests',
        'dotenv': 'python-dotenv',
        'py_clob_client': 'py-clob-client',
        'telegram': 'python-telegram-bot'
    }

    all_installed = True

    for package, pip_name in required_packages.items():
        try:
            __import__(package)
            print(f"  [OK] {pip_name}")
        except ImportError:
            print(f"  [FAIL] {pip_name} not installed")
            print(f"         Run: pip install {pip_name}")
            all_installed = False

    return all_installed


def test_config():
    """测试配置文件"""
    print("\n" + "=" * 80)
    print("6. Testing Configuration")
    print("=" * 80)

    try:
        import json
        with open('bot_config.json', 'r') as f:
            config = json.load(f)

        print("  [OK] bot_config.json loaded")

        # 检查关键配置
        checks = [
            ('strategy.active_threshold', config.get('strategy', {}).get('active_threshold')),
            ('risk.max_position_size', config.get('risk', {}).get('max_position_size')),
            ('risk.max_daily_trades', config.get('risk', {}).get('max_daily_trades')),
            ('scan_interval', config.get('scan_interval'))
        ]

        for key, value in checks:
            if value is not None:
                print(f"  [OK] {key}: {value}")
            else:
                print(f"  [WARN] {key}: not set")

        # 安全检查
        if config.get('risk', {}).get('require_manual_approval') == False:
            print("\n  [WARNING] Manual approval is DISABLED")
            print("            Bot will execute trades automatically!")
        else:
            print("\n  [OK] Manual approval is ENABLED (safe mode)")

        return True

    except FileNotFoundError:
        print("  [FAIL] bot_config.json not found")
        return False
    except json.JSONDecodeError:
        print("  [FAIL] bot_config.json is not valid JSON")
        return False


async def run_all_tests():
    """运行所有测试"""
    print("\n" + "=" * 80)
    print("Polymarket Trading Bot - Setup Test")
    print("=" * 80)

    results = {
        'Environment Variables': test_environment_variables(),
        'Data Files': test_data_files(),
        'Dependencies': test_dependencies(),
        'Configuration': test_config(),
        'Polymarket Client': test_polymarket_client(),
        'Telegram Bot': await test_telegram_bot()
    }

    # 总结
    print("\n" + "=" * 80)
    print("Test Summary")
    print("=" * 80)

    passed = sum(1 for v in results.values() if v)
    total = len(results)

    for test, result in results.items():
        status = "[PASS]" if result else "[FAIL]"
        print(f"  {status} {test}")

    print(f"\nTotal: {passed}/{total} tests passed")

    if passed == total:
        print("\n✅ All tests passed! Your bot is ready to run.")
        print("\nNext steps:")
        print("  1. Review bot_config.json settings")
        print("  2. Run: python polymarket_trading_bot.py")
        print("  3. Monitor Telegram for notifications")
    else:
        print("\n❌ Some tests failed. Please fix the issues above.")
        print("\nRefer to BOT_SETUP_GUIDE.md for detailed setup instructions.")

    return passed == total


if __name__ == "__main__":
    import asyncio
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)
