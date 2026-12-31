import ctypes
import os

from mtlogger import logger
from mtprompt import Prompt


def main():
  cleanup_bin()


def cleanup_bin():
  if os.name != 'nt':
    logger.warn('Not on Windows. Skipping...')
    return

  logger.log('Emptying Recycle Bin...')

  result = ctypes.windll.shell32.SHEmptyRecycleBinW(
    None,
    None,
    0x00000001 | 0x00000002 | 0x00000004,
  )

  if result == 0:
    logger.success('Emptied Recycle Bin.')
  else:
    logger.error(
      f'Failed to empty Recycle Bin. Error: {ctypes.FormatError(result)}'
    )


if __name__ == '__main__':
  try:
    main()
  except Exception as ex:
    logger.unhandled_exception(ex)

  Prompt.enter_to_exit()
