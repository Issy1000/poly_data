"""
修复update_goldsky.py的内存问题
使用seek从文件末尾读取，避免pandas加载整个CSV
"""

print("修复 update_goldsky.py 的内存问题")
print("="*60)

file_path = "update_utils/update_goldsky.py"

# 读取文件
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 找到get_latest_cursor函数
import re

# 查找整个函数定义
function_pattern = r'def get_latest_cursor\(\):.*?(?=\ndef |\Z)'
match = re.search(function_pattern, content, re.DOTALL)

if match:
    print("找到 get_latest_cursor 函数")
    
    # 新的函数实现（内存友好）
    new_function = '''def get_latest_cursor():
    """
    Get the latest cursor from the cache file.
    Returns: (timestamp, id, sticky_timestamp)
    """
    cache_file = f"{cache_path}/orderFilled.csv"
    
    if not os.path.exists(cache_file):
        print("No existing cache file found. Starting from scratch.")
        return None, None, None
    
    print(f"Reading last line from cache file...")
    
    try:
        # Windows兼容: 从文件末尾读取最后一行（内存友好）
        with open(cache_file, 'rb') as f:
            # 跳到文件末尾
            f.seek(0, 2)
            file_size = f.tell()
            
            if file_size == 0:
                return None, None, None
            
            # 从末尾往前读取最多5000字节（足够包含最后几行）
            chunk_size = min(5000, file_size)
            f.seek(file_size - chunk_size)
            
            # 读取最后的chunk
            chunk = f.read().decode('utf-8', errors='ignore')
            
            # 分割成行，取最后一行（忽略空行）
            lines_in_chunk = [line.strip() for line in chunk.split('\\n') if line.strip()]
            
            if not lines_in_chunk:
                return None, None, None
            
            last_line = lines_in_chunk[-1]
            
            # 解析CSV行: timestamp,id,...
            parts = last_line.split(',')
            
            if len(parts) >= 2:
                timestamp = parts[0]
                event_id = parts[1]
                print(f"Resuming from timestamp: {timestamp}, id: {event_id}")
                return timestamp, event_id, timestamp
            else:
                print(f"Warning: Could not parse last line: {last_line[:100]}")
                return None, None, None
                
    except Exception as e:
        print(f"Error reading cache file: {e}")
        return None, None, None

'''
    
    # 替换函数
    content = re.sub(function_pattern, new_function, content, flags=re.DOTALL)
    
    # 保存
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"✓ 已修复并保存到 {file_path}")
    print()
    print("修复内容:")
    print("  - 使用 seek() 从文件末尾读取")
    print("  - 只读取最后5000字节")
    print("  - 不使用pandas.read_csv()")
    print("  - 避免内存溢出")
    print()
    print("现在运行: uv run python update_all.py")
else:
    print("✗ 未找到 get_latest_cursor 函数")
    print("请手动修复")
