from __future__ import annotations

from argparse import ArgumentError, ArgumentParser
from collections import Counter
from re import Pattern, finditer, fullmatch
from typing import Any, NoReturn, cast

from benedict.serializers.abstract import AbstractSerializer
from benedict.utils import type_util


class CLISerializer(AbstractSerializer[str | None, dict[str, Any]]):
    """
    This class describes a CLI serializer.
    """

    regex_keys_with_values = r"(?<!\S)-+[a-zA-Z_][\w-]*(?=\s+(?!\s*-+[a-zA-Z_])\S)"
    """
    Regex string.
    Used to search for keys (e.g. -STRING or --STRING)
    that *aren't* followed by another key

    Option keys must start with a letter or an underscore, so tokens like
    negative numbers ("-5", "-1.5") are treated as values, not as keys.

    Example input: script.py --username example --verbose -d -e email@example.com --count -5
    - Matches: --username, -e, --count
    - Doesn't match: script.py, example, --verbose, -d, email@example.com, -5
    """

    regex_all_keys = r"(?<!\S)-+\w[\w-]*"
    """
    Regex string.
    Used to search for keys (e.g. -STRING or --STRING)
    no matter if they are followed by another key

    A number token is a key too, unless it is the value of the option
    right before it — that is decided by position in [`CLISerializer.decode`]
    (a number directly after an option is its value, anywhere else it is a flag).

    Example input: script.py --username example --verbose -d -e email@example.com --count -5
    - Matches: --username, --verbose, -d, -e, --count
    - Doesn't match: script.py, example, email@example.com
    """

    def __init__(self) -> None:
        super().__init__(
            extensions=["cli"],
        )

    @staticmethod
    def parse_keys(regex: str | Pattern[str], string: str | None) -> list[str]:
        if not string:
            return []
        # For some reason findall didn't work
        results = [match.group(0) for match in finditer(regex, string)]
        return results

    """Helper method, returns a list of --keys based on the regex used"""

    @staticmethod
    def _is_option(token: str) -> bool:
        """Whether the token is a named option (-STRING or --STRING)."""
        if not token.startswith("-"):
            return False
        name = token.lstrip("-")
        return bool(name) and (name[0].isalpha() or name[0] == "_")

    @staticmethod
    def _is_number(token: str) -> bool:
        """Whether the token is a negative number (-5, -1.5)."""
        return fullmatch(r"-+\d+(?:\.\d+)?", token) is not None

    @classmethod
    def _parse_all_keys(cls, string: str | None) -> list[str]:
        """The option keys of `string`: named options, and the number tokens
        that are not the value of the option right before them — a number
        directly after an option is its value, a number anywhere else is a
        flag, as it has always been (issue #689)."""
        tokens = string.split() if string else []
        keys = []
        for position, token in enumerate(tokens):
            number_value = (
                position > 0
                and cls._is_number(token)
                and cls._is_option(tokens[position - 1])
            )
            if cls._is_option(token) or (cls._is_number(token) and not number_value):
                keys.append(token)
        return keys

    @staticmethod
    def _get_parser(options: dict[str, Any]) -> ArgumentParser:
        parser = ArgumentParser(**options)
        return parser

    def decode(self, s: str | None = None, **kwargs: Any) -> dict[str, Any]:
        parser = self._get_parser(options=kwargs)

        keys_with_values = set(self.parse_keys(self.regex_keys_with_values, s))
        all_keys = Counter(self._parse_all_keys(s))
        for key in all_keys:
            count = all_keys[key]

            try:
                # If the key has a value...
                if key in keys_with_values:
                    # and is defined once, collect the values
                    if count == 1:
                        parser.add_argument(
                            key,
                            nargs="*",
                            # This puts multiple values in a list
                            # even though this won't always be wanted
                            # This is adressed after the dict is generated
                            required=False,
                        )
                    # and is defined multiple times, collect the values
                    else:
                        parser.add_argument(key, action="append", required=False)

                # If the key doesn't have a value...
                else:
                    # and is defined once, store as bool
                    if count <= 1:
                        parser.add_argument(key, action="store_true", required=False)
                    # and is defined multiple times, count how many times
                    else:
                        parser.add_argument(key, action="count", required=False)

            except ArgumentError as error:
                raise ValueError from error

        try:
            args = parser.parse_args(cast("str", s).split())
        except BaseException as error:
            raise ValueError from error

        dict = vars(args)
        for key in dict:
            value = dict[key]
            # If only one value was written,
            # return that value instead of a list
            if type_util.is_list(value) and len(value) == 1:
                dict[key] = value[0]

        return dict

    def encode(self, d: Any, **kwargs: Any) -> NoReturn:
        raise NotImplementedError
