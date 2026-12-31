from mtlogger import logger
from mtprompt import Prompt
from mtvalidation import DataType, parse_arg

from _common import compress_child_folders
from _constants import FAILED, INCOMPLETE, SUCCEEDED, ZIP_TYPES


def main():
  parent_dir = parse_arg(1, DataType.DIR)
  output_type = parse_arg(2, DataType.STR, ZIP_TYPES[0])
  delete_original = parse_arg(3, DataType.BOOL, False)
  exclusion_patterns = parse_arg(4, DataType.LIST)
  min_depth = parse_arg(5, DataType.INT, 2)
  max_depth = parse_arg(6, DataType.INT, min_depth)

  if parent_dir is None:
    parent_dir = Prompt.dir(
      'Enter the path to the directory containing the folders you want to compress'
    )

  logger.log(f'Compressing subfolders in "{parent_dir}"...')
  status = compress_child_folders(
    parent_dir,
    output_type,
    delete_original,
    exclusion_patterns,
    min_depth,
    max_depth,
  )

  if status == SUCCEEDED:
    logger.success(f'Finished compressing subfolders in "{parent_dir}".')

  elif status == INCOMPLETE:
    logger.warn(
      f'Compression did not complete for subfolders in "{parent_dir}".'
    )

  elif status == FAILED:
    logger.error(f'Failed to compress some subfolders in "{parent_dir}".')

  return status


if __name__ == '__main__':
  try:
    status = main()
  except Exception as ex:
    logger.unhandled_exception(ex)
    status = FAILED

  Prompt.enter_to_exit(timeout=status == SUCCEEDED)
