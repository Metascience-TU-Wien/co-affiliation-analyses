# Copyright © 2025 Christoph Schlager, TU Wien

from typing import Any, Dict, Type

import pandas as pd

from caa.model.base import CountModel
from caa.model.configuration import ZINBConfig
from caa.model.nb import NBModel
from caa.model.pr import PRModel
from caa.model.zinb import ZINBModel


class ModelFactory:
    """
    Factory for creating statistical count models.
    """

    _registry: Dict[str, Type[CountModel]] = {
        "pr": PRModel,
        "nb": NBModel,
        "zinb": ZINBModel,
    }

    @classmethod
    def register(cls, name: str, model_cls: Type[CountModel]) -> None:
        cls._registry[name.lower()] = model_cls

    @classmethod
    def create(
        cls, model_type: str, df: pd.DataFrame, config: ZINBConfig, **kwargs: Any
    ) -> CountModel:
        """
        Create a model instance.

        Parameters
        ----------
        model_type : str
            Model type key (e.g., "nb", "zinb").
        df : pandas.DataFrame
            Input data.
        config : object
            Model configuration.
        kwargs : dict
            Extra keyword arguments passed to the model constructor
            (e.g., use_poisson_start=True)
        """
        try:
            model_cls = cls._registry[model_type.lower()]
        except KeyError:
            raise ValueError(f"Unknown model type: {model_type}")

        return model_cls(df=df, config=config, **kwargs)
