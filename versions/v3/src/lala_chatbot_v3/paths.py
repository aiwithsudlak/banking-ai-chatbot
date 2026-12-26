import os
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent
V3_ROOT = PACKAGE_ROOT.parents[1]

DATA_DIR = Path(
    os.getenv("LALA_V3_DATA_DIR", str(PACKAGE_ROOT / "data"))
).expanduser().resolve()
KNOWLEDGE_BASE_DIR = Path(
    os.getenv("LALA_V3_KNOWLEDGE_BASE_DIR", str(V3_ROOT / "lala_bank_knowledge_base"))
).expanduser().resolve()
