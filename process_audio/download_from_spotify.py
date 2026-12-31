import os

from mtlogger import logger
from mtprompt import Prompt
from mtvalidation import DataType, parse_arg
from spotdl import Spotdl
from spotdl.utils.search import parse_query

from _constants import OUTPUT_DIR_PATH


def main():
  spotify_url = parse_arg(1)
  output_dir_path = parse_arg(
    2,
    DataType.STR,
    os.path.join(OUTPUT_DIR_PATH, 'spotify'),
  )

  if spotify_url is None:
    spotify_url = Prompt.str('Enter a Spotify track/album/playlist URL')

  download_from_spotify(output_dir_path, spotify_url)


def download_from_spotify(
  output_dir_path: str,
  spotify_url: str,
):
  try:
    spotdl = init_spotify_client(output_dir_path)
    queries = parse_query(spotify_url)
    for query in queries:
      spotdl.download(query)
    logger.success('Download complete.')
  except Exception as ex:
    logger.exception(f'Download failed: {ex}')


def init_spotify_client(
  output_dir_path: str,
):
  client_id = os.environ.get('SPOTIPY_CLIENT_ID')
  client_secret = os.environ.get('SPOTIPY_CLIENT_SECRET')
  if not client_id or not client_secret:
    raise RuntimeError(
      'SPOTIPY_CLIENT_ID and SPOTIPY_CLIENT_SECRET environment variables must be set.'
    )

  return Spotdl(
    client_id=client_id,
    client_secret=client_secret,
    downloader_settings={'output': output_dir_path},
  )


if __name__ == '__main__':
  try:
    main()
  except Exception as ex:
    logger.unhandled_exception(ex)

  Prompt.enter_to_exit()
