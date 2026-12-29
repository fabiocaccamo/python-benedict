from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from benedict.core.keylists import keylists
from benedict.utils import type_util

_INDEX_RE = re.compile(r"\[(\d+)\]")


def keypath_sort_key(keypath: str) -> str:
    # Compare bracketed list indexes numerically (eg. "a[2]" before
    # "a[10]") instead of lexicographically, leaving the rest of the
    # keypath ordering unchanged.
    return _INDEX_RE.sub(lambda match: f"[{int(match.group(1)):020d}]", keypath)


def keypaths(
    d: Mapping[Any, Any],
    separator: str | None = ".",
    indexes: bool = False,
    sort: bool = True,
) -> list[str]:
    separator = "." if separator is None else separator
    if not type_util.is_string(separator) or not separator:
        raise ValueError("separator argument must be a (non-empty) string.")
    kls = keylists(d, indexes=indexes)
    kps = [separator.join([f"{key}" for key in kl]) for kl in kls]
    if sort:
        kps.sort(key=keypath_sort_key)
    return kps
