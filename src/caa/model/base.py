# Copyright © 2025 Christoph Schlager, TU Wien

# caa/znib/base.py

from abc import ABC, abstractmethod
from typing import Any, Optional

import pandas as pd
from statsmodels.iolib.summary import Summary

from caa.model.configuration import ZINBConfig
from caa.model.utils import model_results_to_df


class CountModel(ABC):
    """
    Base interface for all count models (NB, ZINB, Poisson, etc.).
    """

    def __init__(self, df: pd.DataFrame, config: ZINBConfig, **kwargs: Any):
        self.df: pd.DataFrame = df.copy()
        self.config = config
        self._results: Optional[Any] = None

    @abstractmethod
    def fit(self) -> Any:
        """Fit the statistical model and store results."""
        raise NotImplementedError

    @property
    def results(self) -> Optional[Any]:
        return self._results

    @property
    def summary(self) -> Optional[Summary]:
        return self._results.summary() if self._results else None

    @property
    def result_df(self) -> Optional[pd.DataFrame]:
        return model_results_to_df(self._results) if self._results else None
