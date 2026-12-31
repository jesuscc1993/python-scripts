import os
import re

from mtlogger import logger
from mtprompt import Prompt
from mtvalidation import DataType, parse_arg
from send2trash import send2trash
from tqdm import tqdm

from _common import FLAT_IMAGE_EXTENSIONS


def main():
  folder_path = parse_arg(1, DataType.PATH)
  img_spot = parse_arg(2, DataType.INT)

  if folder_path is None:
    folder_path = Prompt.path(
      'Enter the path to the parent folder containing the chapter folders you want to delete images from'
    )

  if img_spot is None:
    img_spot = Prompt.int(
      'Enter the position of the image to delete (1 = first, -1 = last)',
      default=1,
    )

  if img_spot == 0:
    raise ValueError('Image position cant be 0.')

  if os.path.isfile(folder_path):
    folder_path = os.path.dirname(folder_path)

  process_root(folder_path, img_spot)


def process_root(
  folder_path: str,
  img_spot: int,
):
  logger.log(f'Deleting images at position {img_spot} from "{folder_path}"...')

  chapter_folders = sorted(
    [
      os.path.join(folder_path, d)
      for d in os.listdir(folder_path)
      if os.path.isdir(os.path.join(folder_path, d))
    ]
  )

  deleted = 0
  for chapter_folder in tqdm(chapter_folders):
    deleted += process_chapter(chapter_folder, img_spot)

  if deleted == 0:
    logger.log('No images were found.')
  else:
    logger.success(
      f'Deleted {deleted} image {"file" if deleted == 1 else "files"}.'
    )


def process_chapter(
  chapter_folder: str,
  img_spot: int,
):
  images = sorted(
    [
      f
      for f in os.listdir(chapter_folder)
      if os.path.splitext(f)[1].lstrip('.').lower() in FLAT_IMAGE_EXTENSIONS
    ]
  )

  chapters = {}

  for image in images:
    match = re.search(r'ch(\d+)', image, re.IGNORECASE)
    chapter = match.group(1) if match else None
    chapters.setdefault(chapter, []).append(image)

  deleted = 0

  for chapter_images in chapters.values():
    image_numbers = {
      int(match.group(1)): image
      for image in chapter_images
      if (match := re.search(r'(\d+)$', os.path.splitext(image)[0]))
    }

    if not image_numbers:
      continue

    page_numbers = sorted(image_numbers)
    index = img_spot - 1 if img_spot > 0 else img_spot

    if index < -len(page_numbers) or index >= len(page_numbers):
      continue

    target_img = os.path.join(
      chapter_folder,
      image_numbers[page_numbers[index]],
    )

    send2trash(target_img)
    tqdm.write(logger.format_info(f'Deleted "{target_img}"'))
    deleted += 1

  return deleted


if __name__ == '__main__':
  try:
    main()
  except Exception as ex:
    logger.unhandled_exception(ex)

  Prompt.enter_to_exit()
