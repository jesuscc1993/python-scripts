import os
import re
import sys

from mtlogger import logger
from mtprompt import Prompt

PREPEND_PARENT = True


def main():
  if len(sys.argv) > 1:
    parent_dir = sys.argv[1]
  else:
    parent_dir = Prompt.dir(
      'Enter the path to the directory containing the folders you want to process'
    )

  process_subfolders(parent_dir)


def process_subfolders(parent_dir: str):
  for child_dir in os.listdir(parent_dir):
    subdir_path = os.path.join(parent_dir, child_dir)
    src_file_path = os.path.join(subdir_path, 'textures.ini')
    dst_file_path = os.path.join(subdir_path, 'textures_region_unlocked.ini')

    if not os.path.isfile(src_file_path):
      continue

    with open(src_file_path, 'r', encoding='utf-8') as file:
      content = file.read()

    content = re.sub(
      r'^([0-9a-fA-F]{8})', '00000000', content, flags=re.MULTILINE
    )

    with open(dst_file_path, 'w', encoding='utf-8') as file:
      file.write(content)


if __name__ == '__main__':
  try:
    main()
  except Exception as ex:
    logger.unhandled_error(ex)

  Prompt.enter_to_exit()
