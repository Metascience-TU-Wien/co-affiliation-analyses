# Copyright © 2025 Christoph Schlager, TU Wien

import pandas as pd
import statsmodels.api as sm
import statsmodels.genmod.generalized_linear_model as glm_core
from sklearn.preprocessing import StandardScaler
from statsmodels.genmod.generalized_linear_model import GLMResultsWrapper

from caa.model.base import CountModel
from caa.model.configuration import ZINBConfig

glm_core.SET_USE_BIC_LLF(True)


class PRModel(CountModel):

    def __init__(self, df: pd.DataFrame, config: ZINBConfig) -> None:
        super().__init__(df=df, config=config)
        if self.config.scale_vars:
            self.df = self.df.copy()
            self.df[self.config.scale_vars] = StandardScaler().fit_transform(
                self.df[self.config.scale_vars]
            )

        self._dependent = self.df[self.config.dependent_var].to_numpy(dtype=float)

        self._predictors = sm.add_constant(
            self.df[self.config.predictor_vars],
            has_constant="add",
        )

    def fit(self) -> GLMResultsWrapper:

        model = sm.GLM(self._dependent, self._predictors, family=sm.families.Poisson())
        self._results = model.fit()

        return self._results
