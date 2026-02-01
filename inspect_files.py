#!/usr/bin/env python3
"""检查CSV文件结构"""
import duckdb

# 创建连接
conn = duckdb.connect(':memory:')

print("=" * 80)
print("processed/trades.csv 文件结构:")
print("=" * 80)
result = conn.execute("SELECT * FROM read_csv_auto('processed/trades.csv') LIMIT 3").fetchall()
columns = [desc[0] for desc in conn.description]
print(f"列名: {columns}")
print("\n前3行数据:")
for row in result:
    print(row)

print("\n" + "=" * 80)
print("goldsky/orderFilled.csv 文件结构:")
print("=" * 80)
result = conn.execute("SELECT * FROM read_csv_auto('goldsky/orderFilled.csv') LIMIT 3").fetchall()
columns = [desc[0] for desc in conn.description]
print(f"列名: {columns}")
print("\n前3行数据:")
for row in result:
    print(row)

conn.close()
