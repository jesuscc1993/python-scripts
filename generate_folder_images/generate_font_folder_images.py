import os
import re

from PIL import Image, ImageDraw, ImageFont
from mtlogger import logger
from mtprompt import Prompt

from _common import process_parent_folder
from _constants import FOLDER_IMAGE_W, FOLDER_IMAGE_H


CANVAS_SCALE = 0.8


def main():
  process_parent_folder(process_folder)


def process_folder(folder_path: str):
  fonts = [
    f
    for f in os.listdir(folder_path)
    if f.lower().endswith(('.ttf', '.otf', '.ttc'))
  ]

  font_file = next(
    (
      f
      for f in fonts
      if any(v in f.lower() for v in ('regular', 'book', 'normal'))
    ),
    fonts[0] if fonts else None,
  )

  font_path = os.path.join(folder_path, font_file) if font_file else None
  formatted_folder_name = format_folder_name(os.path.basename(folder_path))

  font = (
    ImageFont.truetype(font_path, FOLDER_IMAGE_W)
    if font_path
    else ImageFont.load_default(size=FOLDER_IMAGE_W)
  )

  image = Image.new('RGB', (FOLDER_IMAGE_W, FOLDER_IMAGE_W), (0, 0, 0))
  bbox = ImageDraw.Draw(image).multiline_textbbox(
    (0, 0),
    formatted_folder_name,
    font=font,
    align='center',
  )

  text_image = Image.new(
    'RGBA',
    (int(bbox[2] - bbox[0]), int(bbox[3] - bbox[1])),
    (0, 0, 0, 0),
  )
  ImageDraw.Draw(text_image).multiline_text(
    (-bbox[0], -bbox[1]),
    formatted_folder_name,
    font=font,
    fill=(240, 240, 240),
    align='center',
  )

  max_width = int(FOLDER_IMAGE_W * CANVAS_SCALE)
  max_height = int(FOLDER_IMAGE_H * CANVAS_SCALE)
  scale = min(
    max_width / text_image.width,
    max_height / text_image.height,
  )
  text_image = text_image.resize(
    (
      int(text_image.width * scale),
      int(text_image.height * scale),
    ),
    Image.Resampling.LANCZOS,
  )

  image.paste(
    text_image,
    (
      (FOLDER_IMAGE_W - text_image.width) // 2,
      (FOLDER_IMAGE_W - text_image.height) // 2,
    ),
    text_image,
  )
  image.save(os.path.join(folder_path, 'folder.jpg'), quality=80)
  logger.success(f'[{folder_path}] Generated cover image.')


def format_folder_name(name: str):
  name = re.sub(r'\[.*?\]', '', name).strip()
  name = name.replace('-', ' ') if ' ' not in name else name

  words = name.split()
  lines = []
  line = ''

  for word in words:
    if line and len(line + ' ' + word) > 8:
      lines.append(line)
      line = word
    else:
      line = f'{line} {word}'.strip()

  if line:
    lines.append(line)

  return '\n'.join(lines)


if __name__ == '__main__':
  try:
    main()
  except Exception as ex:
    logger.unhandled_exception(ex)

  Prompt.enter_to_exit()
