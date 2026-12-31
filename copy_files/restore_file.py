import os
import shutil

from mtlogger import logger
from mtprompt import Prompt
from mtvalidation import parse_arg

from _common import rename_with_timestamp, BACKUP_EXT, BACKUP_PATH
from _constants import SUCCESS_TIMEOUT


def main():
  bak_file_path = parse_arg(1)
  if bak_file_path is None:
    bak_file_path = Prompt.file('Enter the path to the file to restore')

  try:
    restore_file(bak_file_path)
    return True

  except ValueError as ex:
    logger.exception(ex)
    return False


def restore_file(
  bak_file_path: str,
):
  bak_dir_path = os.path.dirname(bak_file_path)
  bak_file_name = os.path.basename(bak_file_path)
  bak_file_stem, src_file_ext = os.path.splitext(bak_file_name)

  og_dir_path = os.path.normpath(bak_dir_path.replace(BACKUP_PATH, ''))
  og_file_name = f'{bak_file_stem.replace(BACKUP_EXT, "")}{src_file_ext}'
  og_file_path = os.path.join(og_dir_path, og_file_name)

  if not os.path.exists(bak_file_path):
    logger.error(f'File "{bak_file_name}" does not exist')
    return

  if os.path.exists(og_file_path):
    if os.path.getmtime(bak_file_path) == os.path.getmtime(og_file_path):
      logger.trace(
        f'Skipping "{bak_file_name}". Both "{bak_file_name}" and "{og_file_name}" have the same timestamp.'
      )
      return

    rename_with_timestamp(bak_dir_path, og_file_path)

  shutil.copy2(bak_file_path, og_file_path)
  logger.log(f'Restored "{bak_file_name}" as "{og_file_name}"')


if __name__ == '__main__':
  try:
    success = main()
  except Exception as ex:
    logger.unhandled_exception(ex)
    success = False

  Prompt.enter_to_exit(timeout=SUCCESS_TIMEOUT, success=success)
