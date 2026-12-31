from mtlogger import logger
from mtprompt import Prompt
from mtvalidation import DataType, parse_arg

from _common import process_parent_folder

IMAGE_FILENAMES = ['ICON0.PNG']


def main():
  parent_path = parse_arg(1, DataType.DIR)
  depth = parse_arg(2, DataType.INT, 1)

  if parent_path is None:
    parent_path = Prompt.dir(
      'Enter the path to the directory containing the PlayStation saves you want to process'
    )
    depth = Prompt.int('Enter the depth for processing subfolders', default=1)

  process_parent_folder(parent_path, depth, IMAGE_FILENAMES)


if __name__ == '__main__':
  try:
    main()
  except Exception as ex:
    logger.unhandled_exception(ex)

  Prompt.enter_to_exit(timeout=True)
