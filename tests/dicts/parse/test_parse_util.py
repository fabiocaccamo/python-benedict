from __future__ import annotations

import unittest
from typing import Any

from benedict.dicts.parse import parse_util


class parse_util_test_case(unittest.TestCase):
    """
    This class describes a parse utility test case.
    """

    def test_parse_bool(self) -> None:
        f = parse_util.parse_bool
        self.assertTrue(f(1))
        self.assertTrue(f(True))
        self.assertTrue(f("1"))
        self.assertTrue(f("True"))
        self.assertTrue(f("Yes"))
        self.assertTrue(f("Ok"))
        self.assertTrue(f("On"))
        self.assertFalse(f(None))
        self.assertFalse(f(0))
        self.assertFalse(f(False))
        self.assertFalse(f("0"))
        self.assertFalse(f("False"))
        self.assertFalse(f("No"))
        self.assertFalse(f("Ko"))
        self.assertFalse(f("Off"))

    def test_parse_date(self) -> None:
        # TODO
        pass

    def test_parse_datetime(self) -> None:
        # TODO
        pass

    def test_parse_datetime_with_extra_not_installed(self) -> None:
        # TODO
        pass

    def test_parse_decimal(self) -> None:
        # TODO
        pass

    def test_parse_dict(self) -> None:
        # TODO
        pass

    def test_parse_float(self) -> None:
        # TODO
        pass

    def test_parse_email(self) -> None:
        # TODO
        pass

    def test_parse_email_with_extra_not_installed(self) -> None:
        # TODO
        pass

    def test_parse_int(self) -> None:
        cases = [
            ("9007199254740993.0", 9007199254740993),
            ("-9007199254740993.9", -9007199254740993),
            ("9007199254740993e0", 9007199254740993),
            ("9.007199254740993e15", 9007199254740993),
            ("1.999999999999999999", 1),
            ("-1.999999999999999999", -1),
            ("42.0", 42),
            (" -4.9 ", -4),
            ("1_000.9", 1000),
            ("1e-999999999", 0),
            ("1e999999999", None),
            ("NaN", None),
            ("Infinity", None),
            ("invalid", None),
        ]
        for value, expected in cases:
            with self.subTest(value=value):
                self.assertEqual(parse_util.parse_int(value), expected)

    def test_parse_list(self) -> None:
        def f(value: Any) -> list[Any] | None:
            return parse_util.parse_list(value, separator=",")

        self.assertEqual(
            f(["0", "1", "2", "Hello World"]),
            ["0", "1", "2", "Hello World"],
        )
        self.assertEqual(f("0,1,2"), ["0", "1", "2"])
        self.assertEqual(f("0"), ["0"])
        self.assertEqual(f("1"), ["1"])
        self.assertEqual(f(""), None)
        self.assertEqual(f(None), None)

    def test_parse_list_with_valid_json(self) -> None:
        def f(value: Any) -> list[Any] | None:
            return parse_util.parse_list(value, separator=None)

        self.assertEqual(f("[0,1,2,3]"), [0, 1, 2, 3])

    def test_parse_list_with_json_whitespace(self) -> None:
        cases = [
            (" [1, 2] ", [1, 2]),
            ('\t\r\n[" a ", "b,c", null]\n', [" a ", "b,c", None]),
            (" [] ", []),
            (" {} ", None),
        ]
        for value, expected in cases:
            for separator in (None, ","):
                with self.subTest(value=value, separator=separator):
                    self.assertEqual(
                        parse_util.parse_list(value, separator=separator), expected
                    )

    def test_parse_list_preserves_non_json_whitespace(self) -> None:
        for value in (" a, b ", " [a,b] ", "   ", "\u00a0[1, 2]\u00a0"):
            with self.subTest(value=value):
                self.assertEqual(
                    parse_util.parse_list(value, separator=","), value.split(",")
                )
                self.assertIsNone(parse_util.parse_list(value, separator=None))

    def test_parse_list_with_invalid_json_with_separator(self) -> None:
        def f(value: Any) -> list[Any] | None:
            return parse_util.parse_list(value, separator=",")

        self.assertEqual(f("[a,b,c]"), ["[a", "b", "c]"])

    def test_parse_list_with_invalid_json_without_separator(self) -> None:
        def f(value: Any) -> list[Any] | None:
            return parse_util.parse_list(value, separator=None)

        self.assertEqual(f("[a,b,c]"), None)

    def test_parse_phonenumber(self) -> None:
        # TODO
        pass

    def test_parse_phonenumber_with_extra_not_installed(self) -> None:
        # TODO
        pass

    def test_parse_slug(self) -> None:
        # TODO
        pass

    def test_parse_str(self) -> None:
        # TODO
        pass

    def test_parse_str_with_extra_not_installed(self) -> None:
        # TODO
        pass

    def test_parse_uuid(self) -> None:
        # TODO
        pass
