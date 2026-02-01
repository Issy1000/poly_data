import duckdb
import time

conn = duckdb.connect(':memory:')
conn.execute("SET memory_limit='8GB'")
conn.execute("SET threads TO 4")

print("测试查询trades.csv中前10个市场ID的数据量...")
start = time.time()

# 只查询前10个市场ID来测试速度
query = """
SELECT COUNT(*) as cnt
FROM read_csv_auto('processed/trades.csv')
WHERE market_id IN (517019, 517034, 517036, 517042, 517046, 517047, 517050, 517054, 517055, 517056)
"""

result = conn.execute(query).fetchone()
elapsed = time.time() - start

print(f"前10个市场的交易数: {result[0]:,}")
print(f"查询耗时: {elapsed:.2f}秒")
print(f"估算全部7580个市场需要: {elapsed * 758:.2f}秒 = {elapsed * 758 / 60:.2f}分钟")

conn.close()
