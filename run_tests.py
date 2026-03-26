"""
测试运行器 - 隔离环境
"""

import sys
from pathlib import Path

# 清理 sys.path，移除所有可能导致命名冲突的路径
project_root = Path(__file__).parent
src_path = project_root / "src"

# 过滤掉所有包含 XUNHUAN 或 MED 的路径（除了当前项目）
filtered_path = []
for p in sys.path:
    if 'XUNHUAN' in p or 'MED' in p:
        # 只保留当前项目的路径
        if str(project_root) in p or str(src_path) in p:
            filtered_path.append(p)
    elif p:  # 保留非空的标准路径
        filtered_path.append(p)

# 添加当前项目路径
filtered_path.insert(0, str(project_root))
filtered_path.insert(1, str(src_path))

sys.path = filtered_path

# 运行 pytest
import pytest  # noqa: E402
exit_code = pytest.main([
    "tests/test_data_loader.py",
    "-v",
    "--tb=short"
])
sys.exit(exit_code)