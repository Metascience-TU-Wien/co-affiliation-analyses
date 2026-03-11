# Copyright © 2025 Christoph Schlager, TU Wien

# caa/zinb/model.py

import pandas as pd
import statsmodels.api as sm
from sklearn.preprocessing import StandardScaler
from statsmodels.discrete.count_model import (
    ZeroInflatedNegativeBinomialP,
    ZeroInflatedNegativeBinomialResultsWrapper,
)

from caa.model.base import CountModel
from caa.model.configuration import ZINBConfig
from caa.model.utils import ZINBInput


class ZINBModel(CountModel):
    """
    Zero-Inflated Negative Binomial (ZINB) model wrapper.
    """

    def __init__(self, df: pd.DataFrame, config: ZINBConfig) -> None:
        super().__init__(df=df, config=config)
        self.input_data: ZINBInput = self._prepare_input()

    def _prepare_input(self) -> ZINBInput:
        self.df = self.df.copy()

        if self.config.scale_vars:
            self.df[self.config.scale_vars] = StandardScaler().fit_transform(
                self.df[self.config.scale_vars]
            )

        dependent = self.df[self.config.dependent_var].to_numpy(dtype=float)

        predictors = sm.add_constant(
            self.df[self.config.predictor_vars],
            has_constant="add",
        )

        infl_vars = (
            [self.config.inflation_var]
            if isinstance(self.config.inflation_var, str)
            else self.config.inflation_var
        )

        inflation = sm.add_constant(
            self.df[infl_vars],
            has_constant="add",
        )

        return ZINBInput(
            dependent=dependent,
            predictors=predictors,
            inflation=inflation,
            alpha=self.config.alpha_reg,
            zero_inflation_model=self.config.zero_inflation_model,
            dispersion_power=self.config.dispersion_power,
        )

    def fit(self) -> ZeroInflatedNegativeBinomialResultsWrapper:
        model = ZeroInflatedNegativeBinomialP(
            endog=self.input_data.dependent,
            exog=self.input_data.predictors,
            exog_infl=self.input_data.inflation,
            inflation=self.config.zero_inflation_model,
            p=self.config.dispersion_power,
        )

        self._results = model.fit(
            start_params=self.input_data.start_parameters,
            method=self.config.fit_method,
            maxiter=self.config.max_iterations,
            disp=False,
            cov_type="HC0",
        )

        return self._results
