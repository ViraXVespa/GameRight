import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import contract, outputstore




def _store(tmp: str, **kwargs) -> outputstore.OutputStore:
    return outputstore.OutputStore(Path(tmp) / "output-store", **kwargs)
