#!/usr/bin/env python3
"""
快速处理天气市场数据 - 优化版本
使用WHERE IN而不是JOIN来提高性能
"""

import duckdb
import os
import time
import pandas as pd

def process_weather_markets_fast():
    print("=" * 80)
    print("Polymarket 天气市场数据处理 - 快速版本")
    print("=" * 80)

    overall_start = time.time()

    # 步骤1：读取已筛选的市场ID
    print("\n步骤1：读取筛选后的市场列表...")
    markets_df = pd.read_csv('filtered_weather_markets_sample.csv')
    market_ids = markets_df['id'].tolist()
    print(f"  市场数量: {len(market_ids)}")

    # 创建DuckDB连接
    print("\n初始化DuckDB连接...")
    conn = duckdb.connect(':memory:')
    conn.execute("SET memory_limit='8GB'")
    conn.execute("SET threads TO 4")

    # 注册markets表
    conn.register('markets_lookup', markets_df)

    # 步骤2：提取trades数据
    print("\n" + "=" * 80)
    print("步骤2：从trades.csv提取相关交易")
    print("=" * 80)

    step2_start = time.time()

    # 构建market_ids字符串
    market_ids_str = ','.join(map(str, market_ids))

    print(f"查询trades.csv中的 {len(market_ids)} 个市场...")
    print("这可能需要10-20分钟，请耐心等待...")

    trades_query = f"""
        SELECT
            t.*,
            m.question,
            m.market_slug,
            m.ticker
        FROM read_csv_auto('processed/trades.csv') t
        LEFT JOIN markets_lookup m ON t.market_id = m.id
        WHERE t.market_id IN ({market_ids_str})
        ORDER BY t.timestamp
    """

    trades_df = conn.execute(trades_query).fetchdf()

    step2_time = time.time() - step2_start
    print(f"\n[OK] 提取到 {len(trades_df):,} 条交易记录")
    print(f"  耗时: {step2_time/60:.2f} 分钟")

    if len(trades_df) > 0:
        print(f"\n交易数据统计：")
        print(f"  时间范围: {trades_df['timestamp'].min()} 至 {trades_df['timestamp'].max()}")
        print(f"  总交易金额: ${trades_df['usd_amount'].sum():,.2f}")
        print(f"  平均交易金额: ${trades_df['usd_amount'].mean():,.2f}")
        print(f"  唯一市场数: {trades_df['market_id'].nunique()}")

        # 保存结果
        output_file = "weather_market_analysis_sample.csv"
        print(f"\n保存到 {output_file}...")
        trades_df.to_csv(output_file, index=False)
        print(f"  文件大小: {os.path.getsize(output_file)/(1024**2):.2f} MB")
        print(f"  [OK] 完成！")
    else:
        print("\n[WARNING] 未找到相关交易数据")

    # 步骤3：提取orderFilled数据（可选，跳过以节省时间）
    print("\n" + "=" * 80)
    print("步骤3：跳过orderFilled.csv以节省时间")
    print("=" * 80)
    print("如需orderFilled数据，请修改脚本启用此部分")

    total_time = time.time() - overall_start

    print("\n" + "=" * 80)
    print("处理完成！")
    print("=" * 80)
    print(f"\n总耗时: {total_time/60:.2f} 分钟")
    print(f"\n输出文件:")
    print(f"  1. filtered_weather_markets_sample.csv - 市场列表")
    if len(trades_df) > 0:
        print(f"  2. weather_market_analysis_sample.csv - 交易数据")

    conn.close()

if __name__ == "__main__":
    try:
        process_weather_markets_fast()
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
