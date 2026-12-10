from __future__ import annotations

import re
from typing import Any, TypeAlias

from benedict.core.traverse import traverse
from benedict.utils import type_util

KEY_INDEX_RE = r"(?:\[[\'\"]*(\-?[\d]+)[\'\"]*\]){1}$"
KEY_INDEX_PATTERN = re.compile(r"\[[\'\"]*(\-?[\d]+)[\'\"]*\]")
KeyType: TypeAlias = list[str | int] | tuple[str | int, ...] | int | str | None


def check_keys(d: Any, separator: str | None) -> None:
    """
    Check if dict keys contain keypath separator.
    """
    if not type_util.is_dict(d) or not separator:
        return

    def check_key(parent: Any, key: KeyType, value: Any) -> None:
        if key and type_util.is_string(key) and separator in key:
            raise ValueError(
                f"Key should not contain keypath separator {separator!r}, found: {key!r}."
            )

    traverse(d, check_key)


def parse_keys(keypath: KeyType, separator: str | None) -> list[str | int]:
    """
    Parse keys from keylist or keypath using the given separator.
    """
    if type_util.is_list(keypath):
        keys = []
        for key in keypath:
            keys += parse_keys(key, separator)
        return keys
    return _split_keys_and_indexes(keypath, separator)


def _split_key_indexes(key: str) -> list[str | int]:
    """
    Splits key indexes:
    eg. 'item[0][1]' -> ['item', 0, 1].
    """
    if "[" in key and key.endswith("]"):
        # walk the trailing indexes backwards from the end of the key,
        # without re-scanning or copying the key for each index
        indexes: list[int] = []
        end = len(key)
        while True:
            start = key.rfind("[", 0, end)
            if start < 0:
                break
            match = KEY_INDEX_PATTERN.fullmatch(key, start, end)
            if not match:
                break
            indexes.append(int(match.group(1)))
            end = start
        keys: list[str | int] = [key[:end]]
        keys.extend(reversed(indexes))
        return keys
    return [key]


def _split_keys(keypath: str, separator: str | None) -> list[str]:
    """
    Splits keys using the given separator:
    eg. 'item.subitem[1]' -> ['item', 'subitem[1]'].
    """
    if separator:
        return keypath.split(separator)
    return [keypath]


def _split_keys_and_indexes(keypath: Any, separator: str | None) -> list[Any]:
    """
    Splits keys and indexes using the given separator:
    eg. 'item[0].subitem[1]' -> ['item', 0, 'subitem', 1].
    """
    if type_util.is_string(keypath):
        keys1 = _split_keys(keypath, separator)
        keys2: list[Any] = []
        for key in keys1:
            keys2 += _split_key_indexes(key)
        return keys2
    return [keypath]
