from mtlogger import logger
from mtprompt import Prompt
from mtvalidation import DataType, parse_arg

from _common import extract_archive
from _constants import FAILED, INCOMPLETE, SUCCEEDED


def main():
  archive_path = parse_arg(1, DataType.FILE)
  remove_archive = parse_arg(2, DataType.BOOL, True)

  if archive_path is None:
    archive_path = Prompt.file(
      'Enter the path to the archive you want to extract'
    )

  logger.log(f'Extracting archive "{archive_path}"...')
  status = extract_archive(archive_path, remove_archive)

  if status == SUCCEEDED:
    logger.success(f'Extracted archive "{archive_path}".')

  elif status == INCOMPLETE:
    logger.warn(f'Extraction did not complete for archive "{archive_path}".')

  elif status == FAILED:
    logger.error(f'Failed to extract archive "{archive_path}".')

  return status


if __name__ == '__main__':
  try:
    status = main()
  except Exception as ex:
    logger.unhandled_exception(ex)
    status = FAILED

  Prompt.enter_to_exit(timeout=status == SUCCEEDED)
