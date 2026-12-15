from benedict.dicts.io import IODict

from .test_io_dict import io_dict_test_case


class io_dict_query_string_test_case(io_dict_test_case):
    """
    This class describes an IODict / query-string test case.
    """

    def test_from_query_string_with_valid_data(self) -> None:
        s = "ok=1&test=2&page=3&lib=python%20benedict&author=Fabio+Caccamo&author=Fabio%20Caccamo"
        r = {
            "ok": "1",
            "test": "2",
            "page": "3",
            "lib": "python benedict",
            "author": "Fabio Caccamo",
        }
        # static method
        d = IODict.from_query_string(s)
        self.assertTrue(isinstance(d, dict))
        self.assertEqual(d, r)
        # constructor
        d = IODict(s, format="query_string")
        self.assertTrue(isinstance(d, dict))
        self.assertEqual(d, r)

    def test_from_query_string_with_array_style_keys(self) -> None:
        # array-style keys (PHP / HTML form syntax) are valid query strings
        s = "a[]=1&a[]=2"
        r = {"a": ["1", "2"]}
        # static method
        d = IODict.from_query_string(s)
        self.assertTrue(isinstance(d, dict))
        self.assertEqual(d, r)
        # constructor
        d = IODict(s, format="query_string")
        self.assertTrue(isinstance(d, dict))
        self.assertEqual(d, r)

    def test_from_query_string_with_bracketed_keys(self) -> None:
        s = "user[name]=joe&user[age]=42"
        r = {"user": {"name": "joe", "age": "42"}}
        # static method
        d = IODict.from_query_string(s)
        self.assertTrue(isinstance(d, dict))
        self.assertEqual(d, r)

    def test_from_query_string_with_nested_bracketed_keys(self) -> None:
        # https://github.com/fabiocaccamo/python-benedict/issues/685
        s = "user[name][first]=john&user[name][last]=doe"
        r = {"user": {"name": {"first": "john", "last": "doe"}}}
        # static method
        d = IODict.from_query_string(s)
        self.assertTrue(isinstance(d, dict))
        self.assertEqual(d, r)

    def test_from_query_string_with_array_style_bracketed_keys(self) -> None:
        # https://github.com/fabiocaccamo/python-benedict/issues/685
        s = "items[][id]=1&items[][id]=2"
        r = {"items": [{"id": "1"}, {"id": "2"}]}
        # static method
        d = IODict.from_query_string(s)
        self.assertTrue(isinstance(d, dict))
        self.assertEqual(d, r)

    def test_from_query_string_with_trailing_ampersand(self) -> None:
        s = "a=1&"
        r = {"a": "1"}
        # static method
        d = IODict.from_query_string(s)
        self.assertTrue(isinstance(d, dict))
        self.assertEqual(d, r)
        # constructor
        d = IODict(s, format="query_string")
        self.assertTrue(isinstance(d, dict))
        self.assertEqual(d, r)

    def test_from_query_string_with_empty_values(self) -> None:
        # empty values ("a=") are valid query-string pairs and must be kept,
        # not silently dropped
        s = "a=&b=2"
        r = {"a": "", "b": "2"}
        # static method
        d = IODict.from_query_string(s)
        self.assertTrue(isinstance(d, dict))
        self.assertEqual(d, r)
        # constructor
        d = IODict(s, format="query_string")
        self.assertTrue(isinstance(d, dict))
        self.assertEqual(d, r)
        # round-trip: encoding back yields the same query string
        self.assertEqual(d.to_query_string(), s)

    def test_from_query_string_with_valid_data_flat_false(self) -> None:
        s = "a=1&b=2"
        r = {"a": "1", "b": "2"}
        # static method
        d = IODict.from_query_string(s, flat=False)
        self.assertTrue(isinstance(d, dict))
        self.assertEqual(d, r)
        # constructor
        d = IODict(s, format="query_string", flat=False)
        self.assertTrue(isinstance(d, dict))
        self.assertEqual(d, r)

    def test_from_query_string_with_invalid_data(self) -> None:
        s = "Lorem ipsum est in ea occaecat nisi officia."
        # static method
        with self.assertRaises(ValueError):
            IODict.from_query_string(s)
        # constructor
        with self.assertRaises(ValueError):
            IODict(s, format="query_string")

    def test_from_query_string_with_valid_file_valid_content(self) -> None:
        filepath = self.input_path("valid-content.qs")
        # static method
        d = IODict.from_query_string(filepath)
        self.assertTrue(isinstance(d, dict))
        # constructor
        d = IODict(filepath, format="query_string")
        self.assertTrue(isinstance(d, dict))
        # constructor with format autodetection
        d = IODict(filepath)
        self.assertTrue(isinstance(d, dict))

    def test_from_query_string_with_valid_file_valid_content_invalid_format(
        self,
    ) -> None:
        filepath = self.input_path("valid-content.base64")
        with self.assertRaises(ValueError):
            IODict.from_query_string(filepath)
        filepath = self.input_path("valid-content.json")
        with self.assertRaises(ValueError):
            IODict.from_query_string(filepath)
        filepath = self.input_path("valid-content.toml")
        with self.assertRaises(ValueError):
            IODict.from_query_string(filepath)
        filepath = self.input_path("valid-content.xml")
        with self.assertRaises(ValueError):
            IODict.from_query_string(filepath)
        filepath = self.input_path("valid-content.yml")
        with self.assertRaises(ValueError):
            IODict.from_query_string(filepath)

    def test_from_query_string_with_valid_file_invalid_content(self) -> None:
        filepath = self.input_path("invalid-content.qs")
        # static method
        with self.assertRaises(ValueError):
            IODict.from_query_string(filepath)
        # constructor
        with self.assertRaises(ValueError):
            IODict(filepath, format="query_string")

    def test_from_query_string_with_invalid_file(self) -> None:
        filepath = self.input_path("invalid-file.qs")
        # static method
        with self.assertRaises(ValueError):
            IODict.from_query_string(filepath)
        # constructor
        with self.assertRaises(ValueError):
            IODict(filepath, format="query_string")

    def test_from_query_string_with_valid_url_valid_content(self) -> None:
        url = self.input_url("valid-content.qs")
        # static method
        d = IODict.from_query_string(url)
        self.assertTrue(isinstance(d, dict))
        # constructor
        d = IODict(url, format="query_string")
        self.assertTrue(isinstance(d, dict))
        # constructor with format autodetection
        d = IODict(url)
        self.assertTrue(isinstance(d, dict))

    def test_from_query_string_with_valid_url_invalid_content(self) -> None:
        url = "https://github.com/fabiocaccamo/python-benedict"
        # static method
        with self.assertRaises(ValueError):
            IODict.from_query_string(url)
        # constructor
        with self.assertRaises(ValueError):
            IODict(url, format="query_string")

    def test_from_query_string_with_invalid_url(self) -> None:
        url = "https://github.com/fabiocaccamo/python-benedict-invalid"
        # static method
        with self.assertRaises(ValueError):
            IODict.from_query_string(url)
        # constructor
        with self.assertRaises(ValueError):
            IODict(url, format="query_string")

    def test_to_query_string(self) -> None:
        d = IODict(
            {
                "ok": "1",
                "test": "2",
                "page": "3",
                "lib": "python benedict",
                "author": "Fabio Caccamo",
            }
        )
        s = d.to_query_string()
        self.assertEqual(d, IODict.from_query_string(s))

    def test_to_query_string_with_list_and_dict_values(self) -> None:
        # mirror of the array-style and bracketed keys of from_query_string
        d = IODict(
            {"ok": "1", "a": ["1", "2"], "user": {"name": "joe", "tags": ["x", "y"]}}
        )
        s = d.to_query_string()
        r = "ok=1&a[]=1&a[]=2&user[name]=joe&user[tags][]=x&user[tags][]=y"
        self.assertEqual(s, r)
        self.assertEqual(IODict.from_query_string(s), d)

    def test_to_query_string_with_nested_dict_values(self) -> None:
        # https://github.com/fabiocaccamo/python-benedict/issues/685
        d = IODict({"user": {"name": {"first": "john", "last": "doe"}}})
        s = d.to_query_string()
        self.assertEqual(s, "user[name][first]=john&user[name][last]=doe")
        self.assertEqual(IODict.from_query_string(s), d)

    def test_to_query_string_with_list_of_dicts(self) -> None:
        # https://github.com/fabiocaccamo/python-benedict/issues/685
        d = IODict({"items": [{"id": "1"}, {"id": "2"}]})
        s = d.to_query_string()
        self.assertEqual(s, "items[][id]=1&items[][id]=2")
        self.assertEqual(IODict.from_query_string(s), d)

    def test_to_query_string_with_deeply_nested_values_roundtrip(self) -> None:
        # https://github.com/fabiocaccamo/python-benedict/issues/685
        d = IODict(
            {
                "user": {"name": {"first": "john", "last": "doe"}},
                "items": [{"id": "1"}, {"id": "2"}],
                "filters": {"status": ["new", "open"]},
            }
        )
        s = d.to_query_string()
        self.assertEqual(IODict.from_query_string(s), d)

    def test_to_query_string_with_special_characters_in_bracketed_values(self) -> None:
        d = IODict({"a": ["x y", "é&=", "[z]"], "user": {"first name": "j&o=e"}})
        self.assertEqual(IODict.from_query_string(d.to_query_string()), d)

    def test_to_query_string_file(self) -> None:
        d = IODict(
            {
                "ok": "1",
                "test": "2",
                "page": "3",
                "lib": "python benedict",
                "author": "Fabio Caccamo",
            }
        )
        filepath = self.output_path("test_to_query_string_file.qs")
        d.to_query_string(filepath=filepath)
        self.assertFileExists(filepath)
        self.assertEqual(d, IODict.from_query_string(filepath))

    def test_from_query_string_with_repeated_bracketed_values(self) -> None:
        s = "user[t]=a&user[t]=b&user[t]=c&user[t]=d"
        expected = {"user": {"t": ["a", "b", "c", "d"]}}
        self.assertEqual(IODict.from_query_string(s), expected)

    def test_from_query_string_with_list_of_dicts_multiple_keys(self) -> None:
        s = "items[][id]=1&items[][n]=x&items[][id]=2"
        expected = {"items": [{"id": "1", "n": "x"}, {"id": "2"}]}
        self.assertEqual(IODict.from_query_string(s), expected)

    def test_from_query_string_with_too_deep_bracketed_keys(self) -> None:
        s = "a" + "[b]" * 101 + "=x"
        with self.assertRaises(ValueError):
            IODict.from_query_string(s)
