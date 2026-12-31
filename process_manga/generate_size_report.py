import os

from mtfs import (
  read_metadata,
  write_metadata,
  write_text_file,
)
from mtlogger import logger
from mtprompt import Prompt
from mtvalidation import DataType, parse_arg

from _common import get_volume_and_chapter

OUTPUT_DIR_PATH = os.path.join(os.path.dirname(__file__), '..', '_output')
MANGA_OUTPUT_DIRNAME = 'manga'
REPORT_FILENAME = 'size_report.md'
METADATA_SIZE_KEY = 'size'
METADATA_SIZE_PER_VOL_KEY = 'size_per_vol'
METADATA_SIZE_PER_CH_KEY = 'size_per_ch'


def main():
  parent_dir = parse_arg(1, DataType.DIR)
  if parent_dir is None:
    parent_dir = Prompt.dir(
      'Enter the path to the directory containing your manga folders'
    )

  force_recalculate = parse_arg(2, DataType.BOOL)
  if force_recalculate is None:
    force_recalculate = Prompt.bool('Force recalculate sizes?', default=False)

  process_parent_folder(parent_dir, force_recalculate)


def process_parent_folder(
  parent_dir: str,
  force_recalculate=False,
):
  volume_folders = []
  chapter_folders = []

  manga_dirs = sorted(
    (entry.path for entry in os.scandir(parent_dir) if entry.is_dir()),
    key=str.lower,
  )

  for manga_dir in manga_dirs:
    size_key, size, total_size = process_folder(manga_dir, force_recalculate)
    if size_key == METADATA_SIZE_PER_VOL_KEY and size is not None:
      volume_folders.append((size, os.path.basename(manga_dir), total_size))
    elif size_key == METADATA_SIZE_PER_CH_KEY and size is not None:
      chapter_folders.append((size, os.path.basename(manga_dir), total_size))

  report_path = os.path.join(
    OUTPUT_DIR_PATH,
    MANGA_OUTPUT_DIRNAME,
    REPORT_FILENAME,
  )
  write_text_file(
    report_path,
    generate_report(volume_folders, chapter_folders),
  )
  logger.success(f'Saved output to {report_path}')
  os.startfile(report_path)


def process_folder(
  manga_dir: str,
  force_recalculate=False,
) -> tuple[str | None, int | None, int]:
  volume_items = []
  chapter_items = []

  for entry in os.scandir(manga_dir):
    volume, chapter = get_volume_and_chapter(entry.name)
    if volume is not None:
      items = volume_items
    elif chapter is not None:
      items = chapter_items
    else:
      continue

    if entry.is_dir():
      size = get_or_calculate_size(
        entry.path, METADATA_SIZE_KEY, force_recalculate
      )
    else:
      size = get_file_size(entry.path)

    items.append(size)

  total_size = get_or_calculate_size(
    manga_dir, METADATA_SIZE_KEY, force_recalculate
  )
  metadata = read_metadata(manga_dir) or {}
  if volume_items:
    scale_key = METADATA_SIZE_PER_VOL_KEY
    scale_items = volume_items
  elif chapter_items:
    scale_key = METADATA_SIZE_PER_CH_KEY
    scale_items = chapter_items
  else:
    return None, None, total_size

  if force_recalculate or metadata.get(scale_key) is None:
    average_size = sum(scale_items) / len(scale_items)
    metadata[scale_key] = round(average_size)
    write_metadata(manga_dir, metadata)

  return scale_key, metadata[scale_key], total_size


def get_folder_size(
  folder_path: str,
) -> int:
  total_size = 0

  def raise_walk_error(error: OSError):
    raise error

  for root, _, filenames in os.walk(folder_path, onerror=raise_walk_error):
    for filename in filenames:
      total_size += get_file_size(os.path.join(root, filename))

  return total_size


def get_file_size(
  file_path: str,
) -> int:
  return os.path.getsize(file_path)


def get_or_calculate_size(
  dir_path: str,
  key: str,
  force_recalculate=False,
) -> int:
  metadata = read_metadata(dir_path) or {}
  size = metadata.get(key)
  if not force_recalculate and size is not None:
    if isinstance(size, str):
      size = int(size.replace(',', ''))
    if isinstance(size, bool) or not isinstance(size, int) or size < 0:
      raise ValueError(
        f'Invalid "{key}" value in metadata for "{dir_path}": {size!r}'
      )
    return size

  size = get_folder_size(dir_path)
  metadata[key] = size
  write_metadata(dir_path, metadata)
  return size


def generate_report(
  volume_folders: list[tuple[int, str, int]],
  chapter_folders: list[tuple[int, str, int]],
):
  total_size = sum(folder[2] for folder in volume_folders + chapter_folders)
  sections = []

  if volume_folders:
    if chapter_folders:
      sections.extend(['## By volume', ''])

    sections.extend(
      [
        *generate_table('vol.', volume_folders, total_size),
        '',
      ]
    )

  if chapter_folders:
    if volume_folders:
      sections.extend(['## By chapter', ''])

    sections.extend(
      [
        *generate_table('ch.', chapter_folders, total_size),
        '',
      ]
    )

  return '\n'.join(
    [
      '<title>Manga Size Report</title>',
      '',
      '# Manga Size Report',
      '',
      *sections,
    ]
  )


def generate_table(
  unit: str,
  folders: list[tuple[int, str, int]],
  combined_total_size: int,
) -> list[str]:
  rows = [
    f'| Folder | Avg. {unit} size | Total size | % of total |',
    '| --- | ---: | ---: | ---: |',
  ]
  for size, name, total_size in sorted(
    folders, key=lambda folder: folder[0], reverse=True
  ):
    escaped_name = name.replace('|', '\\|').replace('\n', ' ')
    percent = (
      total_size / combined_total_size * 100 if combined_total_size else 0
    )
    rows.append(
      f'| {escaped_name} | {format_size(size)} | {format_size(total_size)} | '
      f'{percent:.2f}% |'
    )
  return rows


def format_size(
  size: int,
) -> str:
  value = float(size)
  for unit in ('B', 'KB', 'MB', 'GB', 'TB'):
    if value < 1024 or unit == 'TB':
      return f'{value:.2f} {unit}'
    value /= 1024


if __name__ == '__main__':
  try:
    main()
  except Exception as ex:
    logger.unhandled_exception(ex)

  Prompt.enter_to_exit()
