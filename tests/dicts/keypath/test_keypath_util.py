import unittest

from benedict.dicts.keypath import keypath_util


class keypath_util_test_case(unittest.TestCase):
    """
    This class describes a keypath utility test case.
    """

    def test_split_key_indexes_with_valid_indexes(self) -> None:
        f = keypath_util._split_key_indexes
        self.assertEqual(f("item[0]"), ["item", 0])
        self.assertEqual(f("item[1]"), ["item", 1])
        self.assertEqual(f("item[-1]"), ["item", -1])
        self.assertEqual(f("item[10]"), ["item", 10])
        self.assertEqual(f("item[0][0]"), ["item", 0, 0])
        self.assertEqual(f("item[0][1]"), ["item", 0, 1])
        self.assertEqual(f("item[1][1]"), ["item", 1, 1])
        self.assertEqual(f("item[-1][-1]"), ["item", -1, -1])
        self.assertEqual(f("item[10][10]"), ["item", 10, 10])
        self.assertEqual(f("item['0']['-1']"), ["item", 0, -1])
        self.assertEqual(f("item['0']['-1']"), ["item", 0, -1])
        self.assertEqual(f('item["0"]["-1"]'), ["item", 0, -1])
        self.assertEqual(f('item["0"]["-1"]'), ["item", 0, -1])

    def test_split_key_indexes_with_invalid_indexes(self) -> None:
        f = keypath_util._split_key_indexes
        self.assertEqual(f("item[]"), ["item[]"])
        self.assertEqual(f("item[*]"), ["item[*]"])
        self.assertEqual(f("item[0:2]"), ["item[0:2]"])
        self.assertEqual(f("item[:1]"), ["item[:1]"])
        self.assertEqual(f("item[::1]"), ["item[::1]"])
        self.assertEqual(f("item[--1]"), ["item[--1]"])
        self.assertEqual(f("item[-1]1"), ["item[-1]1"])
        self.assertEqual(f("item[-1]1]"), ["item[-1]1]"])
        self.assertEqual(f("item[-1]]"), ["item[-1]]"])
        self.assertEqual(f("item[[-1]]"), ["item[[-1]]"])
        self.assertEqual(f("item[0:2][0:2]"), ["item[0:2][0:2]"])
        self.assertEqual(f("item[:1][:1]"), ["item[:1][:1]"])
        self.assertEqual(f("item[::1][::1]"), ["item[::1][::1]"])
        self.assertEqual(f("item[--1][--1]"), ["item[--1][--1]"])
        self.assertEqual(f("item[-1]1[-1]1"), ["item[-1]1[-1]1"])
        self.assertEqual(f("item[-1]1][-1]1]"), ["item[-1]1][-1]1]"])
        self.assertEqual(f("item[-1]][-1]]"), ["item[-1]][-1]]"])
        self.assertEqual(f("item[[-1]][[-1]]"), ["item[[-1]][[-1]]"])

    def test_split_key_indexes_with_many_indexes(self) -> None:
        # each index used to re-scan the whole key (quadratic time),
        # 50_000 indexes took minutes, now they are parsed in linear time
        f = keypath_util._split_key_indexes
        count = 50_000
        self.assertEqual(f("item" + "[0]" * count), ["item"] + [0] * count)

    def test_split_key_indexes_with_newline_before_index(self) -> None:
        f = keypath_util._split_key_indexes
        self.assertEqual(f("item[1]\n[0]"), ["item[1]\n", 0])
