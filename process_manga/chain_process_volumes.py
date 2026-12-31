from mtlogger import logger
from mtprompt import Prompt
from mtvalidation import DataType, parse_arg

from _common import select_parent_folder, run_scripts_in_sequence

SCRIPT_NAMES = [
  '../compress/extract_archives $dir',
  'prefix_volumes $dir',
  'merge_volumes $dir',
  'chain_process_manga $dir',
]


def main():
  parent_folder = parse_arg(1, DataType.DIR)
  if parent_folder is None:
    select_parent_folder(None, process_parent_folder)
  else:
    process_parent_folder(parent_folder)


def process_parent_folder(
  parent_folder_path: str,
):
  run_scripts_in_sequence(SCRIPT_NAMES, parent_folder_path)


if __name__ == '__main__':
  try:
    main()
  except Exception as ex:
    logger.unhandled_exception(ex)

  Prompt.enter_to_exit()
