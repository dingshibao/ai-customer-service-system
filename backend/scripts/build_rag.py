"""
知识库构建脚本入口。在 backend 目录下执行即可，无需 -m 方式。

用法（在 backend 目录下）:
  python scripts/build_rag.py
  python scripts/build_rag.py --no-drop --collection rag_knowledge
"""
import sys
from pathlib import Path

# 保证 backend 在 sys.path 首位，便于以 python scripts/build_rag.py 直接运行
_BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from app.knowledge_base_init.build import main

if __name__ == "__main__":
    sys.exit(main())
