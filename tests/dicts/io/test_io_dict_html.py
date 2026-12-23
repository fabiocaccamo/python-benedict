from unittest.mock import patch

from benedict.dicts.io import IODict
from benedict.exceptions import ExtrasRequireModuleNotFoundError

from .test_io_dict import io_dict_test_case


class io_dict_html_test_case(io_dict_test_case):
    """
    This class describes an IODict / html test case.
    """

    def test_from_html_with_valid_file_valid_content(self) -> None:
        filepath = self.input_path("valid-content.html")
        expected_title = (
            "Fabio Caccamo - Python/Django full-stack developer - Torino, Italy"
        )
        # static method
        d = IODict.from_html(filepath)
        self.assertTrue(isinstance(d, dict))
        self.assertEqual(d["html"]["head"]["title"], expected_title)
        # constructor explicit format
        d = IODict(filepath, format="html")
        self.assertTrue(isinstance(d, dict))
        self.assertEqual(d["html"]["head"]["title"], expected_title)
        # constructor implicit format
        d = IODict(filepath)
        self.assertTrue(isinstance(d, dict))
        self.assertEqual(d["html"]["head"]["title"], expected_title)

    def test_from_html_with_script_containing_comparison_operators(self) -> None:
        script = "if (a < b && c) { run(); }"
        s = f"<html><head><script>{script}</script></head><body><p>ok</p></body></html>"
        d = IODict.from_html(s)
        self.assertEqual(d["html"]["head"]["script"], script)
        self.assertEqual(d["html"]["body"]["p"], "ok")

    def test_from_html_preserves_raw_text_entities_and_comments(self) -> None:
        cases = (
            ("script", "var x = '&lt;&amp;&gt;';", "var x = '<&>';"),
            (
                "style",
                '.x::before { content: "&lt;&amp;&gt;"; }',
                '.x::before { content: "<&>"; }',
            ),
        )
        for tag, text, expected in cases:
            with self.subTest(tag=tag):
                s = f"<html><head><{tag}>{text}</{tag}></head></html>"
                d = IODict.from_html(s)
                self.assertEqual(d["html"]["head"][tag], expected)
        s = "<html><head><script><!-- if (a < b && c) { run(); } --></script></head></html>"
        d = IODict.from_html(s)
        self.assertIsNone(d["html"]["head"]["script"])

    @patch("benedict.serializers.html.html_installed", False)
    def test_from_html_with_valid_file_valid_content_but_xls_extra_not_installed(
        self,
    ) -> None:
        filepath = self.input_path("valid-content.html")
        # static method
        with self.assertRaises(ExtrasRequireModuleNotFoundError):
            _ = IODict.from_html(filepath)
        # constructor explicit format
        with self.assertRaises(ExtrasRequireModuleNotFoundError):
            _ = IODict(filepath, format="html")
        # constructor implicit format
        with self.assertRaises(ExtrasRequireModuleNotFoundError):
            _ = IODict(filepath)

    def test_from_html_with_valid_url_valid_content(self) -> None:
        expected_title = (
            "Fabio Caccamo - Python/Django full-stack developer - Torino, Italy"
        )
        url = "https://fabiocaccamo.com"

        # mock fsutil.read_file_from_url to avoid real HTTP calls
        with patch("benedict.dicts.io.io_util.fsutil.read_file_from_url") as mock_read:
            filepath = self.input_path("valid-content.html")
            with open(filepath, encoding="utf-8") as file:
                mock_html_content = file.read()
                mock_read.return_value = mock_html_content

            # static method
            d = IODict.from_html(url)
            self.assertTrue(isinstance(d, dict))
            self.assertEqual(d["html"]["head"]["title"], expected_title)

            # constructor explicit format
            d = IODict(url, format="html")
            self.assertTrue(isinstance(d, dict))
            self.assertEqual(d["html"]["head"]["title"], expected_title)

        # constructor implicit format (because there is not . html extension in the url)
        with self.assertRaises(ValueError):
            _ = IODict(url)

    def test_from_html_with_invalid_file(self) -> None:
        filepath = self.input_path("invalid-file.html")
        # static method
        with self.assertRaises(ValueError):
            IODict.from_html(filepath)
        # constructor explicit format
        with self.assertRaises(ValueError):
            IODict(filepath, format="html")
        # constructor implicit format
        with self.assertRaises(ValueError):
            IODict(filepath)

    def test_from_html_with_valid_url_invalid_content(self) -> None:
        url = "https://raw.githubusercontent.com/fabiocaccamo/python-benedict/main/README.md"
        # static method
        with self.assertRaises(ValueError):
            IODict.from_html(url)
        # constructor explicit format
        with self.assertRaises(ValueError):
            IODict(url, format="html")
        # constructor implicit format
        with self.assertRaises(ValueError):
            IODict(url)

    def test_from_html_with_invalid_url(self) -> None:
        url = "https://github.com/fabiocaccamo/python-benedict-invalid"
        # static method
        with self.assertRaises(ValueError):
            IODict.from_html(url)
        # constructor explicit format
        with self.assertRaises(ValueError):
            IODict(url, format="html")
        # constructor implicit format
        with self.assertRaises(ValueError):
            IODict(url)

    def test_to_html(self) -> None:
        d = IODict(
            {
                "html": {
                    "head": {},
                    "body": {},
                },
            }
        )
        with self.assertRaises(NotImplementedError):
            _ = d.to_html()
