import os

from mtlogger import logger
from mtprompt import Prompt
from mtvalidation import DataType, parse_arg
from yt_dlp import YoutubeDL

from _constants import OUTPUT_DIR_PATH

YTDL_OPTIONS = {
  'format': 'bestaudio/best',
  'postprocessors': [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3'}],
}


def main():
  youtube_url = parse_arg(1)
  output_dir_path = parse_arg(
    2,
    DataType.STR,
    os.path.join(OUTPUT_DIR_PATH, 'youtube'),
  )

  if youtube_url is None:
    youtube_url = Prompt.str('Enter a YouTube video/playlist URL/ID')

  download_from_yt(output_dir_path, youtube_url)


def download_from_yt(
  output_dir_path: str,
  youtube_url: str,
):
  try:
    with YoutubeDL(
      {
        **YTDL_OPTIONS,
        'outtmpl': os.path.join(output_dir_path, '%(title)s.%(ext)s'),
      }
    ) as ydl:
      ydl.download([youtube_url])
      logger.success('Download complete.')
  except Exception as ex:
    logger.exception(f'Download failed: {ex}')


if __name__ == '__main__':
  try:
    main()
  except Exception as ex:
    logger.unhandled_exception(ex)

  Prompt.enter_to_exit()
