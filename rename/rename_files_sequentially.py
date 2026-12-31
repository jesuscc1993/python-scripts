import os

from mtlogger import logger
from mtprompt import Prompt
from mtvalidation import parse_arg

from _common import rename_items_by_sequential_pattern


def main():
  parent_dir = parse_arg(1)
  if parent_dir is None:
    parent_dir = Prompt.dir(
      'Enter the path to the directory containing your files'
    )

  name_pattern = Prompt.str(
    'Enter the name pattern\nUse $ for number interpolation\n', default='$'
  )

  items = [
    file_name
    for file_name in os.listdir(parent_dir)
    if (
      os.path.isfile(os.path.join(parent_dir, file_name))
      and not file_name.startswith('.')
    )
  ]
  rename_items_by_sequential_pattern(parent_dir, items, name_pattern)


if __name__ == '__main__':
  try:
    main()
  except Exception as ex:
    logger.unhandled_exception(ex)

  Prompt.enter_to_exit()
