import os
import shutil
import time

from mtattr import Attr
from mtlogger import logger
from mtprompt import Prompt
from mtvalidation import parse_arg

from _common import (
  rename_with_timestamp,
  BACKUP_EXT,
  BACKUP_PATH,
  WATCH_INTERVAL,
)
from _constants import SUCCESS_TIMEOUT


def main():
  og_file_path = parse_arg(1)
  watch_arg = parse_arg(2)
  watch = watch_arg == 'watch' if watch_arg is not None else False

  if og_file_path is None:
    og_file_path = Prompt.file('Enter the path to the file to backup')
    watch = False

  try:
    if watch:
      while True:
        backup_up = backup_file(og_file_path)
        logger.debug(
          f'Sleeping for {WATCH_INTERVAL} seconds...'
          if backup_up
          else f'Retrying in {WATCH_INTERVAL} seconds...'
        )
        time.sleep(WATCH_INTERVAL)
    else:
      return backup_file(og_file_path)

  except ValueError as ex:
    logger.exception(ex)
    return False


def backup_file(
  og_file_path: str,
):
  og_dir_path = os.path.dirname(og_file_path)
  og_file_name = os.path.basename(og_file_path)
  og_file_stem, src_file_ext = os.path.splitext(og_file_name)

  bak_dir_path = os.path.join(og_dir_path, BACKUP_PATH)
  bak_file_name = f'{og_file_stem}{BACKUP_EXT}{src_file_ext}'
  bak_file_path = os.path.join(bak_dir_path, bak_file_name)
  tmp_file_path = f'{bak_file_path}.tmp'

  stamped_file_path = None

  if not os.path.exists(og_file_path):
    logger.error(f'File "{og_file_name}" does not exist.')
    return False

  try:
    if os.path.exists(bak_file_path) and os.path.getmtime(
      og_file_path
    ) == os.path.getmtime(bak_file_path):
      logger.trace(
        f'Skipping "{og_file_name}". Both "{og_file_name}" and "{bak_file_name}" have the same timestamp.'
      )
      return True

    src_mtime = os.path.getmtime(og_file_path)
    os.makedirs(bak_dir_path, exist_ok=True)

    shutil.copy2(og_file_path, tmp_file_path)
    Attr.hide(tmp_file_path)

    if src_mtime != os.path.getmtime(og_file_path):
      raise RuntimeError('File changed during backup')

    if os.path.exists(bak_file_path):
      stamped_file_path = rename_with_timestamp(bak_dir_path, bak_file_path)

    os.replace(tmp_file_path, bak_file_path)
    Attr.show(bak_file_path)

  except Exception as ex:
    try:
      if stamped_file_path:
        os.replace(stamped_file_path, bak_file_path)

      if os.path.exists(tmp_file_path):
        os.remove(tmp_file_path)

    except Exception as rollback_ex:
      logger.exception(
        f'Failed to clean up or restore backup "{bak_file_name}":\n{rollback_ex}'
      )

    logger.error(f'Failed to back up "{og_file_path}":\n{ex}')
    return False

  logger.success(f'Backed up "{og_file_name}" as "{bak_file_name}".')
  return True


if __name__ == '__main__':
  try:
    success = main()
  except Exception as ex:
    logger.unhandled_exception(ex)
    success = False

  Prompt.enter_to_exit(timeout=SUCCESS_TIMEOUT, success=success)
