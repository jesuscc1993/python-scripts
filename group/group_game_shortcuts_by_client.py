import os
import re

from mtlogger import logger
from mtprompt import Prompt
from mtvalidation import DataType, parse_arg

from _common import find_files_to_process, group_files

PROTOCOL_MAP = {'com.epicgames.launcher': 'Epic Games'}


def main():
  parent_dir = parse_arg(1, DataType.DIR)
  if parent_dir is None:
    parent_dir = Prompt.dir(
      'Enter the path to the directory containing the files you want to group'
    )

  files_to_process = find_files_to_process(parent_dir, should_process_item)
  group_files(parent_dir, files_to_process, get_group_name)


def should_process_item(
  item_path: str,
):
  return os.path.isfile(item_path) and item_path.lower().endswith('.url')


def get_group_name(
  url_file_path: str,
):
  try:
    with open(url_file_path, 'r', encoding='utf-8') as f:
      for line in f:
        if line.strip().startswith('URL='):
          match = re.match(r'URL=(.+?)://', line)
          if match:
            protocol = match.group(1)
            if protocol in PROTOCOL_MAP:
              return PROTOCOL_MAP[protocol]
            parts = re.split(r'[-_]', protocol)
            return ' '.join(p.capitalize() for p in parts)
  except Exception as ex:
    logger.exception(f'Failed to read {url_file_path}: {ex}')
  return None


if __name__ == '__main__':
  try:
    main()
  except Exception as ex:
    logger.unhandled_exception(ex)

  Prompt.enter_to_exit()
