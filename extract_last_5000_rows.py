#!/usr/bin/env python3
"""
从超大CSV文件中提取最后5000行
使用DuckDB数据库引擎实现高效处理
"""

import duckdb
import os
import time

def extract_last_n_rows(input_file, output_file, n=5000):
    """
    使用DuckDB从大型CSV文件中提取最后n行

    Args:
        input_file: 输入CSV文件路径
        output_file: 输出CSV文件路径
        n: 要提取的行数（默认5000）
    """
    print(f"开始处理文件: {input_file}")

    # 检查文件是否存在
    if not os.path.exists(input_file):
        print(f"错误: 文件不存在 - {input_file}")
        return

    # 获取文件大小
    file_size = os.path.getsize(input_file)
    print(f"文件大小: {file_size / (1024**3):.2f} GB")

    try:
        # 创建DuckDB连接（使用内存数据库）
        print("初始化DuckDB连接...")
        conn = duckdb.connect(':memory:')

        # 设置DuckDB参数以优化大文件处理
        conn.execute("SET memory_limit='4GB'")
        conn.execute("SET threads TO 4")

        start_time = time.time()

        # 直接提取最后n行（使用ROW_NUMBER窗口函数，只扫描一次文件）
        print(f"正在提取最后 {n} 行并导出到CSV...")
        export_query = f"""
            COPY (
                SELECT * EXCLUDE rn FROM (
                    SELECT * FROM (
                        SELECT *, ROW_NUMBER() OVER () as rn
                        FROM read_csv_auto('{input_file}')
                    )
                    ORDER BY rn DESC
                    LIMIT {n}
                )
                ORDER BY rn ASC
            ) TO '{output_file}' (HEADER, DELIMITER ',')
        """
        conn.execute(export_query)

        elapsed_time = time.time() - start_time
        print(f"处理完成! 耗时: {elapsed_time:.2f} 秒")

        # 显示输出文件信息
        if os.path.exists(output_file):
            output_size = os.path.getsize(output_file)
            print(f"输出文件: {output_file}")
            print(f"输出文件大小: {output_size / (1024**2):.2f} MB")

        # 关闭连接
        conn.close()
        print("成功!")

    except ImportError:
        print("错误: 未安装DuckDB库")
        print("请运行: pip install duckdb")
    except Exception as e:
        print(f"处理过程中出错: {e}")
        raise

if __name__ == "__main__":
    # 配置参数
    input_csv = "processed/trades.csv"
    output_csv = "processed/trades_last_5000.csv"
    num_rows = 5000

    print("=" * 60)
    print("使用DuckDB提取CSV文件最后N行")
    print("=" * 60)

    # 执行提取
    extract_last_n_rows(input_csv, output_csv, num_rows)
