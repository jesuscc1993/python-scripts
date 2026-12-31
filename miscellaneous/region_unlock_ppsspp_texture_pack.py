import os
import re

from mtfs import read_text_file, write_text_file
from mtlogger import logger
from mtprompt import Prompt
from mtvalidation import parse_arg


INI_EXT = '.ini'
INI_FILE_NAME = 'textures'
REGION_UNLOCKED_SUFFIX = '_region_unlocked'


def main():
  parent_dir = parse_arg(1)
  if parent_dir is None:
    parent_dir = Prompt.dir(
      'Enter the path to the directory containing the folders you want to process'
    )

  process_subfolders(parent_dir)


def process_subfolders(parent_dir: str):
  for child_dir in os.listdir(parent_dir):
    subdir_path = os.path.join(parent_dir, child_dir)
    src_file_name = f'{INI_FILE_NAME}{INI_EXT}'
    dst_file_name = f'{INI_FILE_NAME}{REGION_UNLOCKED_SUFFIX}{INI_EXT}'
    src_file_path = os.path.join(subdir_path, src_file_name)
    dst_file_path = os.path.join(subdir_path, dst_file_name)

    if not os.path.isfile(src_file_path):
      continue

    content = read_text_file(src_file_path)
    content = re.sub(
      r'^([0-9a-fA-F]{8})', '00000000', content, flags=re.MULTILINE
    )
    write_text_file(dst_file_path, content)


if __name__ == '__main__':
  try:
    main()
  except Exception as ex:
    logger.unhandled_exception(ex)

  Prompt.enter_to_exit()
