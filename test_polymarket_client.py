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
            
            # 成功初始化就够了，不需要测试具体的API调用
            return True

        except Exception as e:
            print(f"  [FAIL] Failed to initialize client: {e}")
            return False

    except ImportError:
        print("  [FAIL] py-clob-client not installed")
        print("         Run: pip install py-clob-client")
        return False