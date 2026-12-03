"""Share the published SDK identity and cold-path helpers with fixture builds."""

from pathlib import Path
import sys

reproduction = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(reproduction))

from run import CORE, CORE_SHA, COMMIT, digest, environment, save

__all__ = ["CORE", "CORE_SHA", "COMMIT", "digest", "environment", "save"]
