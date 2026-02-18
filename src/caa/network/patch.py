# Copyright © 2025 Christoph Schlager, TU Wien

import csv
import pathlib
from typing import Any, Optional, Union

import networkx as nx
import nx2vos


def write_vos_map_utf8(
    G: nx.Graph,
    fname: Union[str, pathlib.Path],
    *,
    sublabel_attr: Optional[str] = None,
    description_attr: Optional[str] = None,
    url_attr: Optional[str] = None,
    x_attr: Optional[str] = None,
    y_attr: Optional[str] = None,
    cluster_attr: Optional[str] = None,
    weight_attrs: Optional[Any] = None,
    score_attrs: Optional[Any] = None,
) -> None:
    """
    Monkey patch for nx2vos.write_vos_map to enforce UTF-8 output.

    WHY THIS EXISTS
    ---------------
    The upstream nx2vos package opens output files without explicitly specifying
    an encoding in some environments (notably Windows). This causes Python to fall
    back to the system default encoding (e.g. cp1252), which cannot encode certain
    Unicode characters such as combining accents (e.g. '\\u0301').

    As a result, writing VOSviewer map files may raise:

        UnicodeEncodeError: 'charmap' codec can't encode character ...

    WHAT THIS PATCH DOES
    --------------------
    This module replaces (monkey-patches) `nx2vos.write_vos_map` at runtime with an
    equivalent implementation that explicitly opens the output file using
    `encoding="utf-8"`.

    The patched function:
    - Preserves the original nx2vos API and behavior
    - Reuses nx2vos internal helpers (_prepare_attrs)
    - Only changes the file encoding used for writing

    SCOPE AND SAFETY
    ----------------
    - The patch is applied process-wide but only affects `write_vos_map`
    - No changes are made to site-packages on disk
    - The patch must be applied once at program startup before any calls to nx2vos

    USAGE
    -----
    Call `apply()` once during application initialization:

        from caa.patches.nx2vos_utf8 import apply
        apply()

    After this, all calls to `nx2vos.write_vos_map` will use UTF-8 encoding.

    NOTE
    ----
    This is a temporary compatibility patch. If the upstream library adds explicit
    UTF-8 handling in a future release, this patch can be safely removed.
    """

    # reuse nx2vos internals
    G, attrs = nx2vos._prepare_attrs(
        G,
        {
            "sublabel": sublabel_attr,
            "description": description_attr,
            "url": url_attr,
            "x": x_attr,
            "y": y_attr,
            "cluster": cluster_attr,
            "weight": weight_attrs,
            "score": score_attrs,
        },
    )

    # THE FIX: force UTF-8
    with open(fname, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, delimiter="\t")
        writer.writerow(["id", "label", *attrs])
        for i, n in enumerate(G.nodes(), start=1):
            writer.writerow([i, n] + [G.nodes[n][attr] for attr in attrs])


def apply() -> None:
    """Apply monkey patch."""
    nx2vos.write_vos_map = write_vos_map_utf8
