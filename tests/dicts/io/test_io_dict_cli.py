from io import StringIO
from unittest.mock import patch

from benedict.dicts.io import IODict

from .test_io_dict import io_dict_test_case


class io_dict_cli_test_case(io_dict_test_case):
    """
    This class describes an IODict / cli test case.
    """

    def test_from_cli_with_valid_data(self) -> None:
        s = """--url "https://github.com" --usernames another handle --languages Python --languages JavaScript -v --count --count --count"""
        # static method
        r = {
            "url": '"https://github.com"',
            "usernames": ["another", "handle"],
            "languages": ["Python", "JavaScript"],
            "v": True,
            "count": 3,
        }

        d = IODict.from_cli(s)
        self.assertTrue(isinstance(d, dict))
        self.assertEqual(d, r)
        # constructor
        d = IODict(s, format="cli")
        self.assertTrue(isinstance(d, dict))
        self.assertEqual(d, r)

    def test_from_cli_with_hyphenated_options(self) -> None:
        s = (
            "--output-dir build --user-names first last "
            "--log-level info --log-level debug --dry-run --dry-run --no-cache"
        )
        expected = {
            "output_dir": "build",
            "user_names": ["first", "last"],
            "log_level": ["info", "debug"],
            "dry_run": 2,
            "no_cache": True,
        }
        self.assertEqual(IODict.from_cli(s), expected)
        self.assertEqual(IODict(s, format="cli"), expected)

    def test_from_cli_with_hyphenated_values(self) -> None:
        s = "--name foo-bar --date 2020-01-02 --tag a-b --tag c-d --dry-run"
        expected = {
            "name": "foo-bar",
            "date": "2020-01-02",
            "tag": ["a-b", "c-d"],
            "dry_run": True,
        }
        self.assertEqual(IODict.from_cli(s), expected)

    def test_from_cli_with_quoted_values(self) -> None:
        # A quoted value containing spaces is a single value, and a
        # "--key"-looking word inside quotes is not an option.
        s = '--name "John Doe" --msg "hello --world" --age 30'
        expected = {
            "name": '"John Doe"',
            "msg": '"hello --world"',
            "age": "30",
        }
        self.assertEqual(IODict.from_cli(s), expected)
        self.assertEqual(IODict(s, format="cli"), expected)

        s = "--name 'John Doe' --age 30"
        expected = {"name": "'John Doe'", "age": "30"}
        self.assertEqual(IODict.from_cli(s), expected)

    def test_from_cli_with_equals_sign_values(self) -> None:
        s = (
            "--count=5 --name=foo-bar --url=https://example.com?a=b "
            "--tag=a --tag=b --empty= --verbose"
        )
        expected = {
            "count": "5",
            "name": "foo-bar",
            "url": "https://example.com?a=b",
            "tag": ["a", "b"],
            "empty": "",
            "verbose": True,
        }
        self.assertEqual(IODict.from_cli(s), expected)
        self.assertEqual(IODict(s, format="cli"), expected)

    def test_from_cli_with_negative_values(self) -> None:
        # Dashes followed by a digit are a negative number value,
        # not an option key.
        s = "--n -5 --m 2 --ratio -0.5 --verbose"
        expected = {
            "n": "-5",
            "m": "2",
            "ratio": "-0.5",
            "verbose": True,
        }
        self.assertEqual(IODict.from_cli(s), expected)
        self.assertEqual(IODict(s, format="cli"), expected)

    def test_from_cli_with_invalid_arguments(self) -> None:
        s = """--help -h"""
        # static method
        with self.assertRaises(ValueError):
            IODict.from_cli(s)
        # constructor
        with self.assertRaises(ValueError):
            IODict(s, format="cli")

    def test_from_cli_with_invalid_data(self) -> None:
        with (
            patch(
                "sys.stdout",
                new_callable=StringIO,
            ),
            patch(
                "sys.stderr",
                new_callable=StringIO,
            ),
        ):
            s = "Lorem ipsum est in ea occaecat nisi officia."
            # static method
            with self.assertRaises(ValueError):
                IODict.from_cli(s)
            # constructor
            with self.assertRaises(ValueError):
                IODict(s, format="cli")

    def test_to_cli(self) -> None:
        d = IODict(
            {
                "values": [
                    {"x": "1"},
                    {"x": "2"},
                    {"x": "3"},
                    {"x": "4"},
                    {"x": "5"},
                ],
            }
        )
        with self.assertRaises(NotImplementedError):
            _ = d.to_cli()
