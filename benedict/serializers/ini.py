from __future__ import annotations

from collections.abc import Callable
from configparser import RawConfigParser
from io import StringIO
from json.decoder import JSONDecodeError
from typing import Any

from benedict.serializers.abstract import AbstractSerializer
from benedict.serializers.json import JSONSerializer
from benedict.utils import type_util


class INISerializer(AbstractSerializer[str, dict[str, Any]]):
    """
    This class describes an ini serializer.
    """

    def __init__(self) -> None:
        super().__init__(
            extensions=[
                "ini",
            ],
        )
        self._json = JSONSerializer()

    @staticmethod
    def _get_parser(options: dict[str, Any]) -> RawConfigParser:
        optionxform = options.pop("optionxform", lambda key: key)
        parser = RawConfigParser(**options)
        if optionxform and callable(optionxform):
            parser.optionxform = optionxform  # type: ignore[method-assign]
        return parser

    @staticmethod
    def _get_section_option_value(
        parser: RawConfigParser, section: str, option: str
    ) -> str | int | float | bool | None:
        value: str | None = parser.get(section, option)
        if value is None:
            return None
        funcs: list[Callable[[str, str], int | float | bool]] = [
            parser.getint,
            parser.getfloat,
            parser.getboolean,
        ]
        for func in funcs:
            try:
                return func(section, option)
            except ValueError:
                continue
        return value

    def _decode_value(self, value: Any) -> Any:
        if type_util.is_string(value):
            try:
                return self._json.decode(value)
            except JSONDecodeError:
                pass
        return value

    def decode(self, s: str, **kwargs: Any) -> dict[str, Any]:
        parser = self._get_parser(options=kwargs)
        parser.read_string(s)
        data: dict[str, Any] = {}
        for option, _ in parser.defaults().items():
            value = self._get_section_option_value(
                parser, parser.default_section, option
            )
            data[option] = self._decode_value(value)
        for section in parser.sections():
            data[section] = {}
            for option, _ in parser.items(section):
                value = self._get_section_option_value(parser, section, option)
                data[section][option] = self._decode_value(value)
        return data

    def encode(self, d: dict[str, Any], **kwargs: Any) -> str:
        parser = self._get_parser(options=kwargs)
        for key, value in d.items():
            if not type_util.is_dict(value):
                if type_util.is_list_or_tuple(value):
                    value = self._json.encode(value)
                parser.set(
                    parser.default_section, key, None if value is None else f"{value}"
                )
                continue
            section = key
            parser.add_section(section)
            for option_key, option_value in value.items():
                if type_util.is_dict_or_list_or_tuple(option_value):
                    parser.set(section, option_key, self._json.encode(option_value))
                else:
                    parser.set(section, option_key, option_value)
        str_data = StringIO()
        parser.write(str_data)
        return str_data.getvalue()
