"""Check what a reviewer can actually see, using original in-memory examples."""
import asyncio
import io
from pathlib import Path
import unittest
import zipfile

import ezdxf
import numpy as np
from openpyxl import Workbook
from PIL import Image

import eng_tools


def drawing(label, crop=None):
    doc = ezdxf.new('R2010')
    sheet = doc.modelspace()
    sheet.add_lwpolyline([(0, 0), (240, 0), (240, 125), (0, 125)], close=True)
    sheet.add_circle((30, 34), 12)
    sheet.add_line((70, 70), (215, 70))
    sheet.add_text(label, dxfattribs={'height': 12, 'insert': (81, 80)})
    sheet.add_mtext('Checked in mm', dxfattribs={'char_height': 5, 'insert': (80, 50)})
    text = io.StringIO()
    doc.write(text)
    png, _, _ = eng_tools._render_bytes(
        text.getvalue().encode(doc.output_encoding), '.dxf', dpi=110, crop=crop
    )
    return np.asarray(Image.open(io.BytesIO(png)).convert('RGB'))


def delivery(revision):
    book = Workbook()
    tab = book.active
    tab.title = 'Schedule'
    tab.append(['Code', 'Nominal', 'Upper limit', 'Revision'])
    tab.append(['P', 23.0, '=B2+0.2', revision])
    sheet = io.BytesIO()
    book.save(sheet)
    book.close()
    data = io.BytesIO()
    with zipfile.ZipFile(data, 'w', zipfile.ZIP_DEFLATED) as pack:
        pack.writestr('tables/supplier.xlsx', sheet.getvalue())
    return data.getvalue()


class ReadOnly:
    workdir = "/app"

    def __init__(self, archive):
        self.archive = archive

    async def read_file(self, path):
        if Path(path) != Path('/app/packet.zip'):
            raise FileNotFoundError(path)
        return self.archive


class TestReadback(unittest.TestCase):
    def test_same_geometry_different_part_number(self):
        # Matching character counts catch the empty label frames on fontless Linux.
        for crop in (None, [0.25, 0.15, 0.8, 0.43]):
            with self.subTest(crop=crop):
                ref = drawing('PART 580', crop)
                np.testing.assert_array_equal(ref, drawing('PART 580', crop))
                other = drawing('PART 530', crop)
                self.assertEqual(ref.shape, other.shape)
                self.assertGreater(np.count_nonzero(np.any(ref != other, axis=-1)), 25)

    def test_read_the_revision_inside_the_archive(self):
        def project(data, member='tables/supplier.xlsx'):
            return asyncio.run(eng_tools.verify_deliverables(
                ReadOnly(data), ['/app/packet.zip'], member=member,
                sheet='Schedule', rows=[2], columns=['B', 'C', 'D', 'E'],
            ))
        old = delivery('A')
        new = delivery('B')
        self.assertIn("D2 kind=literal value='A'", project(old))
        saved = project(new)
        self.assertIn("D2 kind=literal value='B'", saved)
        self.assertIn("C2 kind=formula formula='=B2+0.2'", saved)
        self.assertIn("status=unverified", saved)
        self.assertIn("E2 kind=blank", saved)
        self.assertTrue(project(new, 'other.xlsx').startswith('error:'))


if __name__ == '__main__':
    unittest.main()
