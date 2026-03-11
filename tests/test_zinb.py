# Copyright © 2025 Christoph Schlager, TU Wien

import itertools
from typing import List

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest

from caa.constants.constants import (
    AFFILIATION_EDGE_COUNT_COLUMN,
    AFFILIATION_ID_FROM_COLUMN,
    AFFILIATION_ID_TO_COLUMN,
    DURATION_S_COLUMN,
    FROM_NODE_COLUMN,
    LN_DURATION_COLUMN,
    LN_PROD_ARTICLE_COUNT_COLUMN,
    NUMBER_PUBLICATIONS_COLUMN,
    ORGANISATION_TYPE_COLUMN,
    TO_NODE_COLUMN,
    TRAVEL_TIME_SEC_COLUMN,
)
from caa.model.configuration import ZINBConfig
from caa.model.gravity import Gravity
from caa.model.utils import (
    add_gravity_model_variables,
    enrich_edges_with_org_info,
    get_zinb_edges,
)
from caa.network.utils import create_graph_from_links
from caa.utils.utils import filter_organization_types


@pytest.mark.parametrize(
    "org_type_filter, expected_length_edge_df",
    [
        (["uni", "res"], 3),
        (["uni"], 1),
        (["res"], 2),
        (["comp"], 0),
    ],
)
def test_filter_organization_types(
    link_df: pd.DataFrame, org_type_filter: List[str], expected_length_edge_df: int
) -> None:
    # create edges
    edge_graph = create_graph_from_links(link_gdf=link_df)
    edges = edge_graph.edge_gdf

    # filter edges
    filtered_edges = filter_organization_types(df=edges, org_types=org_type_filter)
    from_org_types = filtered_edges[ORGANISATION_TYPE_COLUMN].unique()
    to_org_types = filtered_edges[f"{ORGANISATION_TYPE_COLUMN}_to"].unique()

    # org types must be in given org type filter list
    assert all(item in org_type_filter for item in from_org_types)
    assert all(item in org_type_filter for item in to_org_types)

    # filtered edges must be excepted length
    assert len(filtered_edges) == expected_length_edge_df


def test_get_zinb_edges(link_df: pd.DataFrame) -> None:
    # create edges
    edge_graph = create_graph_from_links(link_gdf=link_df)
    edges = edge_graph.edge_gdf

    # create all possible combinations from unique from node to node ids
    zinb_edges = get_zinb_edges(edge_gdf=edges)

    # check all possible combinations
    nodes = edges[FROM_NODE_COLUMN].tolist() + edges[TO_NODE_COLUMN].tolist()
    pairs = list(itertools.combinations(np.unique(np.asarray(nodes)), 2))
    assert len(zinb_edges) == len(pairs)

    for pair in pairs:
        pair_subset_df = zinb_edges[
            (zinb_edges[FROM_NODE_COLUMN] == pair[0]) & (zinb_edges[TO_NODE_COLUMN] == pair[1])
        ]
        assert len(pair_subset_df) == 1


def test_enrich_edges_with_org_info(link_df: pd.DataFrame, route_df: pd.DataFrame) -> None:
    # create edges
    edge_graph = create_graph_from_links(link_gdf=link_df)
    edges = edge_graph.edge_gdf

    enriched_edges = enrich_edges_with_org_info(edge_gdf=edges, route_df=route_df)

    # check merged travel times
    assert np.all(
        enriched_edges[[FROM_NODE_COLUMN, TO_NODE_COLUMN]].values
        == route_df[[AFFILIATION_ID_FROM_COLUMN, AFFILIATION_ID_TO_COLUMN]].values
    )
    assert np.all(enriched_edges[DURATION_S_COLUMN] == route_df[DURATION_S_COLUMN])

    # same_org
    same_org_df = enriched_edges[
        enriched_edges[ORGANISATION_TYPE_COLUMN] == enriched_edges[f"{ORGANISATION_TYPE_COLUMN}_to"]
    ]
    assert np.all(same_org_df.same_org)

    # uni_uni
    same_org_df = enriched_edges[
        (enriched_edges[ORGANISATION_TYPE_COLUMN] == "uni")
        & (enriched_edges[f"{ORGANISATION_TYPE_COLUMN}_to"] == "uni")
    ]
    assert np.all(same_org_df.uni_uni)

    # res_res
    same_org_df = enriched_edges[
        (enriched_edges[ORGANISATION_TYPE_COLUMN] == "res")
        & (enriched_edges[f"{ORGANISATION_TYPE_COLUMN}_to"] == "res")
    ]
    assert np.all(same_org_df.res_res)

    # res_uni
    same_org_df = enriched_edges[
        (
            (enriched_edges[ORGANISATION_TYPE_COLUMN] == "res")
            & (enriched_edges[f"{ORGANISATION_TYPE_COLUMN}_to"] == "uni")
        )
        | (
            (enriched_edges[ORGANISATION_TYPE_COLUMN] == "uni")
            & (enriched_edges[f"{ORGANISATION_TYPE_COLUMN}_to"] == "res")
        )
    ]
    assert np.all(same_org_df.res_uni)


def test_zinb_pipline(
    article_df: pd.DataFrame, affiliation_gdf: gpd.GeoDataFrame, route_df: pd.DataFrame
) -> None:
    zinb = Gravity(article_df=article_df, affiliation_gdf=affiliation_gdf)

    model_data = zinb.enrich_edges_with_org_info(route_df=route_df)

    # check all possible combinations
    nodes = (
        zinb.edge.edge_gdf[FROM_NODE_COLUMN].tolist() + zinb.edge.edge_gdf[TO_NODE_COLUMN].tolist()
    )
    pairs = list(itertools.combinations(np.unique(np.asarray(nodes)), 2))
    assert len(model_data) == len(pairs)

    test_config = ZINBConfig(
        dependent_var="affiliation_edge_count",
        predictor_vars=[
            "ln_prod_article_count",
            "ln_duration",
            "uni_uni",
            "res_res",
        ],
        inflation_var="ln_prod_article_count",
        max_iterations=1000,
        alpha_reg=3.0,
    )
    zinb.fit_zinb(config=test_config, model_type="zinb", enriched_edge_df=model_data)


def test_add_gravity_model_variables_basic() -> None:
    edge_df = pd.DataFrame(
        {
            AFFILIATION_EDGE_COUNT_COLUMN: [10, 20, 90, np.nan],
            TRAVEL_TIME_SEC_COLUMN: [4, 8, 77, 89],
            NUMBER_PUBLICATIONS_COLUMN: [43, 43, 43, 101],
            f"{NUMBER_PUBLICATIONS_COLUMN}_to": [5, 56, 101, 876],
        }
    )

    add_gravity_model_variables(edge_df=edge_df)

    # ln(article_count_from * article_count_to)
    ln_prod = edge_df[LN_PROD_ARTICLE_COUNT_COLUMN].round().astype(int)
    assert ln_prod.tolist() == [5, 8, 8, 11]

    # ln(duration_sec + 1)
    ln_duration = edge_df[LN_DURATION_COLUMN].round().astype(int)
    assert ln_duration.tolist() == [2, 2, 4, 4]

    # Sanity checks: NaN edge count should become 0 and dtype int64
    assert edge_df[AFFILIATION_EDGE_COUNT_COLUMN].dtype == np.int64
    assert edge_df[AFFILIATION_EDGE_COUNT_COLUMN].tolist() == [10, 20, 90, 0]
