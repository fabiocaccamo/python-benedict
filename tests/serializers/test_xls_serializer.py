import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from openpyxl import Workbook

from benedict.serializers import XLSSerializer


class xls_serializer_test_case(unittest.TestCase):
    """
    This class describes a xls serializer test case.
    """

    def test_decode_empty_worksheet(self) -> None:
        with TemporaryDirectory() as directory:
            path = Path(directory) / "empty.xlsx"
            Workbook().save(path)
            self.assertEqual(XLSSerializer().decode(str(path)), [])

    def test_decode_xls(self) -> None:
        # TODO
        pass

    def test_encode_xls(self) -> None:
        # TODO
        pass
