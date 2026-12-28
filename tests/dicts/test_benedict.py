from __future__ import annotations

import re
import unittest
from datetime import datetime
from decimal import Decimal
from types import MappingProxyType
from typing import Any

from benedict import benedict


class benedict_test_case(unittest.TestCase):
    """
    This class describes a benedict test case.
    """

    def test_init_mapping_with_keywords(self) -> None:
        source = {"existing": 1}
        wrapped = benedict(
            source, existing=2, added=3, keypath_separator="/", keyattr_enabled=False
        )
        self.assertEqual(wrapped, {"existing": 2, "added": 3})
        self.assertIs(wrapped.dict(), source)
        self.assertEqual(source, {"existing": 2, "added": 3})
        self.assertEqual(wrapped.keypath_separator, "/")
        self.assertFalse(wrapped.keyattr_enabled)

    def test_init_readonly_mapping_with_keywords(self) -> None:
        source = MappingProxyType({"existing": 1})
        wrapped = benedict(source, existing=2, added=3)
        self.assertEqual(wrapped, {"existing": 2, "added": 3})
        self.assertEqual(source, {"existing": 1})
        self.assertIs(benedict(source).dict(), source)

    def test_clean_nested_tuple_and_set_values(self) -> None:
        data = benedict(
            {"tuple": ({"keep": 1, "drop": None}, (None, 2)), "set": {(None, 3)}}
        )
        self.assertIsNone(data.clean())
        self.assertEqual(data, {"tuple": ({"keep": 1}, (2,)), "set": {(3,)}})

    def test_remove_integer_key(self) -> None:
        data = {0: "removed", "keep": 1}
        wrapped = benedict(data)
        self.assertIsNone(wrapped.remove(0))
        self.assertEqual(data, {"keep": 1})
        self.assertEqual(wrapped, {"keep": 1})

    def test_reversed_after_mutation(self) -> None:
        data = {"a": 1}
        wrapped = benedict(data)
        wrapped["b"] = 2
        self.assertEqual(list(reversed(wrapped)), ["b", "a"])
        del data["a"]
        self.assertEqual(list(reversed(wrapped)), ["b"])
        wrapped.freeze()
        self.assertEqual(list(reversed(wrapped)), ["b"])

    def test_inequality_after_mutation(self) -> None:
        original = {"count": 1}
        wrapped = benedict(original)
        wrapped["count"] = 2
        for other in ({"count": 2}, benedict({"count": 2})):
            with self.subTest(other_type=type(other)):
                self.assertTrue(wrapped == other)
                self.assertFalse(wrapped != other)
                self.assertFalse(other != wrapped)
        self.assertTrue(wrapped != {"count": 1})
        self.assertTrue({"count": 1} != wrapped)

    def test_inplace_union_preserves_keypath_configuration(self) -> None:
        source = {"item": {"name": "old"}}
        b = benedict(source, keypath_separator="/")
        original = b
        b |= {"item": {"name": "new"}}
        self.assertIs(b, original)
        self.assertEqual(b["item/name"], "new")
        self.assertEqual(source, {"item": {"name": "new"}})

    def test_inplace_union_validates_keypath_separator(self) -> None:
        for use_pointer in (False, True):
            with self.subTest(use_pointer=use_pointer):
                source = {"existing": 1}
                b = benedict(source) if use_pointer else benedict(existing=1)
                with self.assertRaises(ValueError):
                    b |= {"invalid.key": 3}
                self.assertEqual(b, {"existing": 1})
                b |= {"added": 2}
                self.assertEqual(b, {"existing": 1, "added": 2})

    def test_clean(self) -> None:
        d = {
            "a": {},
            "b": {"x": 1},
            "c": [],
            "d": [0, 1],
            "e": 0.0,
            "f": "",
            "g": None,
            "h": "0",
        }
        bd = benedict(d.copy())
        bd.clean()
        r = {
            "b": {"x": 1},
            "d": [0, 1],
            "e": 0.0,
            "h": "0",
        }
        self.assertEqual(bd, r)

        bd = benedict(d.copy())
        bd.clean(collections=False)
        r = {
            "a": {},
            "b": {"x": 1},
            "c": [],
            "d": [0, 1],
            "e": 0.0,
            "h": "0",
        }
        self.assertEqual(bd, r)

        bd = benedict(d.copy())
        bd.clean(strings=False)
        r = {
            "b": {"x": 1},
            "d": [0, 1],
            "e": 0.0,
            "f": "",
            "h": "0",
        }
        self.assertEqual(bd, r)

    def test_clone(self) -> None:
        d = {
            "a": {
                "b": {
                    "c": 1,
                }
            }
        }
        b = benedict(d)
        c = b.clone()
        self.assertEqual(type(b), type(c))
        self.assertTrue(isinstance(c, benedict))
        self.assertEqual(b, c)
        self.assertFalse(c is b)
        c["a"]["b"]["c"] = 2
        self.assertEqual(b["a"]["b"]["c"], 1)
        self.assertEqual(c["a"]["b"]["c"], 2)

    def test_copy(self) -> None:
        d = {
            "a": {
                "b": {
                    "c": 1,
                }
            }
        }
        b = benedict(d)
        c = b.copy()
        self.assertEqual(type(b), type(c))
        self.assertTrue(isinstance(c, benedict))
        self.assertEqual(b, c)
        self.assertFalse(c is b)
        c["a.b.c"] = 2
        self.assertEqual(b.get("a.b.c"), 2)
        self.assertEqual(c.get("a.b.c"), 2)

    def test_copy_preserves_literal_indexed_keys(self) -> None:
        for copy in (benedict.copy, benedict.deepcopy):
            with self.subTest(method=copy.__name__):
                b = benedict({"rows": [1], "rows[0]": 2})
                copied = copy(b)
                self.assertEqual(b["rows"], [1])
                self.assertEqual(copied, {"rows": [1], "rows[0]": 2})

    def test_copy_with_custom_keypath_separator(self) -> None:
        d = {
            "a": {
                "b": {
                    "c": 1,
                }
            }
        }
        b = benedict(d, keypath_separator="/")
        c = b.copy()
        self.assertEqual(c.keypath_separator, "/")

    def test_deepcopy(self) -> None:
        d = {
            "a": {
                "b": {
                    "c": 1,
                }
            }
        }
        b = benedict(d)
        c = b.deepcopy()
        self.assertEqual(type(b), type(c))
        self.assertEqual(b, c)
        self.assertFalse(c is b)
        c["a.b.c"] = 2
        self.assertEqual(b.get("a.b.c"), 1)
        self.assertEqual(c.get("a.b.c"), 2)

    def test_deepcopy_with_custom_keypath_separator(self) -> None:
        d = {
            "a": {
                "b": {
                    "c": 1,
                }
            }
        }
        b = benedict(d, keypath_separator="/")
        c = b.deepcopy()
        self.assertEqual(c.keypath_separator, "/")

    def test_deepcopy_with_custom_keys(self) -> None:
        class Key:
            pass

        key = Key()
        b = benedict({key: [key]})
        c = b.deepcopy()
        key_copy = next(iter(c))
        self.assertIsNot(key_copy, key)
        self.assertIs(c[key_copy][0], key_copy)

    def test_deepcopy_with_backreference(self) -> None:
        class Item:
            parent: Any = None

        item = Item()
        b = benedict()
        item.parent = b
        b["item"] = item
        c = b.deepcopy()
        self.assertIs(c["item"].parent, c)

    def test_deepupdate_with_single_dict(self) -> None:
        d = {
            "a": 1,
            "b": 1,
        }
        a = {
            "b": 2,
            "c": 3,
        }
        bd = benedict(d)
        bd.deepupdate(a)
        r = {
            "a": 1,
            "b": 2,
            "c": 3,
        }
        self.assertEqual(bd, r)

    def test_deepupdate_with_multiple_dicts(self) -> None:
        d = {
            "a": 1,
            "b": 1,
        }
        a = {
            "b": 2,
            "c": 3,
            "d": 3,
        }
        b = {
            "d": 5,
            "e": 5,
        }
        c = {
            "d": 4,
            "f": 6,
        }
        bd = benedict(d)
        bd.deepupdate(a, b, c)
        r = {
            "a": 1,
            "b": 2,
            "c": 3,
            "d": 4,
            "e": 5,
            "f": 6,
        }
        self.assertEqual(bd, r)

    def test_deepupdate(self) -> None:
        d = {
            "a": 1,
            "b": {
                "c": {
                    "x": 2,
                    "y": 3,
                },
                "d": {
                    "x": 4,
                    "y": 5,
                },
                "e": {
                    "x": 6,
                    "y": 7,
                },
            },
        }
        a = {
            "a": 0,
            "b": {
                "c": 1,
                "d": {
                    "y": 1,
                    "z": 2,
                },
                "e": {
                    "f": {
                        "x": 2,
                        "y": 3,
                    },
                    "g": {
                        "x": 4,
                        "y": 5,
                    },
                },
            },
        }
        bd = benedict(d)
        bd.deepupdate(a)
        r = {
            "a": 0,
            "b": {
                "c": 1,
                "d": {
                    "x": 4,
                    "y": 1,
                    "z": 2,
                },
                "e": {
                    "f": {
                        "x": 2,
                        "y": 3,
                    },
                    "g": {
                        "x": 4,
                        "y": 5,
                    },
                    "x": 6,
                    "y": 7,
                },
            },
        }
        self.assertEqual(bd, r)

    def test_dump(self) -> None:
        d = {
            "a": {
                "b": {
                    "c": 1,
                }
            }
        }
        b = benedict(d)
        expected_output = """{
    "a": {
        "b": {
            "c": 1
        }
    }
}"""
        output = benedict.dump(b)
        self.assertEqual(output, expected_output)
        output = b.dump()
        self.assertEqual(output, expected_output)

    def test_dump_with_explicit_empty_data(self) -> None:
        b = benedict({"existing": "value"})
        for data, expected in (({}, "{}"), ([], "[]")):
            with self.subTest(data=data):
                self.assertEqual(b.dump(data), expected)
                self.assertEqual(benedict.dump(data), expected)
        self.assertEqual(b, {"existing": "value"})

    def test_dump_with_explicit_nonempty_data(self) -> None:
        b = benedict({"existing": "value"})
        self.assertEqual(b.dump([1]), "[\n    1\n]")
        self.assertEqual(b.dump(None), b.dump())

    def test_dump_with_datetime(self) -> None:
        d = {
            "datetime": datetime(2019, 6, 11),
        }
        b = benedict(d)
        expected_output = """{
    "datetime": "2019-06-11T00:00:00"
}"""
        output = b.dump()
        self.assertEqual(output, expected_output)

    def test_dump_with_decimal(self) -> None:
        d = {
            "decimal": Decimal("1.75"),
        }
        b = benedict(d)
        expected_output = """{
    "decimal": "1.75"
}"""
        output = b.dump()
        self.assertEqual(output, expected_output)

    def test_filter(self) -> None:
        d = {
            "a": 1,
            "b": 2,
            "c": "4",
            "e": "5",
            "f": 6,
            "g": 7,
        }
        b = benedict(d)
        with self.assertRaises(ValueError):
            f = b.filter(True)  # type: ignore[arg-type]
        f = b.filter(lambda key, val: isinstance(val, int))
        r = {
            "a": 1,
            "b": 2,
            "f": 6,
            "g": 7,
        }
        self.assertEqual(type(b), type(f))
        self.assertTrue(isinstance(f, benedict))
        self.assertEqual(f, r)
        self.assertFalse(b is f)

    def test_filter_with_custom_keypath_separator(self) -> None:
        d = {
            "a.b": 1,
            "b.c": 2,
            "c.d": 3,
            "e.f": "4",
            "f.g": "5",
        }
        b = benedict(d, keypath_separator="/")
        f = b.filter(lambda key, val: isinstance(val, int))
        r = {
            "a.b": 1,
            "b.c": 2,
            "c.d": 3,
        }
        self.assertEqual(type(b), type(f))
        self.assertTrue(isinstance(f, benedict))
        self.assertEqual(f, r)
        self.assertFalse(b is f)
        self.assertEqual(b.keypath_separator, f.keypath_separator)

    def test_filter_with_parse(self) -> None:
        d = {
            "a": {
                "ok": "yes",
            },
            "b": {
                "ok": "no",
            },
            "c": {
                "ok": "yes",
            },
            "e": {
                "ok": "no",
            },
            "f": {
                "ok": "yes",
            },
            "g": {
                "ok": "no",
            },
        }
        b = benedict(d)
        f = b.filter(lambda key, val: benedict(val).get_bool("ok"))
        r = {
            "a": {
                "ok": "yes",
            },
            "c": {
                "ok": "yes",
            },
            "f": {
                "ok": "yes",
            },
        }
        self.assertEqual(f, r)
        self.assertTrue(isinstance(f, benedict))

    def test_filter_deep(self) -> None:
        d = {
            "a": 1,
            "b": "hello",
            "nested": {
                "c": 2,
                "d": "world",
            },
        }
        b = benedict(d)
        f = b.filter(lambda key, val: not isinstance(val, str), deep=True)
        r = {
            "a": 1,
            "nested": {
                "c": 2,
            },
        }
        self.assertTrue(isinstance(f, benedict))
        self.assertFalse(b is f)
        self.assertEqual(f, r)

    def test_filter_deep_with_keypath(self) -> None:
        # deep=True applies the predicate recursively on each plain-dict level;
        # keypath resolution is NOT involved because the predicate receives the
        # raw key at each level ("a", "b", "nested"), not a composed keypath.
        d = {
            "a": 1,
            "secret": "hidden",
            "nested": {
                "secret": "also hidden",
                "value": 42,
            },
        }
        b = benedict(d)
        f = b.filter(lambda key, val: key != "secret", deep=True)
        r = {
            "a": 1,
            "nested": {
                "value": 42,
            },
        }
        self.assertTrue(isinstance(f, benedict))
        self.assertEqual(f, r)

    def test_find(self) -> None:
        d = {
            "a": 1,
            "b": 2,
            "c": {
                "d": {
                    "e": 3,
                    "f": 4,
                }
            },
        }
        b = benedict(d)
        r = b.find(["x.y.z", "a.b.c", "c.d.e"])
        self.assertEqual(r, 3)

    def test_flatten(self) -> None:
        d = {
            "a": 1,
            "b": 2,
            "c": {
                "d": {
                    "e": 3,
                    "f": 4,
                    "g": {
                        "h": 5,
                    },
                }
            },
        }
        b = benedict(d)
        f = b.flatten()
        r = {
            "a": 1,
            "b": 2,
            "c_d_e": 3,
            "c_d_f": 4,
            "c_d_g_h": 5,
        }
        self.assertEqual(f, r)
        self.assertEqual(type(b), type(f))
        self.assertTrue(isinstance(f, benedict))

    def test_flatten_with_falsy_parent_keys(self) -> None:
        for key in (0, False, None, ""):
            with self.subTest(key=key):
                source = benedict({key: {"child": 1}, "child": 2})
                result = source.flatten()
                self.assertEqual(result, {f"{key}_child": 1, "child": 2})
                self.assertIsInstance(result, benedict)
                self.assertEqual(source, {key: {"child": 1}, "child": 2})

    def test_flatten_empty_parent_keys_round_trip(self) -> None:
        for separator in ("_", "/"):
            with self.subTest(separator=separator):
                data = {"": {"": 1, "items": [{"value": 2}]}, "value": 3}
                source = benedict(data)
                result = source.flatten(separator=separator, indexes=True)
                self.assertEqual(
                    result,
                    {
                        separator: 1,
                        f"{separator}items[0]{separator}value": 2,
                        "value": 3,
                    },
                )
                self.assertIsInstance(result, benedict)
                self.assertEqual(result.unflatten(separator=separator), data)
                self.assertEqual(
                    data, {"": {"": 1, "items": [{"value": 2}]}, "value": 3}
                )

    def test_flatten_with_custom_keypath_separator(self) -> None:
        d = {
            "a": 1,
            "b": 2,
            "c": {
                "d": {
                    "e": 3,
                    "f": 4,
                    "g": {
                        "h": 5,
                    },
                }
            },
        }
        b = benedict(d, keypath_separator="/")
        f = b.flatten()
        r = {
            "a": 1,
            "b": 2,
            "c_d_e": 3,
            "c_d_f": 4,
            "c_d_g_h": 5,
        }
        self.assertEqual(f, r)
        self.assertEqual(type(b), type(f))
        self.assertTrue(isinstance(f, benedict))
        self.assertEqual(b.keypath_separator, f.keypath_separator)

    def test_flatten_with_custom_separator(self) -> None:
        d = {
            "a": 1,
            "b": 2,
            "c": {
                "d": {
                    "e": 3,
                    "f": 4,
                    "g": {
                        "h": 5,
                    },
                }
            },
        }
        b = benedict(d)
        f = b.flatten(separator="|")
        r = {
            "a": 1,
            "b": 2,
            "c|d|e": 3,
            "c|d|f": 4,
            "c|d|g|h": 5,
        }
        self.assertEqual(f, r)
        self.assertFalse(b is f)

    def test_flatten_with_indexes(self) -> None:
        d = {"a": {"b": 1}, "l": [{"x": 1}, [2, {"y": 3}]], "m": [1, [2, 3]]}
        b = benedict(d)
        f = b.flatten(indexes=True)
        r = {
            "a_b": 1,
            "l[0]_x": 1,
            "l[1][0]": 2,
            "l[1][1]_y": 3,
            "m[0]": 1,
            "m[1][0]": 2,
            "m[1][1]": 3,
        }
        # flattened keys must not be parsed as keypaths with indexes
        self.assertEqual(dict(f.items()), r)
        self.assertIsInstance(f, benedict)
        self.assertEqual(b, d)

    def test_flatten_with_key_conflict(self) -> None:
        d = {
            "a": 1,
            "b": 2,
            "c_d": 4,
            "c": {
                "d": 3,
            },
        }
        b = benedict(d)
        with self.assertRaises(KeyError):
            _ = b.flatten()
        # r = {
        #     'a': 1,
        #     'b': 2,
        #     'c_d': 4,
        # }
        # self.assertEqual(f, r)
        # self.assertFalse(b is f)

    def test_fromkeys(self) -> None:
        k = [
            "a",
            "a.b",
            "a.b.c",
            "a.b.d",
            "a.b.e",
            "x",
            "x.y",
            "x.z",
        ]
        b = benedict.fromkeys(k)
        r = {
            "x": {
                "y": None,
                "z": None,
            },
            "a": {
                "b": {
                    "c": None,
                    "d": None,
                    "e": None,
                },
            },
        }
        self.assertEqual(b, r)
        self.assertEqual(type(b), benedict)

    def test_fromkeys_with_value(self) -> None:
        k = [
            "a",
            "a.b",
            "a.b.c",
            "a.b.d",
            "a.b.e",
            "x",
            "x.y",
            "x.z",
        ]
        b = benedict.fromkeys(k, True)
        r = {
            "x": {
                "y": True,
                "z": True,
            },
            "a": {
                "b": {
                    "c": True,
                    "d": True,
                    "e": True,
                },
            },
        }
        self.assertEqual(b, r)
        self.assertEqual(type(b), benedict)

    def test_from_base64(self) -> None:
        j = "eyJhIjogMSwgImIiOiAyLCAiYyI6IDN9"
        # static method
        d = benedict.from_base64(j)
        self.assertTrue(isinstance(d, benedict))
        self.assertEqual(
            d,
            {
                "a": 1,
                "b": 2,
                "c": 3,
            },
        )
        # static method with subformat
        d = benedict.from_base64(j, subformat="json")
        self.assertTrue(isinstance(d, benedict))
        self.assertEqual(
            d,
            {
                "a": 1,
                "b": 2,
                "c": 3,
            },
        )
        # constructor
        d = benedict(j, format="base64")
        self.assertTrue(isinstance(d, benedict))
        self.assertEqual(
            d,
            {
                "a": 1,
                "b": 2,
                "c": 3,
            },
        )
        # constructor with subformat
        d = benedict(j, format="base64", subformat="json")
        self.assertTrue(isinstance(d, benedict))
        self.assertEqual(
            d,
            {
                "a": 1,
                "b": 2,
                "c": 3,
            },
        )

    def test_from_csv_with_valid_data(self) -> None:
        s = """id,name,age,height,weight
1,Alice,20,62,120.6
2,Freddie,21,74,190.6
3,Bob,17,68,120.0
4,François,32,75,110.05
"""
        r = {
            "values": [
                {
                    "id": "1",
                    "name": "Alice",
                    "age": "20",
                    "height": "62",
                    "weight": "120.6",
                },
                {
                    "id": "2",
                    "name": "Freddie",
                    "age": "21",
                    "height": "74",
                    "weight": "190.6",
                },
                {
                    "id": "3",
                    "name": "Bob",
                    "age": "17",
                    "height": "68",
                    "weight": "120.0",
                },
                {
                    "id": "4",
                    "name": "François",
                    "age": "32",
                    "height": "75",
                    "weight": "110.05",
                },
            ],
        }
        # static method
        d = benedict.from_csv(s)
        self.assertTrue(isinstance(d, dict))
        self.assertEqual(d, r)
        # constructor
        d = benedict(s, format="csv")
        self.assertTrue(isinstance(d, dict))
        self.assertEqual(d, r)

    def test_from_json(self) -> None:
        j = '{"a": 1, "b": 2, "c": 3}'
        # static method
        d = benedict.from_json(j)
        self.assertTrue(isinstance(d, benedict))
        self.assertEqual(
            d,
            {
                "a": 1,
                "b": 2,
                "c": 3,
            },
        )
        # constructor
        d = benedict(j, format="json")
        self.assertTrue(isinstance(d, benedict))
        self.assertEqual(
            d,
            {
                "a": 1,
                "b": 2,
                "c": 3,
            },
        )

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
        d = benedict.from_query_string(s)
        self.assertTrue(isinstance(d, benedict))
        self.assertEqual(d, r)
        # constructor
        d = benedict(s, format="query-string")
        self.assertTrue(isinstance(d, benedict))
        self.assertEqual(d, r)

    def test_from_toml(self) -> None:
        j = """
            a = 1

            [b]
            c = 3
            d = 4
        """
        # static method
        d = benedict.from_toml(j)
        self.assertTrue(isinstance(d, benedict))
        self.assertEqual(
            d,
            {
                "a": 1,
                "b": {
                    "c": 3,
                    "d": 4,
                },
            },
        )
        # constructor
        d = benedict(j, format="toml")
        self.assertTrue(isinstance(d, benedict))
        self.assertEqual(
            d,
            {
                "a": 1,
                "b": {
                    "c": 3,
                    "d": 4,
                },
            },
        )

    def test_from_yaml_with_keypath_separator_in_keys(self) -> None:
        # fix: https://github.com/fabiocaccamo/python-benedict/issues/12
        j = """
192.168.0.1:
  test: value
  test2: value2
value:
  value_with_period: 12.34.45
"""
        with self.assertRaises(ValueError):
            # static method
            d = benedict.from_yaml(j)
            self.assertTrue(isinstance(d, dict))
            self.assertEqual(
                d,
                {
                    "a": 1,
                    "b": {
                        "c": 3,
                        "d": 4,
                    },
                },
            )
            # constructor
            d = benedict(j, format="yaml")
            self.assertTrue(isinstance(d, dict))
            self.assertEqual(
                d,
                {
                    "a": 1,
                    "b": {
                        "c": 3,
                        "d": 4,
                    },
                },
            )
        r = {
            "192.168.0.1": {
                "test": "value",
                "test2": "value2",
            },
            "value": {
                "value_with_period": "12.34.45",
            },
        }
        # static method
        d = benedict.from_yaml(j, keypath_separator=None)
        self.assertTrue(isinstance(d, dict))
        self.assertEqual(d, r)
        # constructor
        d = benedict(j, format="yaml", keypath_separator=None)
        self.assertTrue(isinstance(d, dict))
        self.assertEqual(d, r)

    def test_from_xml(self) -> None:
        j = """
<?xml version="1.0" ?>
<root>
    <a>1</a>
    <b>
        <c>3</c>
        <d>4</d>
    </b>
</root>
"""
        # static method
        d = benedict.from_xml(j)
        self.assertTrue(isinstance(d, benedict))
        self.assertEqual(
            d.get("root"),
            {
                "a": "1",
                "b": {
                    "c": "3",
                    "d": "4",
                },
            },
        )
        # constructor
        d = benedict(j, format="xml")
        self.assertTrue(isinstance(d, benedict))
        self.assertEqual(
            d.get("root"),
            {
                "a": "1",
                "b": {
                    "c": "3",
                    "d": "4",
                },
            },
        )

    def test_from_yaml(self) -> None:
        j = """
a: 1
b:
  c: 3
  d: 4
"""
        # static method
        d = benedict.from_yaml(j)
        self.assertTrue(isinstance(d, benedict))
        self.assertEqual(
            d,
            {
                "a": 1,
                "b": {
                    "c": 3,
                    "d": 4,
                },
            },
        )
        # constructor
        d = benedict(j, format="yaml")
        self.assertTrue(isinstance(d, benedict))
        self.assertEqual(
            d,
            {
                "a": 1,
                "b": {
                    "c": 3,
                    "d": 4,
                },
            },
        )

    def test_get(self) -> None:
        d = {
            "a": 1,
            "b": {
                "c": 2,
                "d": {
                    "e": 3,
                },
            },
        }
        b = benedict(d)
        self.assertEqual(b.get("a"), 1)
        self.assertEqual(b.get("b.c"), 2)
        # self.assertTrue(isinstance(b.get('b'), benedict))
        # self.assertTrue(isinstance(b.get('b.d'), benedict))
        # bb = b.get('b')
        # self.assertTrue(isinstance(bb.get('d'), benedict))

    def test_get_item(self) -> None:
        d = {
            "a": 1,
            "b": {
                "c": 2,
                "d": {
                    "e": 3,
                },
            },
        }
        b = benedict(d)
        self.assertEqual(b["a"], 1)
        self.assertEqual(b["b.c"], 2)
        # self.assertTrue(isinstance(b['b'], benedict))
        # self.assertTrue(isinstance(b['b.d'], benedict))
        # bb = b['b']
        # self.assertTrue(isinstance(bb['d'], benedict))

    def test_get_dict(self) -> None:
        d = {
            "a": {
                "x": 1,
                "y": 2,
            },
            "b": {},
        }
        b = benedict(d)
        # self.assertTrue(isinstance(b.get_dict('a'), benedict))
        self.assertEqual(b.get("a.x"), 1)

    def test_get_list(self) -> None:
        d = {
            "a": [
                {
                    "b": {
                        "c": 1,
                    }
                },
                {
                    "b": {
                        "c": 2,
                    }
                },
                {
                    "b": {
                        "c": 3,
                    }
                },
            ]
        }
        b = benedict(d)
        ls = b.get_list("a")
        # self.assertTrue(isinstance(l[0], benedict))
        # self.assertTrue(isinstance(l[1], benedict))
        # self.assertTrue(isinstance(l[2], benedict))
        # self.assertEqual(l[0].get('b.c'), 1)
        # self.assertEqual(l[1].get('b.c'), 2)
        # self.assertEqual(l[2].get('b.c'), 3)
        self.assertEqual(benedict(ls[0]).get("b.c"), 1)
        self.assertEqual(benedict(ls[1]).get("b.c"), 2)
        self.assertEqual(benedict(ls[2]).get("b.c"), 3)

    def test_get_list_item(self) -> None:
        d = {
            "a": [
                {
                    "b": {
                        "c": 1,
                    }
                },
                {
                    "b": {
                        "c": 2,
                    }
                },
                {
                    "b": {
                        "c": 3,
                    }
                },
            ]
        }
        b = benedict(d)
        i = benedict(b.get_list_item("a", index=1))
        # self.assertTrue(isinstance(i, benedict))
        self.assertEqual(i.get("b.c"), 2)

    def test_get_phonenumber(self) -> None:
        d = {
            "a": {
                "b": " (0039) 3334445566 ",
                "c": "+393334445566  ",
                "d": "+39333444556677889900",
            }
        }
        r = {
            "e164": "+393334445566",
            "international": "+39 333 444 5566",
            "national": "333 444 5566",
        }
        b = benedict(d)

        p = b.get_phonenumber("a.b")
        self.assertEqual(p, r)
        # self.assertTrue(isinstance(p, benedict))

        p = b.get_phonenumber("a.c")
        self.assertEqual(p, r)
        # self.assertTrue(isinstance(p, benedict))

        p = b.get_phonenumber("a.d")
        self.assertEqual(p, {})
        # self.assertTrue(isinstance(p, benedict))

    def test_groupby(self) -> None:
        d = {
            "cities": [
                {
                    "country_code": "IT",
                    "name": "Torino",
                },
                {
                    "country_code": "DE",
                    "name": "Berlin",
                },
                {
                    "country_code": "IT",
                    "name": "Milano",
                },
                {
                    "country_code": "FR",
                    "name": "Paris",
                },
                {
                    "country_code": "IT",
                    "name": "Venezia",
                },
                {
                    "country_code": "IT",
                    "name": "Roma",
                },
                {
                    "country_code": "FR",
                    "name": "Lyon",
                },
                {
                    "country_code": "IT",
                    "name": "Napoli",
                },
                {
                    "country_code": "DE",
                    "name": "Munich",
                },
                {
                    "country_code": "IT",
                    "name": "Palermo",
                },
            ],
        }
        bd = benedict(d)
        bd_cities = bd["cities"]
        g = bd.groupby("cities", "country_code")

        self.assertEqual(len(g), 3)
        self.assertTrue("IT" in g)
        self.assertTrue("FR" in g)
        self.assertTrue("DE" in g)

        self.assertEqual(len(g["IT"]), 6)
        self.assertTrue(bd_cities[0] in g["IT"])
        self.assertTrue(bd_cities[2] in g["IT"])
        self.assertTrue(bd_cities[4] in g["IT"])
        self.assertTrue(bd_cities[5] in g["IT"])
        self.assertTrue(bd_cities[7] in g["IT"])
        self.assertTrue(bd_cities[9] in g["IT"])

        self.assertEqual(len(g["FR"]), 2)
        self.assertTrue(bd_cities[3] in g["FR"])
        self.assertTrue(bd_cities[6] in g["FR"])

        self.assertEqual(len(g["DE"]), 2)
        self.assertTrue(bd_cities[1] in g["DE"])
        self.assertTrue(bd_cities[8] in g["DE"])

    def test_groupby_with_key_values_containing_keypath_separator(self) -> None:
        d = {
            "users": [
                {"name": "mario.rossi", "age": 23},
                {"name": "mariorossi", "age": 42},
            ],
        }
        bd = benedict(d)
        with self.assertRaises(ValueError):
            bd.groupby("users", "name")

    def test_invert(self) -> None:
        d = {
            "a": 1,
            "b": 2,
            "c": 3,
            "d": 4,
            "e": 5,
        }
        bd = benedict(d)
        i = bd.invert()
        r = {
            1: ["a"],
            2: ["b"],
            3: ["c"],
            4: ["d"],
            5: ["e"],
        }
        self.assertEqual(i, r)

    def test_invert_with_custom_keypath_separator(self) -> None:
        d = {
            "a": "1.0",
            "b": "2.0",
            "c": "3.0",
            "d": "4.0",
            "e": "5.0",
        }
        bd = benedict(d, keypath_separator="/")
        i = bd.invert()
        r = {
            "1.0": ["a"],
            "2.0": ["b"],
            "3.0": ["c"],
            "4.0": ["d"],
            "5.0": ["e"],
        }
        self.assertEqual(i, r)
        self.assertEqual(bd.keypath_separator, i.keypath_separator)

    def test_invert_multiple_values(self) -> None:
        d = {
            "a": 1,
            "b": 2,
            "c": 3,
            "d": 1,
            "e": 2,
            "f": 3,
        }
        bd = benedict(d)
        i = bd.invert()
        self.assertTrue("a" and "d" in i[1])
        self.assertTrue("b" and "e" in i[2])
        self.assertTrue("c" and "f" in i[3])

    def test_invert_flat(self) -> None:
        d = {
            "a": 1,
            "b": 2,
            "c": 3,
            "d": 4,
            "e": 5,
        }
        bd = benedict(d)
        i = bd.invert(flat=True)
        r = {
            1: "a",
            2: "b",
            3: "c",
            4: "d",
            5: "e",
        }
        self.assertEqual(i, r)

    def test_items_sorted_by_keys(self) -> None:
        d = {
            "y": 3,
            "a": 6,
            "f": 9,
            "z": 4,
            "x": 1,
        }
        bd = benedict(d)
        items = bd.items_sorted_by_keys()
        self.assertEqual(
            items,
            [
                ("a", 6),
                ("f", 9),
                ("x", 1),
                ("y", 3),
                ("z", 4),
            ],
        )

    def test_items_sorted_by_keys_reverse(self) -> None:
        d = {
            "y": 3,
            "a": 6,
            "f": 9,
            "z": 4,
            "x": 1,
        }
        bd = benedict(d)
        items = bd.items_sorted_by_keys(reverse=True)
        self.assertEqual(
            items,
            [
                ("z", 4),
                ("y", 3),
                ("x", 1),
                ("f", 9),
                ("a", 6),
            ],
        )

    def test_items_sorted_by_values(self) -> None:
        d = {
            "a": 3,
            "b": 6,
            "c": 9,
            "e": 4,
            "d": 1,
        }
        bd = benedict(d)
        items = bd.items_sorted_by_values()
        self.assertEqual(
            items,
            [
                ("d", 1),
                ("a", 3),
                ("e", 4),
                ("b", 6),
                ("c", 9),
            ],
        )

    def test_items_sorted_by_values_reverse(self) -> None:
        d = {
            "a": 3,
            "b": 6,
            "c": 9,
            "e": 4,
            "d": 1,
        }
        bd = benedict(d)
        items = bd.items_sorted_by_values(reverse=True)
        self.assertEqual(
            items,
            [
                ("c", 9),
                ("b", 6),
                ("e", 4),
                ("a", 3),
                ("d", 1),
            ],
        )

    def test_keypaths(self) -> None:
        d = {
            "x": {
                "y": True,
                "z": False,
            },
            "a": {
                "b": {
                    "c": 0,
                    "d": None,
                    "e": {},
                    "f": [1, 2, 3, 4, 5],
                },
            },
        }
        b = benedict(d)
        r = [
            "a",
            "a.b",
            "a.b.c",
            "a.b.d",
            "a.b.e",
            "a.b.f",
            "x",
            "x.y",
            "x.z",
        ]
        self.assertEqual(b.keypaths(), r)
        r = [
            "a",
            "a.b",
            "a.b.c",
            "a.b.d",
            "a.b.e",
            "a.b.f",
            "a.b.f[0]",
            "a.b.f[1]",
            "a.b.f[2]",
            "a.b.f[3]",
            "a.b.f[4]",
            "x",
            "x.y",
            "x.z",
        ]
        self.assertEqual(b.keypaths(indexes=True), r)

    def test_match_with_regex_pattern(self) -> None:
        d = {
            "results": [
                {
                    "name_1": "A",
                },
                {
                    "name_2": "B",
                },
                {
                    "name_3": "C",
                },
                {
                    "name_X": "D",
                },
            ],
        }
        b = benedict(d)
        r = re.compile(r"results\[[\d]+\].name_[\d]+")
        m = b.match(r)
        self.assertEqual(m, ["A", "B", "C"])

    def test_match_with_regex_pattern_and_custom_keypath_separator(self) -> None:
        d = {
            "results": [
                {
                    "name_1": "A",
                },
                {
                    "name_2": "B",
                },
                {
                    "name_3": "C",
                },
                {
                    "name_X": "D",
                },
            ],
        }
        b = benedict(d, keypath_separator="/")
        r = re.compile(r"results\[[\d]+\]/name_[\d]+")
        m = b.match(r)
        self.assertEqual(m, ["A", "B", "C"])

    def test_match_with_string_pattern(self) -> None:
        d = {
            "results": [
                {
                    "name": "A",
                    "props": [1, 2, 3],
                },
                {
                    "name": "B",
                    "props": [4, 5, 6],
                },
                {
                    "name": "C",
                    "props": [7, 8, 9],
                },
            ],
        }
        b = benedict(d)
        m = b.match("results[*].name")
        self.assertEqual(m, ["A", "B", "C"])
        m = b.match("results[*].props[0]")
        self.assertEqual(m, [1, 4, 7])
        m = b.match("results[*].props[1]")
        self.assertEqual(m, [2, 5, 8])
        m = b.match("results[*].props[2]")
        self.assertEqual(m, [3, 6, 9])

    def test_match_with_string_pattern_and_custom_keypath_separator(self) -> None:
        d = {
            "results": [
                {
                    "name": "A",
                    "props": [1, 2, 3],
                },
                {
                    "name": "B",
                    "props": [4, 5, 6],
                },
                {
                    "name": "C",
                    "props": [7, 8, 9],
                },
            ],
        }
        b = benedict(d, keypath_separator="/")
        m = b.match("results[*]/name")
        self.assertEqual(m, ["A", "B", "C"])
        m = b.match("results[*]/props[2]")
        self.assertEqual(m, [3, 6, 9])

    def test_merge_with_single_dict(self) -> None:
        d = {
            "a": 1,
            "b": 1,
        }
        a = {
            "b": 2,
            "c": 3,
        }
        d = benedict(d)
        d.merge(a)
        r = {
            "a": 1,
            "b": 2,
            "c": 3,
        }
        self.assertEqual(d, r)

    def test_merge_with_multiple_dicts(self) -> None:
        d = {
            "a": 1,
            "b": 1,
        }
        a = {
            "b": 2,
            "c": 3,
            "d": 3,
        }
        b = {
            "d": 5,
            "e": 5,
        }
        c = {
            "d": 4,
            "f": 6,
        }
        d = benedict(d)
        d.merge(a, b, c)
        r = {
            "a": 1,
            "b": 2,
            "c": 3,
            "d": 4,
            "e": 5,
            "f": 6,
        }
        self.assertEqual(d, r)

    def test_merge(self) -> None:
        d = {
            "a": 1,
            "b": {
                "c": {
                    "x": 2,
                    "y": 3,
                },
                "d": {
                    "x": 4,
                    "y": 5,
                },
                "e": {
                    "x": 6,
                    "y": 7,
                },
            },
        }
        a = {
            "a": 0,
            "b": {
                "c": 1,
                "d": {
                    "y": 1,
                    "z": 2,
                },
                "e": {
                    "f": {
                        "x": 2,
                        "y": 3,
                    },
                    "g": {
                        "x": 4,
                        "y": 5,
                    },
                },
            },
        }
        d = benedict(d)
        d.merge(a)
        r = {
            "a": 0,
            "b": {
                "c": 1,
                "d": {
                    "x": 4,
                    "y": 1,
                    "z": 2,
                },
                "e": {
                    "f": {
                        "x": 2,
                        "y": 3,
                    },
                    "g": {
                        "x": 4,
                        "y": 5,
                    },
                    "x": 6,
                    "y": 7,
                },
            },
        }
        self.assertEqual(d, r)

    def test_move(self) -> None:
        d = {
            "a": {
                "x": 1,
                "y": 1,
            },
            "b": {
                "x": 2,
                "y": 2,
            },
            "c": {
                "x": 3,
                "y": 3,
            },
        }
        b = benedict(d)
        b.move("a", "c.z")
        r = {
            "b": {
                "x": 2,
                "y": 2,
            },
            "c": {
                "x": 3,
                "y": 3,
                "z": {
                    "x": 1,
                    "y": 1,
                },
            },
        }
        self.assertEqual(b, r)

    def test_move_overwrites_existing_list_item(self) -> None:
        cases = (
            ("steps[0]", "steps[1]", ["extract", "load"]),
            ("steps[0]", "steps[2]", ["transform", "extract"]),
            ("steps[2]", "steps[0]", ["load", "transform"]),
            ("steps[-3]", "steps[-1]", ["transform", "extract"]),
            (["steps", 0], ["steps", 1], ["extract", "load"]),
            ("steps[0]", "steps[-3]", ["extract", "transform", "load"]),
        )
        for source, destination, expected in cases:
            with self.subTest(source=source, destination=destination):
                b = benedict({"steps": ["extract", "transform", "load"]})
                b.move(source, destination)
                self.assertEqual(b["steps"], expected)

    def test_move_into_another_list_items_child(self) -> None:
        cases: tuple[tuple[str | list[str | int], str | list[str | int], bool], ...] = (
            ("a[0]", "a[1].child", True),
            ("a[-2]", "a[-1].child", True),
            (["a", 0], ["a", 1, "child"], True),
            ("a[0]", "a[1].child", False),
        )
        for source, destination, overwrite in cases:
            with self.subTest(
                source=source, destination=destination, overwrite=overwrite
            ):
                b = benedict({"a": [{"x": 1}, {"x": 2}]})
                b.move(source, destination, overwrite=overwrite)
                self.assertEqual(b, {"a": [{"x": 2, "child": {"x": 1}}]})

    def test_move_into_existing_child_of_another_list_item(self) -> None:
        b = benedict({"a": [{"x": 1}, {"x": 2, "child": "old"}]})
        with self.assertRaises(KeyError):
            b.move("a[0]", "a[1].child", overwrite=False)
        self.assertEqual(b, {"a": [{"x": 1}, {"x": 2, "child": "old"}]})
        b.move("a[0]", "a[1].child")
        self.assertEqual(b, {"a": [{"x": 2, "child": {"x": 1}}]})

    def test_move_into_earlier_list_items_nested_child(self) -> None:
        b = benedict({"a": [{"x": 1}, {"x": 2}]})
        b.move("a[-1]", "a[-2].nested.child")
        self.assertEqual(b, {"a": [{"x": 1, "nested": {"child": {"x": 2}}}]})

    def test_move_into_nested_list_item_with_custom_separator(self) -> None:
        b = benedict({"outer": {"a": [{"x": 1}, {"x": 2}]}}, keypath_separator="/")
        b.move("outer/a[0]", "outer/a[1]/child")
        self.assertEqual(b, {"outer": {"a": [{"x": 2, "child": {"x": 1}}]}})

    def test_move_into_missing_nested_list_item(self) -> None:
        b = benedict({"a": [{"x": 1}, {"x": 2}]})
        b.move("a[0]", "a[2].child")
        self.assertEqual(b, {"a": [{"x": 2}, None, {"child": {"x": 1}}]})

    def test_move_into_own_child_keeps_pop_then_write_behavior(self) -> None:
        b = benedict({"a": [{"x": 1}]})
        b.move("a[0]", "a[0].child")
        self.assertEqual(b, {"a": [{"child": {"x": 1}}]})

    def test_move_list_item_with_overwrite_disabled(self) -> None:
        b = benedict({"steps": ["extract", "transform", "load"]})
        with self.assertRaises(KeyError):
            b.move("steps[0]", "steps[1]", overwrite=False)
        self.assertEqual(b["steps"], ["extract", "transform", "load"])

    def test_move_missing_destination_list_item(self) -> None:
        b = benedict({"steps": ["extract", "transform", "load"]})
        b.move("steps[0]", "steps[3]")
        self.assertEqual(b["steps"], ["transform", "load", None, "extract"])

    def test_move_missing_source_list_item(self) -> None:
        b = benedict({"steps": ["extract", "transform", "load"]})
        with self.assertRaises(KeyError):
            b.move("steps[10]", "steps[1]")
        self.assertEqual(b["steps"], ["extract", "transform", "load"])

    def test_move_nested_list_with_custom_separator(self) -> None:
        b = benedict(
            {"plan": {"steps": ["extract", "transform", "load"]}},
            keypath_separator="/",
        )
        b.move("plan/steps[0]", ["plan", "steps", 2])
        self.assertEqual(b["plan/steps"], ["transform", "extract"])

    def test_move_literal_indexed_key(self) -> None:
        b = benedict({"steps[0]": "literal", "steps": ["extract", "transform"]})
        b.move("steps[0]", "steps[1]")
        self.assertEqual(b, {"steps": ["extract", "literal"]})

    def test_move_between_separate_lists(self) -> None:
        b = benedict({"source": ["extract", "transform"], "target": ["load"]})
        b.move("source[0]", "target[0]")
        self.assertEqual(b, {"source": ["transform"], "target": ["extract"]})

    def test_nest(self) -> None:
        d = {
            "values": [
                {"id": 1, "parent_id": None, "name": "John"},
                {"id": 2, "parent_id": 1, "name": "Frank"},
                {"id": 3, "parent_id": 2, "name": "Tony"},
                {"id": 4, "parent_id": 3, "name": "Jimmy"},
                {"id": 5, "parent_id": 1, "name": "Sam"},
                {"id": 6, "parent_id": 3, "name": "Charles"},
                {"id": 7, "parent_id": 2, "name": "Bob"},
                {"id": 8, "parent_id": 3, "name": "Paul"},
                {"id": 9, "parent_id": None, "name": "Michael"},
            ],
        }
        bd = benedict(d)
        n = bd.nest("values")
        r = [
            {
                "id": 1,
                "parent_id": None,
                "name": "John",
                "children": [
                    {
                        "id": 2,
                        "parent_id": 1,
                        "name": "Frank",
                        "children": [
                            {
                                "id": 3,
                                "parent_id": 2,
                                "name": "Tony",
                                "children": [
                                    {
                                        "id": 4,
                                        "parent_id": 3,
                                        "name": "Jimmy",
                                        "children": [],
                                    },
                                    {
                                        "id": 6,
                                        "parent_id": 3,
                                        "name": "Charles",
                                        "children": [],
                                    },
                                    {
                                        "id": 8,
                                        "parent_id": 3,
                                        "name": "Paul",
                                        "children": [],
                                    },
                                ],
                            },
                            {
                                "id": 7,
                                "parent_id": 2,
                                "name": "Bob",
                                "children": [],
                            },
                        ],
                    },
                    {
                        "id": 5,
                        "parent_id": 1,
                        "name": "Sam",
                        "children": [],
                    },
                ],
            },
            {
                "id": 9,
                "parent_id": None,
                "name": "Michael",
                "children": [],
            },
        ]
        self.assertEqual(n, r)

    def test_nest_with_custom_keys(self) -> None:
        d = {
            "values": [
                {"ID": 1, "PARENT": None, "name": "John"},
                {"ID": 2, "PARENT": 1, "name": "Frank"},
                {"ID": 3, "PARENT": 2, "name": "Tony"},
                {"ID": 4, "PARENT": 3, "name": "Jimmy"},
                {"ID": 5, "PARENT": 1, "name": "Sam"},
                {"ID": 6, "PARENT": 3, "name": "Charles"},
                {"ID": 7, "PARENT": 2, "name": "Bob"},
                {"ID": 8, "PARENT": 3, "name": "Paul"},
                {"ID": 9, "PARENT": None, "name": "Michael"},
            ],
        }
        bd = benedict(d)
        n = bd.nest("values", "ID", "PARENT", "CHILDREN")
        r = [
            {
                "ID": 1,
                "PARENT": None,
                "name": "John",
                "CHILDREN": [
                    {
                        "ID": 2,
                        "PARENT": 1,
                        "name": "Frank",
                        "CHILDREN": [
                            {
                                "ID": 3,
                                "PARENT": 2,
                                "name": "Tony",
                                "CHILDREN": [
                                    {
                                        "ID": 4,
                                        "PARENT": 3,
                                        "name": "Jimmy",
                                        "CHILDREN": [],
                                    },
                                    {
                                        "ID": 6,
                                        "PARENT": 3,
                                        "name": "Charles",
                                        "CHILDREN": [],
                                    },
                                    {
                                        "ID": 8,
                                        "PARENT": 3,
                                        "name": "Paul",
                                        "CHILDREN": [],
                                    },
                                ],
                            },
                            {
                                "ID": 7,
                                "PARENT": 2,
                                "name": "Bob",
                                "CHILDREN": [],
                            },
                        ],
                    },
                    {
                        "ID": 5,
                        "PARENT": 1,
                        "name": "Sam",
                        "CHILDREN": [],
                    },
                ],
            },
            {
                "ID": 9,
                "PARENT": None,
                "name": "Michael",
                "CHILDREN": [],
            },
        ]
        self.assertEqual(n, r)

    def test_pop(self) -> None:
        d = {
            "a": 1,
            "b": {
                "c": 2,
                "d": {
                    "e": 3,
                },
            },
        }
        b = benedict(d)
        self.assertEqual(b.pop("a"), 1)
        self.assertEqual(b.pop("b.c"), 2)
        # self.assertTrue(isinstance(b.pop('b.d'), benedict))

    def test_remove_with_key(self) -> None:
        d = {
            "a": 1,
            "b": 2,
            "c": "4",
        }
        b = benedict(d)
        b.remove("c")
        r = {
            "a": 1,
            "b": 2,
        }
        self.assertEqual(b, r)

    def test_remove_with_keys_list(self) -> None:
        d = {
            "a": 1,
            "b": 2,
            "c": "4",
            "e": "5",
            "f": 6,
            "g": 7,
        }
        b = benedict(d)
        b.remove(["c", "e", "f", "g", "x", "y", "z"])
        r = {
            "a": 1,
            "b": 2,
        }
        self.assertEqual(b, r)

    def test_remove_with_keys_args(self) -> None:
        d = {
            "a": 1,
            "b": 2,
            "c": "4",
            "e": "5",
            "f": 6,
            "g": 7,
        }
        b = benedict(d)
        b.remove("c", "e", "f", "g", "x", "y", "z")
        r = {
            "a": 1,
            "b": 2,
        }
        self.assertEqual(b, r)

    def test_remove_with_keypath(self) -> None:
        d = {
            "a": {
                "x": 1,
                "y": 1,
            },
            "b": {
                "x": 2,
                "y": 2,
            },
            "c": {
                "x": 3,
                "y": 3,
            },
            "d": {
                "x": 4,
                "y": 4,
            },
        }
        b = benedict(d)
        b.remove(["a.x", "b.y", "c.x", "c.y", "d"])
        r = {
            "a": {"y": 1},
            "b": {"x": 2},
            "c": {},
        }
        self.assertEqual(b, r)

    def test_remove_deep(self) -> None:
        d = {
            "a": 1,
            "password": "topsecret",
            "user": {
                "name": "Alice",
                "password": "secret",
                "address": {
                    "city": "Rome",
                    "password": "nested",
                },
            },
        }
        b = benedict(d)
        b.remove("password", deep=True)
        r = {
            "a": 1,
            "user": {
                "name": "Alice",
                "address": {
                    "city": "Rome",
                },
            },
        }
        self.assertEqual(b, r)

    def test_remove_deep_with_keypath(self) -> None:
        # When deep=True, the keypath is resolved only at the top-level benedict.
        # In nested plain dicts the key is matched literally, so a dotted keypath
        # string like "user.password" is NOT further resolved inside nested dicts.
        d = {
            "user": {
                "name": "Alice",
                "password": "secret",
            },
            "other": {
                "password": "other_secret",
            },
        }
        b = benedict(d)
        # "user.password" is resolved at top level via keypath → removes user["password"];
        # literal "user.password" is not found in any nested dict → no other change.
        b.remove("user.password", deep=True)
        r = {
            "user": {
                "name": "Alice",
            },
            "other": {
                "password": "other_secret",
            },
        }
        self.assertEqual(b, r)

    def test_rename(self) -> None:
        d = {
            "a": {
                "x": 1,
                "y": 1,
            },
            "b": {
                "x": 2,
                "y": 2,
            },
        }
        b = benedict(d)
        b.rename("a.x", "a.xx")
        b.rename("a.y", "a.yy")
        b.rename("a", "aa")
        r = {
            "aa": {
                "xx": 1,
                "yy": 1,
            },
            "b": {
                "x": 2,
                "y": 2,
            },
        }
        self.assertEqual(b, r)
        with self.assertRaises(KeyError):
            b.rename("aa", "b")

    def test_rename_deep(self) -> None:
        d = {
            "fname": "Alice",
            "contact": {
                "fname": "Bob",
                "city": "Rome",
                "detail": {
                    "fname": "Charlie",
                },
            },
        }
        b = benedict(d)
        b.rename("fname", "first_name", deep=True)
        r = {
            "first_name": "Alice",
            "contact": {
                "first_name": "Bob",
                "city": "Rome",
                "detail": {
                    "first_name": "Charlie",
                },
            },
        }
        self.assertEqual(b, r)

    def test_rename_deep_with_keypath(self) -> None:
        # When deep=True, the keypath is resolved only at the top-level benedict.
        # In nested plain dicts the key is matched literally, so a dotted keypath
        # string like "a.x" is NOT further resolved inside nested dicts.
        d = {
            "a": {
                "x": 1,
                "y": 2,
            },
            "b": {
                "x": 3,
            },
        }
        b = benedict(d)
        # "a.x" is resolved at top level via keypath → renames a["x"] to a["xx"];
        # literal "a.x" is not found in any nested dict → no other change.
        b.rename("a.x", "a.xx", deep=True)
        r = {
            "a": {
                "xx": 1,
                "y": 2,
            },
            "b": {
                "x": 3,
            },
        }
        self.assertEqual(b, r)

    def test_search(self) -> None:
        d: dict[str, Any] = {
            "a": "Hello world",
            "b": "Hello world!",
            "c": {
                "d": True,
                "e": " hello world ",
                "f": {
                    "g": "HELLO",
                    "h": 12345,
                    "hello": True,
                },
            },
            "Hello world": "Hello World",
        }
        b = benedict(d)

        results = b.search(
            "Hello", in_keys=False, in_values=False, exact=True, case_sensitive=True
        )
        self.assertEqual(len(results), 0)
        self.assertEqual(results, [])

        results = b.search(
            "Hello", in_keys=False, in_values=True, exact=True, case_sensitive=True
        )
        self.assertEqual(len(results), 0)
        self.assertEqual(results, [])

        results = b.search(
            "Hello", in_keys=False, in_values=True, exact=True, case_sensitive=False
        )
        self.assertEqual(len(results), 1)
        self.assertTrue(
            (
                d["c"]["f"],
                "g",
                d["c"]["f"]["g"],
            )
            in results
        )

        results = b.search(
            "hello", in_keys=True, in_values=True, exact=False, case_sensitive=False
        )
        self.assertEqual(len(results), 6)
        self.assertTrue(
            (
                d,
                "a",
                d["a"],
            )
            in results
        )
        self.assertTrue(
            (
                d,
                "b",
                d["b"],
            )
            in results
        )
        self.assertTrue(
            (
                d["c"],
                "e",
                d["c"]["e"],
            )
            in results
        )
        self.assertTrue(
            (
                d["c"]["f"],
                "g",
                d["c"]["f"]["g"],
            )
            in results
        )
        self.assertTrue(
            (
                d["c"]["f"],
                "hello",
                d["c"]["f"]["hello"],
            )
            in results
        )
        self.assertTrue(
            (
                d,
                "Hello world",
                d["Hello world"],
            )
            in results
        )

        results = b.search(
            "hello", in_keys=True, in_values=False, exact=False, case_sensitive=False
        )
        self.assertEqual(len(results), 2)
        self.assertTrue(
            (
                d["c"]["f"],
                "hello",
                d["c"]["f"]["hello"],
            )
            in results
        )
        self.assertTrue(
            (
                d,
                "Hello world",
                d["Hello world"],
            )
            in results
        )

    # def test_setdefault(self):
    #     d = {
    #         'a': 1,
    #         'b': {
    #             'c': 2,
    #             'd': {
    #                 'e': 3,
    #             }
    #         }
    #     }
    #     b = benedict(d)
    #     self.assertTrue(isinstance(b.setdefault('b', 1), benedict))
    #     self.assertTrue(isinstance(b.setdefault('b.d', 1), benedict))

    def test_standardize(self) -> None:
        d = {
            "CamelCase": 1,
            "CamelCamelCase": 1,
            "Camel2Camel2Case": 1,
            "getHTTPResponseCode": 1,
            "get2HTTPResponseCode": 1,
            "HTTPResponseCode": 1,
            "HTTPResponseCodeXYZ": 1,
            " LocationCoordinates ": {
                "Lat. ": 0.0,
                "Lng. ": 0.0,
            },
        }
        b = benedict(d, keypath_separator=None)
        b.standardize()
        b.keypath_separator = "."
        r = {
            "camel_case": 1,
            "camel_camel_case": 1,
            "camel2_camel2_case": 1,
            "get_http_response_code": 1,
            "get2_http_response_code": 1,
            "http_response_code": 1,
            "http_response_code_xyz": 1,
            "location_coordinates": {
                "lat": 0.0,
                "lng": 0.0,
            },
        }
        self.assertEqual(b, r)
        self.assertEqual(b["location_coordinates.lat"], 0.0)
        self.assertEqual(b["location_coordinates.lng"], 0.0)

    def test_subset(self) -> None:
        d = {
            "a": 1,
            "b": 2,
            "c": "4",
            "e": "5",
            "f": 6,
            "g": 7,
        }
        b = benedict(d)
        f = b.subset(["c", "f", "x"])
        r = {
            "c": "4",
            "f": 6,
            "x": None,
        }
        self.assertEqual(f, r)
        self.assertFalse(f is b)
        self.assertEqual(type(b), type(f))
        self.assertTrue(isinstance(f, benedict))

    def test_subset_with_custom_keypath_separator(self) -> None:
        d = {
            "a.x": 1,
            "b.x": 2,
            "c.x": "4",
            "e.x": "5",
            "f.x": 6,
            "g.x": 7,
        }
        b = benedict(d, keypath_separator="/")
        f = b.subset(["c.x", "f.x", "x.x"])
        r = {
            "c.x": "4",
            "f.x": 6,
            "x.x": None,
        }
        self.assertEqual(f, r)
        self.assertFalse(f is b)
        self.assertEqual(type(b), type(f))
        self.assertTrue(isinstance(f, benedict))
        self.assertEqual(b.keypath_separator, f.keypath_separator)

    def test_subset_with_keys_args(self) -> None:
        d = {
            "a": 1,
            "b": 2,
            "c": "4",
            "e": "5",
            "f": 6,
            "g": 7,
        }
        b = benedict(d)
        f = b.subset("c", "f", "x")
        r = {
            "c": "4",
            "f": 6,
            "x": None,
        }
        self.assertEqual(f, r)
        self.assertFalse(f is b)

    def test_subset_with_keypath(self) -> None:
        d = {
            "x": {
                "a": 1,
                "aa": 1,
            },
            "y": {
                "b": 2,
                "bb": 2,
            },
            "z": {
                "c": 3,
                "cc": 3,
            },
        }
        b = benedict(d)
        f = b.subset(["x", "y"])
        r = {
            "x": {
                "a": 1,
                "aa": 1,
            },
            "y": {
                "b": 2,
                "bb": 2,
            },
        }
        self.assertEqual(f, r)
        self.assertFalse(f is b)
        self.assertTrue(isinstance(f, benedict))
        self.assertEqual(f.get("x.a"), 1)
        self.assertEqual(f.get("x.aa"), 1)
        self.assertEqual(f.get("y.b"), 2)
        self.assertEqual(f.get("y.bb"), 2)
        # test with keypath
        f = b.subset(["x.a", "y.b"])
        r = {
            "x": {
                "a": 1,
            },
            "y": {
                "b": 2,
            },
        }
        self.assertEqual(f, r)
        self.assertFalse(f is b)
        self.assertTrue(isinstance(f, benedict))
        self.assertEqual(f.get("x.a"), 1)
        self.assertEqual(f.get("y.b"), 2)

    def test_swap(self) -> None:
        d = {
            "a": 1,
            "b": 2,
            "c": 3,
        }
        b = benedict(d)
        b.swap("a", "b")
        r = {
            "a": 2,
            "b": 1,
            "c": 3,
        }
        self.assertEqual(b, r)

    def test_swap_with_invalid_key(self) -> None:
        d = {
            "a": 1,
            "b": 2,
            "c": 3,
        }
        b = benedict(d)
        with self.assertRaises(KeyError):
            b.swap("a", "d")

    def test_swap_with_keypath(self) -> None:
        d = {
            "a": {
                "x": 1,
                "y": 1,
            },
            "b": {
                "x": 2,
                "y": 2,
            },
            "c": {
                "x": 3,
                "y": 3,
            },
        }
        b = benedict(d)
        b.swap("a.y", "b.y")
        b.swap("b.x", "c.x")
        r = {
            "a": {
                "x": 1,
                "y": 2,
            },
            "b": {
                "x": 3,
                "y": 1,
            },
            "c": {
                "x": 2,
                "y": 3,
            },
        }
        self.assertEqual(b, r)

        b.swap("a", "c")
        r = {
            "a": {
                "x": 2,
                "y": 3,
            },
            "b": {
                "x": 3,
                "y": 1,
            },
            "c": {
                "x": 1,
                "y": 2,
            },
        }
        self.assertEqual(b, r)

    def test_traverse(self) -> None:
        d = {
            "a": {
                "x": 2,
                "y": 3,
                "z": {
                    "ok": 5,
                },
            },
            "b": {
                "x": 7,
                "y": 11,
                "z": {
                    "ok": 13,
                },
            },
            "c": {
                "x": 17,
                "y": 19,
                "z": {
                    "ok": 23,
                },
            },
        }
        b = benedict(d)

        def f(parent: Any, key: Any, value: Any) -> None:
            if not isinstance(value, dict):
                parent[key] = value + 1

        b.traverse(f)
        r = {
            "a": {
                "x": 3,
                "y": 4,
                "z": {
                    "ok": 6,
                },
            },
            "b": {
                "x": 8,
                "y": 12,
                "z": {
                    "ok": 14,
                },
            },
            "c": {
                "x": 18,
                "y": 20,
                "z": {
                    "ok": 24,
                },
            },
        }
        self.assertEqual(b, r)

    def test_unflatten(self) -> None:
        d = {
            "device_os": "Windows",
            "device_lang": "en-US",
            "device_code": 43,
            "browser_name": "Chrome",
            "browser_layout": "Webkit",
        }
        b = benedict(d)
        u = b.unflatten()
        r = {
            "device": {
                "os": "Windows",
                "lang": "en-US",
                "code": 43,
            },
            "browser": {
                "name": "Chrome",
                "layout": "Webkit",
            },
        }
        self.assertEqual(u, r)
        self.assertEqual(u.flatten(), b)
        self.assertEqual(type(b), type(u))
        self.assertTrue(isinstance(u, benedict))

    def test_update_with_keywords(self) -> None:
        d = {"a": 1}
        b = benedict(d)
        b.update(b=2)
        b.update({"c": 3}, d={"e": 4})
        b.update()
        self.assertEqual(d, {"a": 1, "b": 2, "c": 3, "d": {"e": 4}})
        self.assertEqual(b["d.e"], 4)
        with self.assertRaises(ValueError):
            b.update(**{"x.y": 5})

    def test_unique(self) -> None:
        d = {
            "a": {
                "x": 1,
                "y": 1,
            },
            "b": {
                "x": 2,
                "y": 2,
            },
            "c": {
                "x": 1,
                "y": 1,
            },
            "d": {
                "x": 1,
            },
            "e": {
                "x": 1,
                "y": 1,
                "z": 1,
            },
            "f": {
                "x": 2,
                "y": 2,
            },
        }
        b = benedict(d)
        b.unique()
        rv = [
            {
                "x": 1,
                "y": 1,
            },
            {
                "x": 2,
                "y": 2,
            },
            {
                "x": 1,
            },
            {
                "x": 1,
                "y": 1,
                "z": 1,
            },
        ]
        self.assertEqual(len(b.keys()), len(rv))
        self.assertTrue(all(value in rv for value in b.values()))
