import os
import shutil

from mtlogger import logger
from mtprompt import Prompt
from mtvalidation import DataType, parse_arg

from _common import enforce_unique_path
from _constants import SUCCESS_TIMEOUT


def main():
  src_path = parse_arg(1)
  dest_path = parse_arg(2)
  matches_only = parse_arg(3, DataType.BOOL, True)

  if src_path is None or dest_path is None:
    src_path = Prompt.dir('Enter the path containing the files to copy')
    dest_path = Prompt.str('Enter the path the files will be copied to')
    matches_only = Prompt.bool('Matches only?', default=True)

  try:
    enforce_unique_path(src_path, dest_path)
    rename_and_copy_files(src_path, dest_path, matches_only)
    return True

  except ValueError as ex:
    logger.exception(ex)
    return False


def rename_and_copy_files(
  src_dir_path: str,
  dest_dir_path: str,
  matches_only: bool,
):
  files = os.listdir(src_dir_path)
  if files:
    os.makedirs(dest_dir_path, exist_ok=True)

    for filename in files:
      src_file = os.path.join(src_dir_path, filename)
      dest_file = os.path.join(dest_dir_path, filename)
      if os.path.isfile(src_file) and (
        os.path.exists(dest_file) or not matches_only
      ):
        backup_file(dest_file)
        shutil.copy(src_file, dest_file)
    logger.success(
      f'Finished copying files from "{src_dir_path}" to "{dest_dir_path}".'
    )


def backup_file(
  file_path: str,
):
  if os.path.isfile(file_path):
    name, ext = os.path.splitext(file_path)
    new_filename = f'{name}.bak{ext}'
    bak_path = os.path.join(os.path.dirname(file_path), new_filename)

    if not os.path.isfile(bak_path):
      os.rename(file_path, bak_path)
      logger.debug(f'Backed up "{file_path}" as "{bak_path}".')
    else:
      logger.trace(
        f'Backup file "{bak_path}" already exists. It will be reused.'
      )


if __name__ == '__main__':
  try:
    success = main()
  except Exception as ex:
    logger.unhandled_exception(ex)
    success = False

  Prompt.enter_to_exit(timeout=SUCCESS_TIMEOUT, success=success)
