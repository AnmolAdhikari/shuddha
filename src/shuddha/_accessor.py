"""s.shuddha.fix(), s.shuddha.detect(), s.shuddha.audit() on a pandas Series."""
import pandas as pd

from ._detect import audit, detect, fix


@pd.api.extensions.register_series_accessor("shuddha")
class ShuddhaAccessor:
    def __init__(self, s: pd.Series):
        self._s = s

    def fix(self, **kw):
        return fix(self._s, **kw)

    def detect(self) -> pd.Series:
        return self._s.map(detect)

    def audit(self) -> dict:
        return audit(self._s)
