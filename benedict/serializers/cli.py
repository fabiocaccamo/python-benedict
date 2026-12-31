from __future__ import annotations

from argparse import ArgumentError, ArgumentParser
from collections import Counter
from re import Pattern, finditer, fullmatch
from shlex import split as shlex_split
from typing import Any, NoReturn

from benedict.serializers.abstract import AbstractSerializer
from benedict.utils import type_util


class CLISerializer(AbstractSerializer[str | None, dict[str, Any]]):
    """
    This class describes a CLI serializer.
    """

    regex_keys_with_values = r"(?<!\S)-+(?!\d)\w[\w-]*(?=\s[^\s-]|=|\s-\d)"
    """
    Regex string.
    Used to search for keys (e.g. -STRING or --STRING)
    that *aren't* followed by another key

    Example input: script.py --username example --verbose -d -e email@example.com
    - Matches: --username, -e
    - Doesn't match: script.py, example, --verbose, -d, email@example.com
    """

    regex_all_keys = r"(?<!\S)-+(?!\d)\w[\w-]*"
    """
    Regex string.
    Used to search for keys (e.g. -STRING or --STRING)
    no matter if they are followed by another key

    Example input: script.py --username example --verbose -d -e email@example.com
    - Matches: --username, --verbose, -d, -e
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
    def _get_parser(options: dict[str, Any]) -> ArgumentParser:
        parser = ArgumentParser(**options)
        return parser

    @staticmethod
    def _get_keys(tokens: list[str]) -> tuple[set[str], Counter[str]]:
        def key_of(token: str) -> str | None:
            # A key is dashes followed by a non-digit, so a negative
            # number such as "-5" is a value, not an option. The value
            # may also be attached with "=", as in "--count=5".
            key = token.split("=", 1)[0]
            return key if fullmatch(r"-+(?!\d)\w[\w-]*", key) else None

        keys_with_values = {
            key
            for index, token in enumerate(tokens)
            if (key := key_of(token)) is not None
            and (
                "=" in token
                or (index + 1 < len(tokens) and key_of(tokens[index + 1]) is None)
            )
        }
        all_keys = Counter(
            key for token in tokens if (key := key_of(token)) is not None
        )
        return keys_with_values, all_keys

    def decode(self, s: str | None = None, **kwargs: Any) -> dict[str, Any]:
        parser = self._get_parser(options=kwargs)

        # Tokenize with shlex so a quoted value containing spaces (or a
        # "--key"-looking word) stays a single value instead of being
        # split apart. posix=False keeps the quotes themselves, matching
        # the existing handling of quoted values. Fall back to a plain
        # split for unbalanced quotes.
        try:
            tokens = shlex_split(s or "", posix=False)
        except ValueError:
            tokens = (s or "").split()

        keys_with_values, all_keys = self._get_keys(tokens)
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
            args = parser.parse_args(tokens)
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
