"""
pytest 配置和共享 fixture
"""

import sys
from pathlib import Path

# 确保项目根目录在 Python 路径中
project_root = Path(__file__).parent.parent
src_path = project_root / "src"

# 移除所有其他项目的 src 路径，避免导入冲突
current_project_paths = [
    str(project_root),
    str(src_path),
]
sys.path = [p for p in sys.path if not any(
    other in p for other in ["XUNHUAN-MED", "XUNHUAN-MED2", "XUNHUAN-MED-ORGIN"]
    if other not in str(project_root)
)] + current_project_paths