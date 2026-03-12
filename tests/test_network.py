# Copyright © 2025 Christoph Schlager, TU Wien

import math
from typing import Dict, List

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest

from caa.constants.constants import (
    AFFILIATION_EDGE_COUNT_COLUMN,
    AFFILIATION_ID_COLUMN,
    ARTICLE_AUTHOR_ID_COLUMN,
    ARTICLE_COUNT_COLUMN,
    EID_COLUMN,
    FROM_NODE_COLUMN,
    NUMBER_PUBLICATIONS_COLUMN,
)
from caa.network.network import (
    AffiliationNetworkProcessor,
    apply_parent_affiliation_id_and_idx,
)
from caa.network.utils import (
    create_affiliation_links,
    create_graph_from_links,
    merge_affiliation_publication_counts,
    retain_affiliation_links_with_min_year_gap,
)
from caa.utils.utils import get_affiliation_id_map, get_articles_per_author


def test_get_articles_per_author(article_df: pd.DataFrame) -> None:
    article_author_df = get_articles_per_author(article_df=article_df)
    assert len(article_author_df) == 5
    assert article_author_df.author_ids.tolist() == [
        "Author1",
        "Author1",
        "Author2",
        "Author1",
        "Author3",
    ]
    assert article_author_df.eid.tolist() == ["Eid1", "Eid2", "Eid3", "Eid4", "Eid4"]
    assert article_author_df.author_afids.tolist() == ["1-2-3", "1-2-3", "4-5", "4-5", "8"]


def test_get_affiliation_id_map(affiliation_gdf: pd.DataFrame) -> None:
    affiliation_map = get_affiliation_id_map(affiliation_gdf=affiliation_gdf)
    assert affiliation_map == {1: 8, 2: 9, 3: 8, 4: 10, 5: 11, 8: 8, 9: 9, 10: 10, 11: 11}


def test_apply_parent_affiliation_id_and_idx(
    article_df: pd.DataFrame, affiliation_gdf: gpd.GeoDataFrame
) -> None:
    article_author_df = get_articles_per_author(article_df=article_df)
    affiliation_map = get_affiliation_id_map(affiliation_gdf=affiliation_gdf)

    article_author_df = apply_parent_affiliation_id_and_idx(
        article_author_df=article_author_df, affiliation_map=affiliation_map
    )

    # "author_afids": ["1-2-3", "1-2-3", "4-5", "4-5;8"]
    # "affiliation_id": [1, 2, 3, 4, 5],
    # "affiliation_id_parent": [8, 9, 8, 10, 11]
    # the new affiliation id is the applied parent id
    assert article_author_df.author_afids.tolist() == [[8, 9], [8, 9], [10, 11], [10, 11], [8]]

    for row in article_author_df.itertuples():
        # test affiliation index
        assert row.affiliation_idx == {v: i for i, v in enumerate(row.author_afids)}


@pytest.mark.parametrize(
    "min_year_gap,expected_author_ids",
    [
        (0, ["Author1", "Author1", "Author2", "Author3"]),
        (1, ["Author1", "Author1"]),
        (2, ["Author1", "Author1"]),
        (3, []),
    ],
)
def test_retain_affiliation_links_with_min_year_gap(
    link_df: pd.DataFrame, min_year_gap: int, expected_author_ids: List[int]
) -> None:
    links = retain_affiliation_links_with_min_year_gap(link_gdf=link_df, min_year_gap=min_year_gap)
    assert links[ARTICLE_AUTHOR_ID_COLUMN].tolist() == expected_author_ids


def test_create_affiliation_links(
    article_df: pd.DataFrame, affiliation_gdf: gpd.GeoDataFrame
) -> None:
    article_author_df = get_articles_per_author(article_df=article_df)
    affiliation_map = get_affiliation_id_map(affiliation_gdf=affiliation_gdf)
    article_author_df = apply_parent_affiliation_id_and_idx(
        article_author_df=article_author_df, affiliation_map=affiliation_map
    )

    links = create_affiliation_links(
        article_author_df=article_author_df, affiliation_gdf=affiliation_gdf
    )
    assert links.from_node.tolist() == [8, 8, 10, 10]
    assert links.to_node.tolist() == [9, 9, 11, 11]


@pytest.mark.parametrize(
    "min_weight,expected_edge_df_length,expected_article_count_from, expected_article_count_to",
    [
        (0, 3, [2, 2, 2], [2, 1, 1]),
        (1, 3, [2, 2, 2], [2, 1, 1]),
        (2, 1, [2], [2]),
    ],
)
def test_create_graph_from_links(
    link_df: pd.DataFrame,
    min_weight: int,
    expected_edge_df_length: int,
    expected_article_count_from: List[int],
    expected_article_count_to: List[int],
) -> None:
    edge_graph = create_graph_from_links(link_gdf=link_df, min_weight=min_weight)
    edge_df = edge_graph.edge_gdf
    assert len(edge_df) == expected_edge_df_length
    assert edge_df[ARTICLE_COUNT_COLUMN].tolist() == expected_article_count_from
    assert edge_df[f"{ARTICLE_COUNT_COLUMN}_to"].tolist() == expected_article_count_to
    assert edge_df[AFFILIATION_EDGE_COUNT_COLUMN].min() >= min_weight


@pytest.mark.parametrize(
    "min_weight,expected_from_nodes,expected_to_nodes,expected_edge_df_length,"
    "expected_article_count_from, expected_article_count_to",
    [
        (0, [8, 8, 10, 10], [9, 9, 11, 11], 2, [2, 2], [2, 2]),
        (1, [8, 8, 10, 10], [9, 9, 11, 11], 2, [2, 2], [2, 2]),
        (2, [8, 8, 10, 10], [9, 9, 11, 11], 2, [2, 2], [2, 2]),
        (3, [8, 8, 10, 10], [9, 9, 11, 11], 0, [], []),
    ],
)
def test_affiliation_network_processor(
    article_df: pd.DataFrame,
    affiliation_gdf: gpd.GeoDataFrame,
    min_weight: int,
    expected_from_nodes: List[int],
    expected_to_nodes: List[int],
    expected_edge_df_length: int,
    expected_article_count_from: List[int],
    expected_article_count_to: List[int],
) -> None:
    # Verifies the full network processing pipeline
    processor = AffiliationNetworkProcessor(article_df=article_df, affiliation_gdf=affiliation_gdf)

    links = processor.get_affiliation_links()
    assert links[FROM_NODE_COLUMN].tolist() == expected_from_nodes

    edge_graph = processor.get_affiliation_graph(min_edge_weight=min_weight)
    assert edge_graph is not None
    if edge_graph is not None:
        edge_df = edge_graph.edge_gdf
        assert len(edge_df) == expected_edge_df_length
        assert edge_df[ARTICLE_COUNT_COLUMN].tolist() == expected_article_count_from
        assert edge_df[f"{ARTICLE_COUNT_COLUMN}_to"].tolist() == expected_article_count_to

        if expected_edge_df_length > 0:
            assert edge_df[AFFILIATION_EDGE_COUNT_COLUMN].min() >= min_weight
        else:
            assert math.isnan(edge_df[AFFILIATION_EDGE_COUNT_COLUMN].min())


def test_affiliation_network_processor_four_affiliations(
    article_df_four_affiliations: pd.DataFrame,
    affiliation_gdf: gpd.GeoDataFrame,
) -> None:
    processor = AffiliationNetworkProcessor(
        article_df=article_df_four_affiliations, affiliation_gdf=affiliation_gdf
    )
    links = processor.get_affiliation_links()
    assert len(links) == 12
    assert links.from_node.tolist() == [8, 8, 8, 9, 9, 10] + [8, 8, 8, 9, 9, 10]
    assert links.to_node.tolist() == [9, 10, 11, 10, 11, 11] + [9, 10, 11, 10, 11, 11]

    edges = processor.get_affiliation_graph().edge_gdf
    assert len(edges) == 6

    assert edges.from_node.tolist() == [8, 8, 8, 9, 9, 10]
    assert edges.to_node.tolist() == [9, 10, 11, 10, 11, 11]

    links = processor.get_affiliation_links(min_year_gap=2)
    assert len(links) == 0

    edges = processor.get_affiliation_graph().edge_gdf
    assert len(edges) == 0


@pytest.mark.parametrize(
    "case_name, unique_per_doi, author_article_df, expected_counts",
    [
        (
            "basic_unique",
            True,
            pd.DataFrame(
                {
                    "doi": ["Doi1", "Doi1", "Doi2", "Doi3", "Doi4", "Doi4"],
                    "eid": ["Eid1", "Eid1", "Eid2", "Eid3", "Eid4", "Eid4"],
                    "author_ids": [
                        "Author1",
                        "AuthorX",
                        "Author1",
                        "Author2",
                        "Author1",
                        "Author3",
                    ],
                    "author_afids": ["[8, 9]", [8], "[8, 9]", "[10, 11]", "[10, 11]", [8]],
                }
            ),
            {8: 3, 9: 2, 10: 2, 11: 2},
        ),
        (
            "basic_full",
            False,
            pd.DataFrame(
                {
                    "doi": ["Doi1", "Doi1", "Doi2", "Doi3", "Doi4", "Doi4"],
                    "eid": ["Eid1", "Eid1", "Eid2", "Eid3", "Eid4", "Eid4"],
                    "author_ids": [
                        "Author1",
                        "AuthorX",
                        "Author1",
                        "Author2",
                        "Author1",
                        "Author3",
                    ],
                    "author_afids": ["[8, 9]", [8], "[8, 9]", "[10, 11]", "[10, 11]", [8]],
                }
            ),
            {8: 4, 9: 2, 10: 2, 11: 2},
        ),
        (
            "mixed_types_and_missing_unique",
            True,
            pd.DataFrame(
                {
                    "doi": ["Doi1", "Doi1", "Doi2", "Doi2", "Doi3"],
                    "eid": ["Eid1", "Eid1", "Eid2", "Eid2", "Eid3"],
                    "author_ids": ["A1", "A2", "A3", "A4", "A5"],
                    # Mixed types + missing + empty
                    "author_afids": ["[8, 9]", "8", np.nan, "[]", [10, 11]],
                }
            ),
            # Doi1 -> {8,9}; Doi2 -> {8} (one author has "8", the other empty); Doi3 -> {10,11}
            {8: 1, 9: 1, 10: 1, 11: 1},
        ),
        (
            "duplicate_afids_within_row_full",
            False,
            pd.DataFrame(
                {
                    "doi": ["Doi1"],
                    "eid": ["Eid1"],
                    "author_ids": ["A1"],
                    # duplicates within a single author row
                    "author_afids": ["[8, 8, 9]"],
                }
            ),
            # full counting allows duplicates -> 8 twice, 9 once
            {8: 2, 9: 1},
        ),
    ],
)
def test_merge_affiliation_publication_counts_cases(
    case_name: str,
    unique_per_doi: bool,
    author_article_df: pd.DataFrame,
    expected_counts: Dict[int, int],
) -> None:
    affiliation_df = pd.DataFrame(
        {
            "affiliation_id": [1, 2, 3, 4, 5, 8, 9, 10, 11],
            "preferred_name": [
                "Aff1",
                "Aff2",
                "Aff3",
                "Aff4",
                "Aff5",
                "Aff6",
                "Aff7",
                "Aff8",
                "Aff9",
            ],
        }
    )

    result = merge_affiliation_publication_counts(
        affiliation_gdf=affiliation_df,
        article_author_df=author_article_df,
        unique_article_id_col=EID_COLUMN,
        unique_per_article_id=unique_per_doi,
    )

    assert len(result) == len(affiliation_df)
    assert NUMBER_PUBLICATIONS_COLUMN in result.columns

    got = result.set_index(AFFILIATION_ID_COLUMN)[NUMBER_PUBLICATIONS_COLUMN]

    # Check expected counts (only those you specify)
    for afid, exp in expected_counts.items():
        n_pub = got.loc[afid]
        assert n_pub == exp
