import os
import re
import shutil

from mtlogger import logger
from mtprompt import Prompt
from mtvalidation import parse_arg

from _constants import SUCCESS_TIMEOUT

BAK_REGEXP = r'\.bak(?=\.|$)'


def main():
  src_path = parse_arg(1)
  if src_path is None:
    src_path = Prompt.dir(
      'Enter the directory containing .bak files to restore'
    )

  try:
    restore_backups(src_path)
    return True

  except ValueError as ex:
    logger.exception(ex)
    return False


def restore_backups(
  dir_path: str,
):
  for filename in os.listdir(dir_path):
    if re.search(BAK_REGEXP, filename, re.IGNORECASE):
      bak_path = os.path.join(dir_path, filename)
      og_name = re.sub(BAK_REGEXP, '', filename, count=1, flags=re.IGNORECASE)
      og_path = os.path.join(dir_path, og_name)

      shutil.copy2(bak_path, og_path)
      logger.log(f'Restored "{bak_path}" as "{og_path}".')
  logger.success(f'Finished restoring .bak files in "{dir_path}".')


if __name__ == '__main__':
  try:
    success = main()
  except Exception as ex:
    logger.unhandled_exception(ex)
    success = False

  Prompt.enter_to_exit(timeout=SUCCESS_TIMEOUT, success=success)
