import unittest

from benedict.serializers.query_string import QueryStringSerializer


class query_string_serializer_test_case(unittest.TestCase):
    """
    This class describes a query-string serializer test case.
    """

    def test_decode_query_string(self) -> None:
        serializer = QueryStringSerializer()
        s = "ok=1&test=2&lib=python%20benedict&author=Fabio+Caccamo&author=Fabio%20Caccamo"
        r = {
            "ok": "1",
            "test": "2",
            "lib": "python benedict",
            "author": "Fabio Caccamo",
        }
        self.assertEqual(serializer.decode(s), r)

    def test_decode_query_string_with_array_style_keys(self) -> None:
        serializer = QueryStringSerializer()
        self.assertEqual(serializer.decode("a[]=1&a[]=2"), {"a": ["1", "2"]})

    def test_decode_query_string_with_bracketed_keys(self) -> None:
        serializer = QueryStringSerializer()
        self.assertEqual(
            serializer.decode("user[name]=joe&user[age]=42"),
            {"user": {"name": "joe", "age": "42"}},
        )

    def test_decode_query_string_with_nested_bracketed_keys(self) -> None:
        # https://github.com/fabiocaccamo/python-benedict/issues/685
        serializer = QueryStringSerializer()
        self.assertEqual(
            serializer.decode("user[name][first]=john&user[name][last]=doe"),
            {"user": {"name": {"first": "john", "last": "doe"}}},
        )

    def test_decode_query_string_nested_dict_in_list_item(self) -> None:
        serializer = QueryStringSerializer()
        # Rack compares the full child path, so a nested dict stays one item
        self.assertEqual(
            serializer.decode("items[][p][b]=1&items[][p][c]=2"),
            {"items": [{"p": {"b": "1", "c": "2"}}]},
        )

    def test_decode_query_string_list_in_list_item(self) -> None:
        serializer = QueryStringSerializer()
        # a list append inside an item continues the current element
        self.assertEqual(
            serializer.decode("items[][a][]=1&items[][a][]=2"),
            {"items": [{"a": ["1", "2"]}]},
        )

    def test_decode_query_string_with_array_style_bracketed_keys(self) -> None:
        # https://github.com/fabiocaccamo/python-benedict/issues/685
        serializer = QueryStringSerializer()
        self.assertEqual(
            serializer.decode("items[][id]=1&items[][id]=2"),
            {"items": [{"id": "1"}, {"id": "2"}]},
        )

    def test_decode_query_string_with_invalid_data(self) -> None:
        serializer = QueryStringSerializer()
        with self.assertRaises(ValueError):
            serializer.decode("Lorem ipsum est in ea occaecat nisi officia.")

    def test_encode_query_string(self) -> None:
        serializer = QueryStringSerializer()
        d = {
            "ok": "1",
            "test": "2",
            "lib": "python benedict",
            "author": "Fabio Caccamo",
        }
        s = serializer.encode(d)
        self.assertEqual(serializer.decode(s), d)

    def test_encode_query_string_with_list_and_dict_values(self) -> None:
        serializer = QueryStringSerializer()
        d = {"ok": "1", "a": ["1", "2"], "user": {"name": "joe", "tags": ["x", "y"]}}
        s = serializer.encode(d)
        self.assertEqual(
            s, "ok=1&a[]=1&a[]=2&user[name]=joe&user[tags][]=x&user[tags][]=y"
        )
        self.assertEqual(serializer.decode(s), d)

    def test_encode_query_string_with_nested_dict_values(self) -> None:
        # https://github.com/fabiocaccamo/python-benedict/issues/685
        serializer = QueryStringSerializer()
        d = {"user": {"name": {"first": "john", "last": "doe"}}}
        s = serializer.encode(d)
        self.assertEqual(s, "user[name][first]=john&user[name][last]=doe")
        self.assertEqual(serializer.decode(s), d)

    def test_encode_query_string_with_list_of_dicts(self) -> None:
        # https://github.com/fabiocaccamo/python-benedict/issues/685
        serializer = QueryStringSerializer()
        d = {"items": [{"id": "1"}, {"id": "2"}]}
        s = serializer.encode(d)
        self.assertEqual(s, "items[][id]=1&items[][id]=2")
        self.assertEqual(serializer.decode(s), d)
