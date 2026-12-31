import os
import subprocess

from mtlogger import logger
from mtprompt import Prompt
from mtvalidation import DataType, parse_arg

from _common import process_folder_images, select_parent_folder

binary_path = os.path.join(
  os.path.dirname(__file__), 'binaries/realesrgan/realesrgan-ncnn-vulkan.exe'
)


def main():
  parent_folder = parse_arg(1, DataType.DIR)
  if parent_folder is None:
    select_parent_folder(
      'Enter the path to the parent folder containing the folders or images you want to upscale:\n',
      process_parent_folder,
    )
  else:
    process_parent_folder(parent_folder)


def process_parent_folder(
  folder_path: str,
):
  process_folder_images(folder_path, process_image)


def process_image(
  file_path: str,
):
  try:
    subprocess.run(
      [
        binary_path,
        '-i',
        file_path,
        '-o',
        file_path,
        '-s',
        '2',
        '-n',
        'realesr-animevideov3-x2',
      ],
      check=False,
      stdout=subprocess.DEVNULL,
      stderr=subprocess.DEVNULL,
    )

  except Exception as ex:
    logger.exception(f'Could not process "{file_path}":\n{ex}')


if __name__ == '__main__':
  try:
    main()
  except Exception as ex:
    logger.unhandled_exception(ex)

  Prompt.enter_to_exit()
