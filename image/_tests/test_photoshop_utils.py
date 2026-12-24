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


def make_layer_record(name, blocks=()):
  legacy_name = name.encode('macroman')
  extra = struct.pack('<II', 0, 0) + bytes([len(legacy_name)]) + legacy_name
  extra += bytes((-len(extra)) % 4)
  unicode_name = struct.pack('<I', len(name)) + name.encode('utf-16-le')
  for key, value in [(b'luni', unicode_name), *blocks]:
    extra += b'MIB8' + key[::-1] + struct.pack('<I', len(value)) + value

  return (
    struct.pack('<4iH', 0, 0, 20, 40, 0)
    + b'MIB8mron'
    + bytes((255, 0, 0, 0))
    + struct.pack('<I', len(extra))
    + extra
  )


def make_photoshop_tiff_data(color=None, folder_names=()):
  vector_blocks = [(b'vsms', make_vector_mask())]
  if color is not None:
    color_data = b'CBGR'
    for key, channel in zip((b'Rd  ', b'Grn ', b'Bl  '), color):
      color_data += key[::-1] + b'buod' + struct.pack('<d', channel)
    vector_blocks.insert(0, (b'vscg', color_data))

  layer_records = [
    make_layer_record('</Layer group>', [(b'lsct', struct.pack('<I', 3))])
    for _ in folder_names
  ]
  layer_records.append(make_layer_record('shape', vector_blocks))
  layer_records.extend(
    make_layer_record(name, [(b'lsct', struct.pack('<I', 1))])
    for name in reversed(folder_names)
  )
  layer_data = struct.pack('<h', len(layer_records)) + b''.join(layer_records)
  header = b'Adobe Photoshop Document Data Block\0'
  return header + b'MIB8ryaL' + struct.pack('<I', len(layer_data)) + layer_data


class PhotoshopUtilsTests(unittest.TestCase):
  def test_extracts_named_vector_layer_and_exports_vector_svg(self):
    layers = extract_vector_layers(make_photoshop_tiff_data())

    self.assertEqual(len(layers), 1)
    self.assertEqual(layers[0][0], 'shape')
    self.assertIsNone(layers[0][2])
    self.assertEqual(layers[0][3], ())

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

  def test_collects_all_ancestor_folder_names(self):
    layer = extract_vector_layers(
      make_photoshop_tiff_data(folder_names=('fonts', 'lowercase'))
    )[0]

    self.assertEqual(layer[0], 'shape')
    self.assertEqual(layer[3], ('fonts', 'lowercase'))


if __name__ == '__main__':
  unittest.main()
