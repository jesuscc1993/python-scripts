import os
import stat

from mtlogger import logger
from mtprompt import Prompt


def main():
  parent_folder = Prompt.dir(
    'Enter the path to the parent directory containing the folders or images'
  )

  delete_empty_folders(parent_folder)


def delete_empty_folders(
  parent_folder_path: str,
):
  none_deleted = True

  for root, dirs, files in os.walk(parent_folder_path, topdown=False):
    if not dirs and not files:
      try:
        os.chmod(root, stat.S_IWRITE | stat.S_IREAD | stat.S_IEXEC)
        os.rmdir(root)
        none_deleted = False
        logger.log(f'Deleted empty folder: "{root}"')
      except OSError:
        continue

  if none_deleted:
    logger.log('No empty folders were found.')
  else:
    logger.success('Finished deleting empty folders.')


if __name__ == '__main__':
  try:
    main()
  except Exception as ex:
    logger.unhandled_exception(ex)

  Prompt.enter_to_exit()
