#!/usr/bin/env python3
"""
Polymarket天气市场数据处理流程
处理超大CSV文件，筛选2025年天气相关市场并整合交易数据
"""

import duckdb
import os
import time
from datetime import datetime

def process_weather_markets():
    """
    主处理流程
    """
    print("=" * 80)
    print("Polymarket 天气市场数据处理")
    print("=" * 80)

    # 创建DuckDB连接
    print("\n初始化DuckDB连接...")
    conn = duckdb.connect(':memory:')
    conn.execute("SET memory_limit='8GB'")
    conn.execute("SET threads TO 4")

    overall_start = time.time()

    # ========================================================================
    # 第一步：筛选2025年创建的天气相关市场
    # ========================================================================
    print("\n" + "=" * 80)
    print("第一步：筛选天气相关市场")
    print("=" * 80)

    step1_start = time.time()

    # 定义天气关键词
    weather_keywords = [
        'temperature', 'snow', 'earthquake', 'rain', 'weather',
        'storm', 'hurricane', 'tornado', 'flood', 'drought'
    ]

    print(f"筛选条件：")
    print(f"  - 关键词: {', '.join(weather_keywords)}")
    print(f"  - 创建时间: 2025年")

    # 构建WHERE条件
    keyword_conditions = " OR ".join([
        f"LOWER(question) LIKE '%{kw}%'" for kw in weather_keywords
    ])

    filter_query = f"""
        SELECT
            id,
            createdAt,
            question,
            answer1,
            answer2,
            market_slug,
            token1,
            token2,
            condition_id,
            volume,
            ticker,
            closedTime
        FROM read_csv_auto('markets.csv')
        WHERE ({keyword_conditions})
          AND YEAR(CAST(createdAt AS TIMESTAMP)) = 2025
        ORDER BY createdAt
    """

    print("\n正在查询markets.csv...")
    filtered_markets = conn.execute(filter_query).fetchdf()

    print(f"\n[OK] 找到 {len(filtered_markets)} 个符合条件的天气市场")

    if len(filtered_markets) == 0:
        print("[WARNING] 未找到符合条件的市场，流程终止")
        conn.close()
        return

    # 限制只处理前300个市场（样本分析）
    sample_size = 300
    if len(filtered_markets) > sample_size:
        print(f"\n[INFO] 为提高处理速度，只分析前 {sample_size} 个市场作为样本")
        filtered_markets = filtered_markets.head(sample_size)
    else:
        print(f"\n[INFO] 处理全部 {len(filtered_markets)} 个市场")

    # 显示前5个市场示例
    print("\n前5个市场示例：")
    for idx, row in filtered_markets.head(5).iterrows():
        print(f"  [{row['id']}] {row['question'][:70]}...")

    # 保存筛选后的市场列表
    output_markets = "filtered_weather_markets_sample.csv"
    filtered_markets.to_csv(output_markets, index=False)

    step1_time = time.time() - step1_start
    print(f"\n[OK] 已保存到: {output_markets}")
    print(f"  文件大小: {os.path.getsize(output_markets) / 1024:.2f} KB")
    print(f"  耗时: {step1_time:.2f} 秒")

    # 将筛选后的市场注册为临时表
    conn.register('weather_markets', filtered_markets)

    # 提取市场ID列表用于后续匹配
    market_ids = filtered_markets['id'].tolist()
    print(f"\n将匹配 {len(market_ids)} 个市场ID到交易数据")

    # ========================================================================
    # 第二步：从trades.csv提取相关交易
    # ========================================================================
    print("\n" + "=" * 80)
    print("第二步：提取trades.csv中的相关交易")
    print("=" * 80)

    step2_start = time.time()

    trades_query = """
        SELECT
            t.timestamp,
            t.market_id,
            t.maker,
            t.taker,
            t.maker_direction,
            t.taker_direction,
            t.price,
            t.usd_amount,
            t.token_amount,
            t.transactionHash,
            m.question,
            m.market_slug,
            m.ticker
        FROM read_csv_auto('processed/trades.csv') t
        INNER JOIN weather_markets m ON t.market_id = m.id
        ORDER BY t.timestamp
    """

    print("正在查询processed/trades.csv（可能需要几分钟）...")
    trades_df = conn.execute(trades_query).fetchdf()

    step2_time = time.time() - step2_start
    print(f"\n[OK] 提取到 {len(trades_df):,} 条交易记录")
    print(f"  耗时: {step2_time:.2f} 秒")

    if len(trades_df) > 0:
        print(f"\n交易数据统计：")
        print(f"  时间范围: {trades_df['timestamp'].min()} 至 {trades_df['timestamp'].max()}")
        print(f"  总交易金额: ${trades_df['usd_amount'].sum():,.2f}")
        print(f"  平均交易金额: ${trades_df['usd_amount'].mean():,.2f}")
        print(f"  唯一市场数: {trades_df['market_id'].nunique()}")

    # ========================================================================
    # 第三步：从orderFilled.csv提取相关订单
    # ========================================================================
    print("\n" + "=" * 80)
    print("第三步：提取orderFilled.csv中的相关订单")
    print("=" * 80)

    step3_start = time.time()

    # 为了匹配orderFilled，需要使用token1和token2
    orderfilled_query = """
        SELECT
            o.timestamp,
            o.maker,
            o.taker,
            o.makerAssetId,
            o.takerAssetId,
            o.makerAmountFilled,
            o.takerAmountFilled,
            o.transactionHash,
            m.id as market_id,
            m.question,
            m.market_slug,
            CASE
                WHEN CAST(o.makerAssetId AS VARCHAR) = CAST(m.token1 AS VARCHAR) THEN 'token1'
                WHEN CAST(o.makerAssetId AS VARCHAR) = CAST(m.token2 AS VARCHAR) THEN 'token2'
                ELSE 'USDC'
            END as maker_asset_type,
            CASE
                WHEN CAST(o.takerAssetId AS VARCHAR) = CAST(m.token1 AS VARCHAR) THEN 'token1'
                WHEN CAST(o.takerAssetId AS VARCHAR) = CAST(m.token2 AS VARCHAR) THEN 'token2'
                ELSE 'USDC'
            END as taker_asset_type
        FROM read_csv_auto('goldsky/orderFilled.csv') o
        INNER JOIN weather_markets m
            ON (CAST(o.makerAssetId AS VARCHAR) = CAST(m.token1 AS VARCHAR)
                OR CAST(o.makerAssetId AS VARCHAR) = CAST(m.token2 AS VARCHAR)
                OR CAST(o.takerAssetId AS VARCHAR) = CAST(m.token1 AS VARCHAR)
                OR CAST(o.takerAssetId AS VARCHAR) = CAST(m.token2 AS VARCHAR))
        ORDER BY o.timestamp
    """

    print("正在查询goldsky/orderFilled.csv（可能需要几分钟）...")
    orders_df = conn.execute(orderfilled_query).fetchdf()

    step3_time = time.time() - step3_start
    print(f"\n[OK] 提取到 {len(orders_df):,} 条订单记录")
    print(f"  耗时: {step3_time:.2f} 秒")

    if len(orders_df) > 0:
        print(f"\n订单数据统计：")
        print(f"  时间戳范围: {orders_df['timestamp'].min()} 至 {orders_df['timestamp'].max()}")
        print(f"  唯一市场数: {orders_df['market_id'].nunique()}")

    # ========================================================================
    # 第四步：整合数据生成综合分析文件
    # ========================================================================
    print("\n" + "=" * 80)
    print("第四步：生成综合分析文件")
    print("=" * 80)

    step4_start = time.time()

    # 保存trades分析数据
    if len(trades_df) > 0:
        output_analysis = "weather_market_analysis_sample.csv"
        trades_df.to_csv(output_analysis, index=False)

        file_size = os.path.getsize(output_analysis)
        print(f"\n[OK] 综合分析文件已保存")
        print(f"  文件名: {output_analysis}")
        print(f"  大小: {file_size / (1024**2):.2f} MB")
        print(f"  记录数: {len(trades_df):,}")
        print(f"  字段: {', '.join(trades_df.columns.tolist())}")
    else:
        print("\n[WARNING] trades.csv中未找到相关交易数据")

    # 保存orderFilled数据（可选）
    if len(orders_df) > 0:
        output_orders = "weather_orders_raw_sample.csv"
        orders_df.to_csv(output_orders, index=False)
        print(f"\n[OK] 原始订单数据已保存")
        print(f"  文件名: {output_orders}")
        print(f"  大小: {os.path.getsize(output_orders) / (1024**2):.2f} MB")
        print(f"  记录数: {len(orders_df):,}")

    step4_time = time.time() - step4_start
    print(f"\n  耗时: {step4_time:.2f} 秒")

    # ========================================================================
    # 总结报告
    # ========================================================================
    total_time = time.time() - overall_start

    print("\n" + "=" * 80)
    print("处理完成 - 总结报告")
    print("=" * 80)

    print(f"\n[数据统计]")
    print(f"  天气市场数量: {len(filtered_markets)}")
    print(f"  交易记录数量: {len(trades_df):,}")
    print(f"  订单记录数量: {len(orders_df):,}")

    print(f"\n[输出文件]")
    print(f"  1. {output_markets} - 筛选后的市场列表")
    if len(trades_df) > 0:
        print(f"  2. {output_analysis} - 综合交易分析数据")
    if len(orders_df) > 0:
        print(f"  3. {output_orders} - 原始订单数据")

    print(f"\n[性能统计]")
    print(f"  步骤1 (筛选市场): {step1_time:.2f}s")
    print(f"  步骤2 (提取trades): {step2_time:.2f}s")
    print(f"  步骤3 (提取orders): {step3_time:.2f}s")
    print(f"  步骤4 (生成文件): {step4_time:.2f}s")
    print(f"  总耗时: {total_time:.2f}s")

    print("\n" + "=" * 80)
    print("[SUCCESS] 所有任务完成！")
    print("=" * 80)

    conn.close()

if __name__ == "__main__":
    try:
        process_weather_markets()
    except Exception as e:
        print(f"\n[ERROR] 错误: {e}")
        import traceback
        traceback.print_exc()
