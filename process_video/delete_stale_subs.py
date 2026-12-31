import os

from send2trash import send2trash
from mtlogger import logger
from mtprompt import Prompt
from mtvalidation import DataType, parse_arg

from _constants import SUBTITLE_EXTS, VIDEO_EXTS

SUBTITLES_PATHS = {'subs', 'subtitles'}


def main():
  input_path = parse_arg(1, DataType.PATH)
  if input_path is None:
    input_path = Prompt.dir(
      'Enter the path to the directory containing your video files'
    )

  logger.log(f'Deleting stale subtitles in "{input_path}"...')
  logger.hr()

  delete_stale_subtitle_files(input_path)

  logger.hr()
  logger.log(f'Finished deleting stale subtitles in "{input_path}".')


def find_stale_subtitle_files(
  dir_path: str,
) -> list[str]:
  video_stems_by_dir = {}
  subtitle_files = []

  for root, _, file_names in os.walk(dir_path):
    video_stems_by_dir[root] = {
      os.path.splitext(file_name)[0].casefold()
      for file_name in file_names
      if os.path.splitext(file_name)[1].lower() in VIDEO_EXTS
    }

    subtitle_files.extend(
      os.path.join(root, file_name)
      for file_name in file_names
      if os.path.splitext(file_name)[1].lower() in SUBTITLE_EXTS
    )

  stale_files = []
  for file_path in subtitle_files:
    subtitle_dir = os.path.dirname(file_path)
    if os.path.basename(subtitle_dir).casefold() in SUBTITLES_PATHS:
      video_dir = os.path.dirname(subtitle_dir)
    else:
      video_dir = subtitle_dir

    video_stems = video_stems_by_dir.get(video_dir, set())
    subtitle_stem = os.path.splitext(os.path.basename(file_path))[0].casefold()
    has_matching_video = any(
      subtitle_stem == video_stem
      or (
        subtitle_stem.startswith(video_stem)
        and not subtitle_stem[len(video_stem)].isalnum()
      )
      for video_stem in video_stems
    )
    if not has_matching_video:
      stale_files.append(file_path)

  return stale_files


def delete_stale_subtitle_files(
  dir_path: str,
):
  stale_files = find_stale_subtitle_files(dir_path)
  if not stale_files:
    logger.log('No stale subtitles were found.')
    return

  for file_path in stale_files:
    send2trash(file_path)
    logger.success(f'Moved "{file_path}" to the Recycle Bin.')


if __name__ == '__main__':
  try:
    main()
  except Exception as ex:
    logger.unhandled_exception(ex)

  Prompt.enter_to_exit()
