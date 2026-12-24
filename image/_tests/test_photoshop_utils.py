import os
import struct
import sys
import unittest
from xml.etree import ElementTree


sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from _photoshop_utils import extract_vector_layers
from image.generate_svg_files_from_tiff import make_svg


def make_vector_mask():
  coordinates = (
    (0.25, 0.25),
    (0.25, 0.75),
    (0.75, 0.75),
  )
  records = [
    struct.pack('<H', 6) + bytes(24),
    struct.pack('<H', 8) + struct.pack('<H', 1) + bytes(22),
    struct.pack('<H', 0) + struct.pack('<HhH2I10s', 3, 1, 1, 0, 0, bytes(10)),
  ]
  for y, x in coordinates:
    point = (round(y * 0x01000000), round(x * 0x01000000))
    records.append(struct.pack('<H6i', 1, *(point * 3)))
  return struct.pack('<II', 3, 0) + b''.join(records)


def make_photoshop_tiff_data(color=None):
  name = 'shape'
  legacy_name = name.encode('macroman')
  extra = struct.pack('<II', 0, 0) + bytes([len(legacy_name)]) + legacy_name
  extra += bytes((-len(extra)) % 4)
  unicode_name = struct.pack('<I', len(name)) + name.encode('utf-16-le')
  blocks = [(b'luni', unicode_name), (b'vsms', make_vector_mask())]
  if color is not None:
    color_data = b'CBGR'
    for key, channel in zip((b'Rd  ', b'Grn ', b'Bl  '), color):
      color_data += key[::-1] + b'buod' + struct.pack('<d', channel)
    blocks.insert(1, (b'vscg', color_data))

  for key, value in blocks:
    extra += b'MIB8' + key[::-1] + struct.pack('<I', len(value)) + value

  layer_record = (
    struct.pack('<4iH', 0, 0, 20, 40, 0)
    + b'MIB8mron'
    + bytes((255, 0, 0, 0))
    + struct.pack('<I', len(extra))
    + extra
  )
  layer_data = struct.pack('<h', 1) + layer_record
  header = b'Adobe Photoshop Document Data Block\0'
  return header + b'MIB8ryaL' + struct.pack('<I', len(layer_data)) + layer_data


class PhotoshopUtilsTests(unittest.TestCase):
  def test_extracts_named_vector_layer_and_exports_vector_svg(self):
    layers = extract_vector_layers(make_photoshop_tiff_data())

    self.assertEqual(len(layers), 1)
    self.assertEqual(layers[0][0], 'shape')
    self.assertIsNone(layers[0][2])

    svg = make_svg(layers[0][0], layers[0][1], 40, 20, 'shape', layers[0][2])
    root = ElementTree.fromstring(svg)
    namespace = '{http://www.w3.org/2000/svg}'

    self.assertEqual(root.find(f'{namespace}g').attrib['data-name'], 'shape')
    self.assertIsNotNone(root.find(f'.//{namespace}path'))
    self.assertIsNone(root.find(f'.//{namespace}image'))
    self.assertEqual(root.find(f'.//{namespace}path').attrib['fill'], '#fff')

  def test_extracts_and_exports_rgb_fill_color(self):
    layer = extract_vector_layers(make_photoshop_tiff_data((255, 128, 0)))[0]
    svg = make_svg(layer[0], layer[1], 40, 20, 'shape', layer[2])
    root = ElementTree.fromstring(svg)
    namespace = '{http://www.w3.org/2000/svg}'

    self.assertEqual(layer[2], '#ff8000')
    self.assertEqual(
      root.find(f'.//{namespace}path').attrib['fill'],
      '#ff8000',
    )


if __name__ == '__main__':
  unittest.main()
