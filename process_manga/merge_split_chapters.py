import os
import re

from mtlogger import logger
from mtprompt import Prompt
from mtvalidation import DataType, parse_arg
from tqdm import tqdm

from _common import get_chapter, select_parent_folder

OPTIONAL_INDEX_PREFIX_REGEX = re.compile(r'^\[\d+\]\s*')
PART_REGEX = re.compile(r'\b(?:part|pt\.?)\s*(\d+)\b', re.IGNORECASE)
PART_LABEL_REGEX = re.compile(
  r'\s*(?:-\s*)?\(?(?:part|pt\.?)\s*\d+\)?', re.IGNORECASE
)


def main():
  parent_folder = parse_arg(1, DataType.DIR)
  if parent_folder is None:
    select_parent_folder(
      'Enter the path to the parent folder containing the chapter parts:\n',
      process_parent_folder,
    )
  else:
    process_parent_folder(parent_folder)


def process_parent_folder(
  parent_folder_path: str,
):
  parts = {}

  for folder_name in sorted(os.listdir(parent_folder_path)):
    folder_path = os.path.join(parent_folder_path, folder_name)
    if not os.path.isdir(folder_path):
      continue

    part_number = get_part_number(folder_name)
    if part_number is None:
      continue

    chapter_key = get_pairing_key(folder_name)
    if chapter_key is None:
      logger.warn(
        f'Skipping "{folder_name}". Chapter number could not be inferred.'
      )
      continue

    parts.setdefault(chapter_key, []).append((part_number, folder_path))

  chapters_to_merge = []
  for chapter_key, chapter_parts in sorted(parts.items()):
    if len(chapter_parts) < 2:
      logger.warn(
        f'Skipping chapter {chapter_key}. Fewer than two parts found.'
      )
      continue

    chapters_to_merge.append((chapter_key, chapter_parts))

  if not chapters_to_merge:
    logger.trace(f'No split chapters found in "{parent_folder_path}".')
    return

  for chapter_key, chapter_parts in tqdm(
    chapters_to_merge, desc=f'Merging chapters in "{parent_folder_path}"'
  ):
    output_folder_name = get_output_folder_name(chapter_parts)
    output_path = os.path.join(parent_folder_path, output_folder_name)
    merge_chapter_parts(chapter_parts, output_path)

  logger.success(
    f'Finished merging {len(chapters_to_merge)} chapter group(s) in '
    f'"{parent_folder_path}".'
  )


def get_part_number(
  folder_name: str,
):
  match = PART_REGEX.search(folder_name)
  return int(match.group(1)) if match else None


def get_pairing_key(
  folder_name: str,
):
  chapter = get_chapter(folder_name)
  if chapter is None:
    return None

  try:
    return str(int(chapter.split('.')[0]))
  except ValueError:
    return None


def get_output_folder_name(
  chapter_parts: list[tuple[int, str]],
):
  _, first_part_path = min(chapter_parts, key=lambda part: (part[0], part[1]))
  folder_name = os.path.basename(first_part_path)
  folder_name = OPTIONAL_INDEX_PREFIX_REGEX.sub('', folder_name)
  folder_name = PART_LABEL_REGEX.sub('', folder_name)
  return re.sub(r'\s+', ' ', folder_name).strip()


def merge_chapter_parts(
  chapter_parts: list[tuple[int, str]],
  output_path: str,
):
  if os.path.exists(output_path):
    raise FileExistsError(f'The output folder "{output_path}" already exists.')

  chapter_parts = sorted(chapter_parts, key=lambda part: (part[0], part[1]))
  files_by_part = []

  for _, source_folder in chapter_parts:
    files = get_files(source_folder)
    files_by_part.append((source_folder, files))

  os.makedirs(output_path)
  files_to_move = []
  for source_folder, files in files_by_part:
    for file_name in files:
      source_path = os.path.join(source_folder, file_name)
      files_to_move.append((source_path, file_name))

  for index, (source_path, file_name) in enumerate(files_to_move, 1):
    extension = os.path.splitext(file_name)[1]
    destination = os.path.join(output_path, f'{index:03d}{extension}')
    os.replace(source_path, destination)

  for _, source_folder in chapter_parts:
    os.rmdir(source_folder)


def get_files(
  folder_path: str,
):
  return sorted(
    file_name
    for file_name in os.listdir(folder_path)
    if os.path.isfile(os.path.join(folder_path, file_name))
  )


if __name__ == '__main__':
  try:
    main()
  except Exception as ex:
    logger.unhandled_exception(ex)

  Prompt.enter_to_exit()
