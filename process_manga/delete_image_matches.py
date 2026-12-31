import imagehash
import os

from PIL import Image
from mtlogger import logger
from mtprompt import Prompt
from mtvalidation import DataType, parse_arg
from send2trash import send2trash
from tqdm import tqdm

from _common import FLAT_IMAGE_EXTENSIONS

HASH_THRESHOLD = 10


def main():
  folder_path = parse_arg(1, DataType.PATH)
  img_path = parse_arg(2, DataType.PATH)
  img_spot = parse_arg(3, DataType.INT)

  if folder_path is None:
    folder_path = Prompt.path(
      'Enter the path to the parent folder containing the chapter folders you want to delete image matches from'
    )

  if img_path is None:
    img_path = Prompt.path(
      'Enter the path to the image file or folder containing the image files to match'
    )

  if img_spot is None:
    img_spot = Prompt.int(
      'Enter the position of the image to match (1 = first, 0 = any, -1 = last)',
      default=0,
    )

  if os.path.isfile(folder_path):
    folder_path = os.path.dirname(folder_path)

  process_root(folder_path, img_path, img_spot)


def process_root(
  folder_path: str,
  img_path: str,
  img_spot: int,
):
  logger.log(f'Deleting image matches for "{folder_path}"...')

  if os.path.isdir(img_path):
    ref_paths = [
      os.path.join(img_path, f)
      for f in os.listdir(img_path)
      if os.path.splitext(f)[1].lstrip('.').lower() in FLAT_IMAGE_EXTENSIONS
    ]
  else:
    ref_paths = [img_path]

  ref_hashes = [imagehash.phash(Image.open(p)) for p in ref_paths]
  chapter_folders = sorted(
    [
      os.path.join(folder_path, d)
      for d in os.listdir(folder_path)
      if os.path.isdir(os.path.join(folder_path, d))
    ]
  )

  deleted = 0
  for chapter_folder in tqdm(chapter_folders):
    deleted += process_chapter(chapter_folder, ref_hashes, img_spot)

  if deleted == 0:
    logger.log('No image matches were found.')
  else:
    logger.success(
      f'Deleted {deleted} image {"match" if deleted == 1 else "matches"}.'
    )


def process_chapter(
  chapter_folder: str,
  ref_hashes: list[imagehash.ImageHash],
  img_spot: int,
):
  ref_hashes = list(ref_hashes)
  image_hashes = {}
  unreadable_images = set()
  deleted = 0

  while ref_hashes:
    target_images = get_images_by_spot(chapter_folder, img_spot)
    if not target_images:
      break

    match_found = False

    for target_img in target_images:
      if target_img in unreadable_images:
        continue

      if target_img not in image_hashes:
        try:
          with Image.open(target_img) as image:
            image_hashes[target_img] = imagehash.phash(image)

        except (OSError, ValueError) as ex:
          unreadable_images.add(target_img)
          tqdm.write(
            logger.format_warn(
              f'Skipping unreadable image "{target_img}": {ex}'
            )
          )
          continue

      img_hash = image_hashes[target_img]

      match = next(
        (
          ref_hash
          for ref_hash in ref_hashes
          if ref_hash - img_hash <= HASH_THRESHOLD
        ),
        None,
      )

      if match is None:
        continue

      send2trash(target_img)
      tqdm.write(logger.format_info(f'Deleted "{target_img}"'))
      ref_hashes.remove(match)
      image_hashes.pop(target_img, None)
      deleted += 1
      match_found = True
      break

    if not match_found:
      break

  return deleted


def get_images_by_spot(
  folder_path: str,
  spot: int,
):
  images = sorted(
    [
      f
      for f in os.listdir(folder_path)
      if os.path.splitext(f)[1].lstrip('.').lower() in FLAT_IMAGE_EXTENSIONS
    ]
  )

  if not images:
    return []

  if spot == 0:
    return [os.path.join(folder_path, image) for image in images]

  index = spot - 1 if spot > 0 else spot
  if index < -len(images) or index >= len(images):
    return []

  return [os.path.join(folder_path, images[index])]


if __name__ == '__main__':
  try:
    main()
  except Exception as ex:
    logger.unhandled_exception(ex)

  Prompt.enter_to_exit()
