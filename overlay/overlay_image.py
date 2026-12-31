from mtlogger import logger
from mtprompt import Prompt
from mtvalidation import DataType, parse_arg

from _common import run_overlay


def main():
  image_path = parse_arg(1, DataType.FILE)
  if image_path is None:
    image_path = Prompt.file('Enter the path to the image you want to overlay')

  run_overlay(
    image_path,
  )


if __name__ == '__main__':
  try:
    main()
  except Exception as ex:
    logger.unhandled_exception(ex)

  Prompt.enter_to_exit(timeout=True)
