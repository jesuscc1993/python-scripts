import os
import re

from PIL import Image
from mtlogger import logger
from mtprompt import Prompt
from mtvalidation import DataType, parse_arg
from xml.etree import ElementTree

from _constants import TIFF_IMAGE_EXTENSIONS
from _photoshop_utils import extract_vector_layers, format_svg_subpath


FALLBACK_COLOR = '#fff'
OVERWRITE_EXISTING = False


def main():
  image_path = parse_arg(1, DataType.FILE)
  if image_path is None:
    image_path = Prompt.file(
      'Enter the path to the layered image to extract SVG from'
    )

  generate_svg(image_path)


def generate_svg(image_path: str):
  if os.path.isfile(image_path):
    tif_paths = [image_path]
  elif os.path.isdir(image_path):
    tif_paths = [
      os.path.join(root, name)
      for root, _, names in os.walk(image_path)
      for name in names
      if os.path.splitext(name)[1].lower() in TIFF_IMAGE_EXTENSIONS
    ]
  else:
    logger.error(f'Path does not exist: "{image_path}"')
    return []

  if not tif_paths:
    logger.error(f'No TIFF images found at "{image_path}".')
    return []

  for tif_path in tif_paths:
    with Image.open(tif_path) as image:
      photoshop_data = image.tag_v2.get(37724)
      if not isinstance(photoshop_data, bytes):
        logger.error(f'No Layer data found in "{tif_path}".')
        continue

      vector_layers = extract_vector_layers(photoshop_data)
      if not vector_layers:
        logger.error(f'No vector layers found in "{tif_path}".')
        continue

      width, height = image.size
      stem = os.path.splitext(os.path.basename(tif_path))[0]
      output_folder = os.path.join(os.path.dirname(tif_path), stem)
      os.makedirs(output_folder, exist_ok=True)
      used_names = set()
      for layer_name, subpaths, layer_color, folder_names in vector_layers:
        name_parts = [
          sanitized
          for name in (*folder_names, layer_name)
          if (sanitized := sanitize_layer_name(name)) is not None
        ]
        suffix = '_'.join(name_parts) or 'layer'
        if suffix in used_names:
          duplicate_index = 2
          while f'{suffix}_{duplicate_index}' in used_names:
            duplicate_index += 1
          suffix = f'{suffix}_{duplicate_index}'
        used_names.add(suffix)
        output_path = os.path.join(output_folder, f'{suffix}.svg')

        if os.path.exists(output_path):
          if not OVERWRITE_EXISTING:
            logger.trace(f'Skipping "{output_path}". SVG already exists.')
            continue
          elif os.path.getmtime(output_path) >= os.path.getmtime(tif_path):
            logger.trace(
              f'Skipping "{output_path}". SVG already exists and is up to date.'
            )
            continue
        else:
          logger.trace(f'Creating "{output_path}".')

        svg = make_svg(
          layer_name,
          subpaths,
          width,
          height,
          suffix,
          layer_color,
        )

        with open(output_path, 'w', encoding='utf-8', newline='\n') as file:
          file.write(svg)

        logger.success(f'Saved "{output_path}".')


def make_svg(
  layer_name: str,
  subpaths,
  width: int,
  height: int,
  layer_id: str,
  layer_color: str | None = None,
):
  namespace = 'http://www.w3.org/2000/svg'
  ElementTree.register_namespace('', namespace)
  svg = ElementTree.Element(
    f'{{{namespace}}}svg',
    {
      'width': str(width),
      'height': str(height),
      'viewBox': f'0 0 {width} {height}',
    },
  )
  group = ElementTree.SubElement(
    svg,
    f'{{{namespace}}}g',
    {'id': layer_id, 'data-name': layer_name},
  )

  path_data = []
  for is_closed, knots in subpaths:
    path_data.extend(format_svg_subpath(is_closed, knots, width, height))
  if path_data:
    ElementTree.SubElement(
      group,
      f'{{{namespace}}}path',
      {
        'd': ' '.join(path_data),
        'fill': layer_color or FALLBACK_COLOR,
        'fill-rule': 'evenodd',
      },
    )

  return ElementTree.tostring(svg, encoding='unicode', xml_declaration=True)


def sanitize_layer_name(layer_name: str | None):
  if not layer_name:
    return None
  name = re.sub(r'[<>:"/\\\\|?*\x00-\x1f]', '_', layer_name)
  name = re.sub(r'\s+', '_', name).strip(' ._')
  return name[:120] or None


if __name__ == '__main__':
  try:
    main()
  except Exception as ex:
    logger.unhandled_exception(ex)

  Prompt.enter_to_exit(timeout=True)
