#!/usr/bin/env python3
"""
从markets.csv筛选天气相关市场，并匹配交易数据
用于回测天气预测市场的策略
"""

import duckdb
import os
import time

def extract_weather_backtest_data():
    """
    提取天气相关市场的回测数据
    """
    print("=" * 80)
    print("天气市场回测数据提取工具")
    print("=" * 80)

    # 创建DuckDB连接
    conn = duckdb.connect(':memory:')
    conn.execute("SET memory_limit='8GB'")
    conn.execute("SET threads TO 4")

    start_time = time.time()

    # 步骤1: 从markets.csv筛选天气相关市场
    print("\n步骤1: 筛选天气相关市场...")

    weather_keywords = [
        'temperature', 'snow', 'earthquake', 'weather', 'rain',
        'hurricane', 'tornado', 'flood', 'drought', 'storm',
        'heat', 'cold', 'wind', 'climate'
    ]

    # 构建LIKE条件
    like_conditions = " OR ".join([f"LOWER(question) LIKE '%{kw}%'" for kw in weather_keywords])

    weather_markets_query = f"""
        SELECT
            id as market_id,
            question,
            market_slug,
            token1,
            token2,
            condition_id,
            volume,
            ticker,
            createdAt,
            closedTime
        FROM read_csv_auto('markets.csv')
        WHERE {like_conditions}
    """

    print(f"搜索关键词: {', '.join(weather_keywords)}")
    weather_markets = conn.execute(weather_markets_query).fetchdf()
    print(f"找到 {len(weather_markets)} 个天气相关市场")

    if len(weather_markets) == 0:
        print("没有找到天气相关市场，程序退出")
        return

    # 显示一些示例市场
    print("\n示例市场:")
    for idx, row in weather_markets.head(5).iterrows():
        print(f"  - [{row['market_id']}] {row['question'][:80]}...")

    # 将天气市场保存为临时表
    conn.register('weather_markets', weather_markets)

    # 步骤2: 从trades.csv匹配交易数据
    print(f"\n步骤2: 从trades.csv匹配交易数据...")
    trades_query = """
        SELECT
            t.*,
            m.question,
            m.market_slug,
            m.ticker
        FROM read_csv_auto('processed/trades.csv') t
        INNER JOIN weather_markets m ON t.market_id = m.market_id
        ORDER BY t.timestamp
    """

    print("正在查询trades.csv（这可能需要几分钟）...")
    trades_df = conn.execute(trades_query).fetchdf()
    print(f"从trades.csv匹配到 {len(trades_df):,} 条交易记录")

    # 步骤3: 从orderFilled.csv匹配交易数据
    print(f"\n步骤3: 从orderFilled.csv匹配交易数据...")

    # 将token1和token2转换为列表以便匹配
    conn.register('trades_data', trades_df)

    orderfilled_query = """
        SELECT
            o.*,
            m.market_id,
            m.question,
            m.market_slug,
            m.ticker,
            CASE
                WHEN CAST(o.makerAssetId AS VARCHAR) = CAST(m.token1 AS VARCHAR) THEN 'token1'
                WHEN CAST(o.makerAssetId AS VARCHAR) = CAST(m.token2 AS VARCHAR) THEN 'token2'
                ELSE 'unknown'
            END as maker_token_type,
            CASE
                WHEN CAST(o.takerAssetId AS VARCHAR) = CAST(m.token1 AS VARCHAR) THEN 'token1'
                WHEN CAST(o.takerAssetId AS VARCHAR) = CAST(m.token2 AS VARCHAR) THEN 'token2'
                ELSE 'unknown'
            END as taker_token_type
        FROM read_csv_auto('goldsky/orderFilled.csv') o
        INNER JOIN weather_markets m
            ON (CAST(o.makerAssetId AS VARCHAR) = CAST(m.token1 AS VARCHAR)
                OR CAST(o.makerAssetId AS VARCHAR) = CAST(m.token2 AS VARCHAR)
                OR CAST(o.takerAssetId AS VARCHAR) = CAST(m.token1 AS VARCHAR)
                OR CAST(o.takerAssetId AS VARCHAR) = CAST(m.token2 AS VARCHAR))
        ORDER BY o.timestamp
    """

    print("正在查询orderFilled.csv（这可能需要几分钟）...")
    orderfilled_df = conn.execute(orderfilled_query).fetchdf()
    print(f"从orderFilled.csv匹配到 {len(orderfilled_df):,} 条订单记录")

    # 步骤4: 生成综合回测数据文件
    print(f"\n步骤4: 生成回测数据文件...")

    # 保存trades数据
    output_trades = "weather_backtest_trades.csv"
    trades_df.to_csv(output_trades, index=False)
    print(f"✓ 保存trades数据到: {output_trades}")
    print(f"  文件大小: {os.path.getsize(output_trades) / (1024**2):.2f} MB")

    # 保存orderFilled数据
    output_orders = "weather_backtest_orders.csv"
    orderfilled_df.to_csv(output_orders, index=False)
    print(f"✓ 保存订单数据到: {output_orders}")
    print(f"  文件大小: {os.path.getsize(output_orders) / (1024**2):.2f} MB")

    # 保存天气市场列表
    output_markets = "weather_markets.csv"
    weather_markets.to_csv(output_markets, index=False)
    print(f"✓ 保存市场列表到: {output_markets}")
    print(f"  文件大小: {os.path.getsize(output_markets) / (1024**2):.2f} MB")

    # 生成统计报告
    print(f"\n" + "=" * 80)
    print("数据统计报告")
    print("=" * 80)
    print(f"天气相关市场数量: {len(weather_markets):,}")
    print(f"交易记录总数: {len(trades_df):,}")
    print(f"订单记录总数: {len(orderfilled_df):,}")

    if len(trades_df) > 0:
        print(f"\nTrades数据时间范围:")
        print(f"  最早: {trades_df['timestamp'].min()}")
        print(f"  最晚: {trades_df['timestamp'].max()}")
        print(f"  总交易金额(USD): ${trades_df['usd_amount'].sum():,.2f}")

    if len(orderfilled_df) > 0:
        print(f"\nOrderFilled数据时间范围:")
        print(f"  最早时间戳: {orderfilled_df['timestamp'].min()}")
        print(f"  最晚时间戳: {orderfilled_df['timestamp'].max()}")

    elapsed_time = time.time() - start_time
    print(f"\n总耗时: {elapsed_time:.2f} 秒")
    print("=" * 80)
    print("完成!")

    conn.close()

if __name__ == "__main__":
    extract_weather_backtest_data()
