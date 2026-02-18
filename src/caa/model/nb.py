# Copyright © 2025 Christoph Schlager, TU Wien

from typing import Optional

import numpy as np
import pandas as pd
import statsmodels.api as sm
from sklearn.preprocessing import StandardScaler
from statsmodels.discrete.discrete_model import (
    NegativeBinomial,
)
from statsmodels.regression.linear_model import RegressionResultsWrapper

from caa.model.base import CountModel
from caa.model.configuration import ZINBConfig
from caa.model.pr import PRModel


class NBModel(CountModel):
    """
    Negative Binomial (NB) regression model wrapper.

    Parameters
    ----------
    df : pandas.DataFrame
        Input dataset containing dependent and predictor variables.
    config : object
        Configuration object with attributes:
            - dependent_var : str
            - predictor_vars : list[str]
            - scale_vars : Optional[list[str]]
    use_poisson_start : bool, default False
        Whether to use Poisson regression coefficients as starting values for NB.
    """

    def __init__(self, df: pd.DataFrame, config: ZINBConfig, use_poisson_start: bool = True):
        super().__init__(df=df, config=config)
        self.use_poisson_start = use_poisson_start

        # Optional scaling
        if self.config.scale_vars:
            self.df = self.df.copy()
            self.df[self.config.scale_vars] = StandardScaler().fit_transform(
                self.df[self.config.scale_vars]
            )

        # Dependent and predictors
        self._dependent = self.df[self.config.dependent_var].to_numpy(dtype=float)
        self._predictors = sm.add_constant(
            self.df[self.config.predictor_vars].astype(float),
            has_constant="add",
        )

        self._model: Optional[NegativeBinomial] = None
        self._results: Optional[sm.regression.linear_model.RegressionResultsWrapper] = None

    def fit(self, method: str = "lbfgs", maxiter: int = 300) -> RegressionResultsWrapper:
        """
        Fit the NB model.

        Parameters
        ----------
        method : str
            Optimization method for MLE.
        maxiter : int
            Maximum number of iterations.
        """
        self._model = NegativeBinomial(self._dependent, self._predictors)

        # Prepare start parameters
        if self.use_poisson_start:
            pr_model = PRModel(df=self.df, config=self.config)
            pr_result = pr_model.fit()
            start_params = np.append(pr_result.params, 0.5)  # small alpha start
        else:
            start_params = None  # defaults

        self._results = self._model.fit(start_params=start_params, method=method, maxiter=maxiter)
        return self._results
