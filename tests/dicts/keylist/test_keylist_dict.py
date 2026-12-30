import unittest

from benedict.dicts.keylist import KeylistDict


class keylist_dict_test_case(unittest.TestCase):
    """
    This class describes a KeylistDict test case.
    """

    def test_contains(self) -> None:
        d = KeylistDict()
        d["a"] = {}
        d["a"]["b"] = True
        self.assertTrue(["a", "b"] in d)
        self.assertFalse(["a", "b", "c"] in d)

    def test_delitem(self) -> None:
        d = KeylistDict()
        d["a"] = {}
        d["a"]["b"] = {}
        d["a"]["b"]["c"] = True
        self.assertEqual(d.get(["a", "b", "c"]), True)
        del d[["a", "b", "c"]]
        self.assertFalse(["a", "b", "c"] in d)
        self.assertTrue(["a", "b"] in d)

    def test_get(self) -> None:
        d = KeylistDict()
        d["a"] = {}
        d["a"]["b"] = True
        self.assertEqual(d.get(["a", "b"]), True)
        self.assertEqual(d.get(["a", "b"]), True)

    def test_getitem(self) -> None:
        d = KeylistDict()
        d["a"] = {}
        d["a"]["b"] = True
        self.assertEqual(d[["a", "b"]], True)
        self.assertEqual(d[["a", "b"]], True)

    def test_pop(self) -> None:
        d = KeylistDict()
        d["a"] = {}
        d["a"]["b"] = {}
        d["a"]["b"]["c"] = True
        self.assertEqual(d.get(["a", "b", "c"]), True)
        d.pop(["a", "b", "c"])
        self.assertFalse(["a", "b", "c"] in d)
        self.assertTrue(["a", "b"] in d)

    def test_set(self) -> None:
        # TODO
        pass

    def test_setdefault(self) -> None:
        # TODO
        pass

    def test_setitem(self) -> None:
        # TODO
        pass

    def test_getitem_through_list_does_not_cast_other_list_items(self) -> None:
        from benedict import benedict

        d = benedict({"a": [{"b": 1}, {"b": 2}]}, check_keys=False)
        self.assertEqual(d["a[0].b"], 1)
        self.assertIs(type(d.dict()["a"][1]), dict)
