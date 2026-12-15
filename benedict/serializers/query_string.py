from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any
from urllib.parse import parse_qsl, urlencode

from typing_extensions import override

from benedict.serializers.abstract import AbstractSerializer


class QueryStringSerializer(
    AbstractSerializer[str, dict[str, str] | dict[str, list[str]]]
):
    """
    This class describes a query-string serializer.
    """

    _KEY_RE = re.compile(r"^([^\[\]]+)((?:\[[^\[\]]*\])*)$")
    _BRACKET_RE = re.compile(r"\[([^\[\]]*)\]")
    _MAX_BRACKET_GROUPS = 100

    @override
    def __init__(self) -> None:
        super().__init__(
            extensions=[
                "qs",
                "querystring",
            ],
        )

    @staticmethod
    def _path_taken(elem: dict[str, Any], tokens: list[str]) -> bool:
        """Whether the full bracket path after a list-group token is already
        present in the element: Rack compares the full child path ("p][c"),
        not just the first key, so a repeated full path starts the next
        element, while a new child path — or a list append — continues the
        last one."""
        cur: Any = elem
        for token in tokens:
            if token == "":
                return not isinstance(cur, list)
            if isinstance(cur, dict) and token in cur:
                cur = cur[token]
            else:
                return False
        return True

    @staticmethod
    def _assign_value_to_path(
        container: dict[str, Any], key: str, tokens: list[str], value: Any
    ) -> None:
        """
        Assign value into container (dict) at key,
        descending into nested dicts/lists using the given bracket tokens.
        A "" token means list-append semantics (eg. "a[]" / "items[][id]").
        """
        if not tokens:
            prev_value = container.get(key)
            if isinstance(prev_value, list) and prev_value and all(
                not isinstance(item, (dict, list)) for item in prev_value
            ):
                # already collecting scalar values of a repeated key: keep appending
                prev_value.append(value)
                return
            if prev_value is not None and not isinstance(prev_value, (dict, list)):
                # repeated key holding a scalar value: collect values into a list
                value = [prev_value, value]
            container[key] = value
            return
        token, rest = tokens[0], tokens[1:]
        if token == "":
            if not isinstance(container.get(key), list):
                container[key] = []
            ls: list[Any] = container[key]
            if not rest:
                ls.append(value)
                return
            next_token = rest[0]
            if next_token == "":
                elem: Any = []
                ls.append(elem)
                QueryStringSerializer._assign_value_to_list(elem, rest, value)
            else:
                # like Rack, a dict element continues while its full child
                # path is new to the last element ("items[][p][b]=1&items[][p][c]=2"
                # is one dict, "items[][id]=1&items[][id]=2" is two); a list
                # append always continues the current element
                if (
                    ls
                    and isinstance(ls[-1], dict)
                    and not QueryStringSerializer._path_taken(ls[-1], rest)
                ):
                    elem = ls[-1]
                else:
                    elem = {}
                    ls.append(elem)
                QueryStringSerializer._assign_value_to_path(
                    elem, next_token, rest[1:], value
                )
        else:
            if not isinstance(container.get(key), dict):
                container[key] = {}
            QueryStringSerializer._assign_value_to_path(
                container[key], token, rest, value
            )

    @staticmethod
    def _assign_value_to_list(ls: list[Any], tokens: list[str], value: Any) -> None:
        """
        Assign value into a list using the given bracket tokens,
        where tokens[0] is an empty token (eg. "a[][]").
        """
        rest = tokens[1:]
        if not rest:
            ls.append(value)
            return
        token = rest[0]
        elem: Any = [] if token == "" else {}
        ls.append(elem)
        if token == "":
            QueryStringSerializer._assign_value_to_list(elem, rest, value)
        else:
            QueryStringSerializer._assign_value_to_path(elem, token, rest[1:], value)

    @staticmethod
    def _parse_bracket_notation(pairs: list[tuple[str, str]]) -> dict[str, Any]:
        """Convert parse_qsl output into nested dicts / lists for bracket keys.

        - ``a[]=1&a[]=2``       → ``{"a": ["1", "2"]}``
        - ``user[name]=joe``    → ``{"user": {"name": "joe"}}``
        - ``user[name][first]=joe`` → ``{"user": {"name": {"first": "joe"}}}``
        - ``items[][id]=1&items[][id]=2`` → ``{"items": [{"id": "1"}, {"id": "2"}]}``
        - Two sibling items whose only key holds a list cannot be told apart
          after encoding: ``items[][a][]=1&items[][a][]=2`` decodes to one
          item ``{"a": ["1", "2"]}``, never to two items ``{"a": ["1"]}`` and
          ``{"a": ["2"]}`` — bracket notation carries no index, and Rack
          decodes the same way.
        - Regular keys (no brackets) always return a scalar string value;
          the *flat* parameter on :meth:`decode` does not affect them.
        """
        result: dict[str, Any] = {}
        for key, value in pairs:
            match = QueryStringSerializer._KEY_RE.match(key)
            if not match:
                # keep keys with unbalanced/invalid brackets as they are
                result.setdefault(key, value)
                continue
            base, brackets = match.group(1), match.group(2)
            tokens = QueryStringSerializer._BRACKET_RE.findall(brackets)
            if not tokens:
                # regular keys keep the first value (scalar string)
                result.setdefault(base, value)
                continue
            if len(tokens) > QueryStringSerializer._MAX_BRACKET_GROUPS:
                # query strings are often untrusted; this keeps deep keys
                # from exhausting the interpreter's recursion limit
                raise ValueError(
                    f"Too many bracket groups in key: {key} "
                    f"(max {QueryStringSerializer._MAX_BRACKET_GROUPS})"
                )
            QueryStringSerializer._assign_value_to_path(result, base, tokens, value)
        return result

    @override
    def decode(  # type: ignore[override]
        self, s: str, flat: bool = True
    ) -> dict[str, str] | dict[str, list[str]]:
        # A query string is a sequence of "key=value" pairs joined by "&".
        # Each key must be non-empty and free of whitespace, "=" and "&";
        # each value must be free of whitespace and "&" (spaces are encoded
        # as "+" or "%20"). This accepts real-world keys such as array-style
        # "a[]" / "user[name]" / "user[name][first]" / "items[][id]" while
        # still rejecting other formats (TOML, YAML, JSON, XML),
        # plain text and URLs.
        pair_re = re.compile(r"^[^\s=&]+=[^\s&]*$")
        pairs = s.split("&")
        # Allow exactly one trailing empty segment (trailing "&" is valid)
        if pairs and not pairs[-1]:
            pairs = pairs[:-1]
        if all(pair_re.match(pair) for pair in pairs):
            # keep_blank_values=True: the pair_re above already accepts empty
            # values ("a="), so keep them instead of silently dropping the key.
            # parse_qsl keeps the original pairs order, needed to group
            # array-style keys (eg. "items[][id]=1&items[][id]=2").
            data = parse_qsl(s, keep_blank_values=True)
            return self._parse_bracket_notation(data)
        raise ValueError(f"Invalid query string: {s}")

    @staticmethod
    def _flatten_value(pairs: list[tuple[Any, Any]], prefix: Any, value: Any) -> None:
        """
        Flatten nested dicts / lists into bracket-notation pairs:
        - dict values  → "key[subkey]=value" (recursively)
        - list values → "key[]=value" (recursively)
        """
        if isinstance(value, Mapping):
            for sub_key, sub_value in value.items():
                QueryStringSerializer._flatten_value(
                    pairs, f"{prefix}[{sub_key}]", sub_value
                )
        elif isinstance(value, (list, tuple)):
            for item in value:
                if isinstance(item, (Mapping, list, tuple)):
                    QueryStringSerializer._flatten_value(pairs, f"{prefix}[]", item)
                else:
                    pairs.append((f"{prefix}[]", item))
        else:
            pairs.append((prefix, value))

    @override
    def encode(self, d: Mapping[str, Any], **kwargs: Any) -> str:
        # use the bracket notation supported by decode:
        # "a[]=1&a[]=2", "user[name]=joe", "user[name][first]=joe",
        # "items[][id]=1"
        pairs: list[tuple[Any, Any]] = []
        for key, value in d.items():
            self._flatten_value(pairs, key, value)
        kwargs.setdefault("safe", "[]")
        kwargs.setdefault("doseq", True)
        return urlencode(pairs, **kwargs)
