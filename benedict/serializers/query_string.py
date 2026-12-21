from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any
from urllib.parse import parse_qs, urlencode

from typing_extensions import override

from benedict.serializers.abstract import AbstractSerializer


class QueryStringSerializer(
    AbstractSerializer[str, dict[str, str] | dict[str, list[str]]]
):
    """
    This class describes a query-string serializer.
    """

    @override
    def __init__(self) -> None:
        super().__init__(
            extensions=[
                "qs",
                "querystring",
            ],
        )

    @staticmethod
    def _parse_bracket_notation(
        data: dict[str, list[str]],
    ) -> dict[str, Any]:
        """Convert parse_qs output into nested dicts / lists for bracket keys.

        - ``a[]=1&a[]=2``               → ``{"a": ["1", "2"]}``
        - ``user[name]=joe``            → ``{"user": {"name": "joe"}}``
        - ``user[address][city]=Rome``  → ``{"user": {"address": {"city": "Rome"}}}``
        - ``a[b][]=1&a[b][]=2``         → ``{"a": {"b": ["1", "2"]}}``
        - Regular keys (no brackets) always return a scalar string value;
          the *flat* parameter on :meth:`decode` does not affect them.
        """
        key_re = re.compile(r"^([^\[]+)((?:\[[^\]]*\])*)$")
        result: dict[str, Any] = {}
        for key, values in data.items():
            match = key_re.match(key)
            if not match:
                result[key] = values[0]
                continue
            path = [match.group(1), *re.findall(r"\[([^\]]*)\]", match.group(2))]
            # An empty segment is only supported in terminal position
            # ("a[]", "a[b][]"); keep other shapes as literal keys.
            if "" in path[1:-1]:
                result[key] = values[0]
                continue
            node = result
            for segment in path[:-1]:
                child = node.get(segment)
                if not isinstance(child, dict):
                    child = {}
                    node[segment] = child
                node = child
            last = path[-1]
            if last == "":
                # "a[]=1&a[]=2" / "a[b][]=1&a[b][]=2": node is the parent
                # dict of the array, keyed by the previous segment.
                parent = result
                for segment in path[:-2]:
                    parent = parent[segment]
                parent[path[-2]] = values
            elif len(path) == 1:
                # regular keys keep the first value, as before
                node[last] = values[0]
            else:
                node[last] = values[0] if len(values) == 1 else values
        return result

    @override
    def decode(  # type: ignore[override]
        self, s: str, flat: bool = True
    ) -> dict[str, str] | dict[str, list[str]]:
        # A query string is a sequence of "key=value" pairs joined by "&".
        # Each key must be non-empty and free of whitespace, "=" and "&";
        # each value must be free of whitespace and "&" (spaces are encoded
        # as "+" or "%20"). This accepts real-world keys such as array-style
        # "a[]" / "user[name]" while still rejecting other formats (TOML, YAML,
        # JSON, XML), plain text and URLs.
        pair_re = re.compile(r"^[^\s=&]+=[^\s&]*$")
        pairs = s.split("&")
        # Allow exactly one trailing empty segment (trailing "&" is valid)
        if pairs and not pairs[-1]:
            pairs = pairs[:-1]
        if all(pair_re.match(pair) for pair in pairs):
            # keep_blank_values=True: the pair_re above already accepts empty
            # values ("a="), so keep them instead of silently dropping the key.
            data = parse_qs(s, keep_blank_values=True)
            return self._parse_bracket_notation(data)
        raise ValueError(f"Invalid query string: {s}")

    @override
    def encode(self, d: Mapping[str, Any], **kwargs: Any) -> str:
        # use the bracket notation supported by decode: "a[]=1&a[]=2", "user[name]=joe"
        pairs: list[tuple[Any, Any]] = []
        for key, value in d.items():
            if isinstance(value, Mapping):
                pairs += [
                    (f"{key}[{sub_key}]", item) for sub_key, item in value.items()
                ]
            elif isinstance(value, (list, tuple)):
                pairs += [(f"{key}[]", item) for item in value]
            else:
                pairs.append((key, value))
        kwargs.setdefault("safe", "[]")
        kwargs.setdefault("doseq", True)
        return urlencode(pairs, **kwargs)
