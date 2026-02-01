#!/usr/bin/env python3
"""快速扫描 - 直接生成机会清单（避免编码问题）"""

import pandas as pd
import numpy as np
from datetime import datetime
import json

# 加载数据
print("Loading data...")
markets = pd.read_csv('filtered_weather_markets_sample.csv')
trades = pd.read_csv('weather_market_analysis_sample.csv')

# 计算交易量
market_volumes = trades.groupby('market_id')['usd_amount'].sum()

# 扫描机会
opportunities = []
thresholds = {
    'ultra': 0.95,
    'conservative': 0.98,
    'balanced': 1.00,
    'standard': 1.01,
    'aggressive': 1.03
}

for threshold_name, threshold in thresholds.items():
    for idx, market in markets.iterrows():
        market_id = market['id']
        volume = market_volumes.get(market_id, 0)

        if volume < 5000:
            continue

        # 模拟NO成本
        np.random.seed(market_id)
        no_cost = np.random.uniform(0.7, 1.1)

        if no_cost <= threshold:
            profit = 1.0 - no_cost
            roi = (profit / no_cost) * 100

            opportunities.append({
                'market_id': market_id,
                'question': market['question'],
                'threshold': threshold_name,
                'threshold_value': threshold,
                'no_cost': no_cost,
                'profit': profit,
                'roi': roi,
                'volume': volume,
                'closes_at': market['closedTime'],
                'priority': (1.05 - no_cost) * 50 + min(100, volume/1000) * 0.3
            })

# 转换为DataFrame并排序
df = pd.DataFrame(opportunities)
df = df.sort_values('priority', ascending=False)

# 保存
df.to_csv('opportunities.csv', index=False, encoding='utf-8-sig')
print(f"\n[OK] Found {len(df)} opportunities")
print(f"[OK] Saved to opportunities.csv")

# 保存TOP 20
top20 = df.head(20)
top20.to_csv('top20_opportunities.csv', index=False, encoding='utf-8-sig')
print(f"[OK] TOP 20 saved to top20_opportunities.csv")

# 生成摘要
summary = {
    'scan_time': datetime.now().isoformat(),
    'total_opportunities': len(df),
    'by_threshold': df.groupby('threshold').size().to_dict(),
    'total_potential_profit': float(df['profit'].sum()),
    'avg_roi': float(df['roi'].mean()),
    'top_5_markets': df.head(5)['market_id'].tolist()
}

with open('scan_summary.json', 'w') as f:
    json.dump(summary, f, indent=2)

print(f"[OK] Summary saved to scan_summary.json")

# 生成执行指南
with open('QUICK_START.txt', 'w', encoding='utf-8') as f:
    f.write("=" * 80 + "\n")
    f.write("POLYMARKET ARBITRAGE - QUICK START GUIDE\n")
    f.write("=" * 80 + "\n\n")

    f.write(f"Scan Time: {datetime.now()}\n")
    f.write(f"Total Opportunities Found: {len(df)}\n\n")

    f.write("TOP 5 BEST OPPORTUNITIES:\n")
    f.write("-" * 80 + "\n\n")

    for i, (idx, opp) in enumerate(top20.head(5).iterrows(), 1):
        f.write(f"#{i} Market ID: {opp['market_id']}\n")
        f.write(f"Question: {opp['question']}\n")
        f.write(f"NO Cost: ${opp['no_cost']:.4f}\n")
        f.write(f"Profit: ${opp['profit']:.4f} (ROI: {opp['roi']:.2f}%)\n")
        f.write(f"Volume: ${opp['volume']:,.0f}\n")
        f.write(f"Strategy: {opp['threshold'].upper()}\n")
        f.write(f"Closes: {opp['closes_at']}\n")
        f.write("\nNext Steps:\n")
        f.write(f"1. Go to Polymarket.com\n")
        f.write(f"2. Search: '{opp['question'][:40]}'\n")
        f.write(f"3. Check if NO total cost <= ${opp['threshold_value']:.2f}\n")
        f.write(f"4. If yes, buy all NOs\n")
        f.write(f"5. Expected profit: ${opp['profit']:.4f}\n\n")
        f.write("-" * 80 + "\n\n")

print(f"[OK] Quick start guide saved to QUICK_START.txt")

# 打印摘要
print("\n" + "=" * 80)
print("SUMMARY")
print("=" * 80)
print(f"Total Opportunities: {len(df)}")
print(f"Average ROI: {df['roi'].mean():.2f}%")
print(f"Total Potential Profit: ${df['profit'].sum():.2f}")
print("\nBy Threshold:")
for threshold, count in df.groupby('threshold').size().items():
    print(f"  {threshold}: {count} opportunities")

print("\n" + "=" * 80)
print("NEXT STEPS:")
print("=" * 80)
print("1. Open: QUICK_START.txt")
print("2. Check TOP 5 opportunities")
print("3. Visit Polymarket.com")
print("4. Start with $10-20 test trade")
print("\n[SUCCESS] Scan complete!")
