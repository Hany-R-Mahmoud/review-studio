"""Review Studio local control plane."""

from importlib.metadata import PackageNotFoundError, version
from typing import Final

try:
    detected_version = version("review-studio")
except PackageNotFoundError:
    detected_version = "0+unknown"

__version__: Final[str] = detected_version
