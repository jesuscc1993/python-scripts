from mtlogger import logger
from mtprompt import Prompt
from mtvalidation import DataType, parse_arg

from _common import compress_folder
from _constants import FAILED, INCOMPLETE, SUCCEEDED, ZIP_TYPES


def main():
  folder_path = parse_arg(1, DataType.DIR)
  output_type = parse_arg(2, DataType.STR, ZIP_TYPES[0])
  delete_original = parse_arg(3, DataType.BOOL, False)
  exclusion_patterns = parse_arg(4, DataType.LIST)

  if folder_path is None:
    folder_path = Prompt.dir(
      'Enter the path to the folder you want to compress'
    )

  logger.log(f'Compressing folder "{folder_path}"...')
  status = compress_folder(
    folder_path, output_type, delete_original, exclusion_patterns
  )

  if status == SUCCEEDED:
    logger.success(f'Compressed folder "{folder_path}".')

  elif status == INCOMPLETE:
    logger.warn(f'Compression did not complete for folder "{folder_path}".')

  elif status == FAILED:
    logger.error(f'Failed to compress folder "{folder_path}".')

  return status


if __name__ == '__main__':
  try:
    status = main()
  except Exception as ex:
    logger.unhandled_exception(ex)
    status = FAILED

  Prompt.enter_to_exit(timeout=status == SUCCEEDED)
