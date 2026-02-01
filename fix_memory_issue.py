"""
修复process_live.py的内存问题
使用seek从文件末尾读取，避免加载整个文件
"""

print("修复 process_live.py 的内存问题")
print("="*60)

file_path = "update_utils/process_live.py"

# 读取文件
with open(file_path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

# 找到需要修复的代码块
new_lines = []
i = 0

while i < len(lines):
    line = lines[i]
    
    # 找到我们之前添加的代码块
    if "# Windows兼容: 读取最后一行" in line and i < len(lines) - 10:
        print(f"找到需要修复的代码在第 {i+1} 行")
        
        # 获取缩进
        indent = len(line) - len(line.lstrip())
        spaces = ' ' * indent
        
        # 跳过旧的代码块（大约10行）
        while i < len(lines) and (
            "last_timestamp" in lines[i] or 
            "try:" in lines[i] or 
            "with open" in lines[i] or
            "readlines()" in lines[i] or
            "lines_data" in lines[i] or
            "last_line" in lines[i] or
            "except" in lines[i] or
            "Warning" in lines[i] or
            lines[i].strip() == ""
        ):
            i += 1
        
        # 添加新的内存友好代码
        new_lines.append(f"{spaces}# Windows兼容: 从文件末尾读取最后一行（内存友好）\n")
        new_lines.append(f"{spaces}last_timestamp = None\n")
        new_lines.append(f"{spaces}try:\n")
        new_lines.append(f"{spaces}    with open(processed_file, 'rb') as f:\n")
        new_lines.append(f"{spaces}        # 跳到文件末尾\n")
        new_lines.append(f"{spaces}        f.seek(0, 2)\n")
        new_lines.append(f"{spaces}        file_size = f.tell()\n")
        new_lines.append(f"{spaces}        \n")
        new_lines.append(f"{spaces}        # 从末尾往前读取最多2000字节（足够包含最后一行）\n")
        new_lines.append(f"{spaces}        chunk_size = min(2000, file_size)\n")
        new_lines.append(f"{spaces}        f.seek(file_size - chunk_size)\n")
        new_lines.append(f"{spaces}        \n")
        new_lines.append(f"{spaces}        # 读取最后的chunk\n")
        new_lines.append(f"{spaces}        chunk = f.read().decode('utf-8', errors='ignore')\n")
        new_lines.append(f"{spaces}        \n")
        new_lines.append(f"{spaces}        # 分割成行，取最后一行\n")
        new_lines.append(f"{spaces}        lines_in_chunk = chunk.split('\\n')\n")
        new_lines.append(f"{spaces}        last_line = lines_in_chunk[-1].strip() if lines_in_chunk[-1].strip() else lines_in_chunk[-2].strip()\n")
        new_lines.append(f"{spaces}        \n")
        new_lines.append(f"{spaces}        if last_line:\n")
        new_lines.append(f"{spaces}            last_timestamp = last_line.split(',')[0]\n")
        new_lines.append(f"{spaces}            print(f'Resuming from timestamp: {{last_timestamp}}')\n")
        new_lines.append(f"{spaces}except Exception as e:\n")
        new_lines.append(f"{spaces}    print(f'Warning: Could not read last timestamp: {{e}}')\n")
        new_lines.append(f"{spaces}    last_timestamp = None\n")
        
        continue
    
    new_lines.append(line)
    i += 1

# 保存
with open(file_path, 'w', encoding='utf-8') as f:
    f.writelines(new_lines)

print(f"✓ 已修复并保存到 {file_path}")
print()
print("修复内容:")
print("  - 使用 seek() 从文件末尾读取")
print("  - 只读取最后2000字节（而不是整个文件）")
print("  - 避免MemoryError")
print()
print("现在运行: uv run python update_all.py")
