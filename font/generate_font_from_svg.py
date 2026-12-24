import json
import os
import re
import shutil
import subprocess
import tempfile

from pathlib import Path

from mtlogger import logger
from mtprompt import Prompt
from mtvalidation import DataType, parse_arg


def main():
  parent_path = parse_arg(1, DataType.DIR)
  if parent_path is None:
    parent_path = Prompt.dir('Enter the folder path containing your SVG files')

  parent_path = Path(parent_path)
  glyphs = get_glyphs(parent_path)
  (
    font_em,
    font_ascent,
    font_descent,
    bearing,
    space_width,
    snap,
  ) = get_font_metrics(parent_path)
  font_name = parent_path.name or 'GeneratedFont'
  output_path = parent_path / f'{font_name}.ttf'

  generate_font(
    glyphs,
    output_path,
    font_name,
    font_em,
    font_ascent,
    font_descent,
    bearing,
    space_width,
    snap,
  )
  logger.success(f'Generated "{output_path}".')


def get_font_metrics(
  parent_path: Path,
) -> tuple[int, int, int, int, int, int | None]:
  config_path = parent_path / 'config.json'
  with config_path.open(encoding='utf-8') as config_file:
    config = json.load(config_file)

  if not isinstance(config, dict):
    raise TypeError('"config.json" must contain a JSON object.')

  font_em = config.get('em')
  font_ascent = config.get('ascent')
  font_descent = config.get('descent')
  bearing = config.get('bearing')
  space_width = config.get('space_width')
  snap = config.get('snap')
  metrics = (font_em, font_ascent, font_descent)
  if any(
    isinstance(value, bool) or not isinstance(value, int) or value <= 0
    for value in metrics
  ):
    raise ValueError(
      '"config.json" must contain positive integer "em", "ascent", and '
      '"descent" values.'
    )

  if isinstance(bearing, bool) or not isinstance(bearing, int) or bearing < 0:
    raise ValueError(
      '"config.json" must contain a non-negative integer "bearing".'
    )

  if (
    isinstance(space_width, bool)
    or not isinstance(space_width, int)
    or space_width <= 0
  ):
    raise ValueError(
      '"config.json" must contain a positive integer "space_width".'
    )

  if snap is not None and (
    isinstance(snap, bool) or not isinstance(snap, int) or snap <= 0
  ):
    raise ValueError(
      '"config.json" "snap" must be a positive integer when provided.'
    )

  if font_ascent + font_descent != font_em:
    raise ValueError(
      '"config.json" values must satisfy "ascent" + "descent" = "em".'
    )

  return font_em, font_ascent, font_descent, bearing, space_width, snap


def get_glyphs(parent_path: Path):
  glyphs = []
  glyph_paths_by_codepoint = {}

  for svg_path in sorted(
    parent_path.iterdir(), key=lambda path: path.name.lower()
  ):
    if not svg_path.is_file() or svg_path.suffix.lower() != '.svg':
      continue

    prefix, separator, letter = svg_path.stem.partition('_')
    if (
      prefix not in ('lowercase', 'uppercase')
      or not separator
      or len(letter) != 1
      or not letter.isascii()
      or not letter.isalpha()
    ):
      logger.warn(
        f'Skipping "{svg_path.name}": expected '
        '"lowercase_<letter>.svg" or "uppercase_<letter>.svg".'
      )
      continue

    character = letter.lower() if prefix == 'lowercase' else letter.upper()
    code_point = ord(character)
    if code_point in glyph_paths_by_codepoint:
      raise ValueError(
        f'"{svg_path.name}" and "{glyph_paths_by_codepoint[code_point].name}" '
        f'both define the "{character}" glyph.'
      )

    glyph_paths_by_codepoint[code_point] = svg_path
    glyphs.append((code_point, character, str(svg_path.resolve())))

  if not glyphs:
    raise ValueError(
      'No SVG files named "lowercase_<letter>.svg" or '
      '"uppercase_<letter>.svg" were found.'
    )

  return glyphs


def generate_font(
  glyphs: list,
  output_path: Path,
  font_name: str,
  font_em: int,
  font_ascent: int,
  font_descent: int,
  bearing: int,
  space_width: int,
  snap: int | None,
):
  fontforge_command, environment = get_fontforge_command()

  postscript_name = re.sub(r'[^A-Za-z0-9-]', '', font_name) or 'GeneratedFont'
  font_forge_script = f"""import fontforge
import math
import psMat

font = fontforge.font()
font.encoding = 'UnicodeFull'
font.em = {font_em}
font.ascent = {font_ascent}
font.descent = {font_descent}
font.familyname = {font_name!r}
font.fullname = {font_name!r}
font.fontname = {postscript_name!r}
snap = {snap!r}
left_bearing = {int(bearing / 2)}
right_bearing = {int(bearing / 2)}

for codepoint, glyph_name, svg_path in {glyphs!r}:
  glyph = font.createChar(codepoint, glyph_name)
  glyph.importOutlines(svg_path)
  left, _, _, _ = glyph.boundingBox()
  glyph.transform(psMat.translate(-left + left_bearing, 0))
  glyph.left_side_bearing = left_bearing
  glyph.right_side_bearing = right_bearing
  if snap is not None:
    glyph.width = int(math.ceil(glyph.width / snap)) * snap

space = font.createChar(32, 'space')
space.width = {space_width}

font.generate({str(output_path.resolve())!r})
font.close()
"""

  with tempfile.TemporaryDirectory() as temp_dir:
    script_path = Path(temp_dir) / 'generate_font.py'
    script_path.write_text(font_forge_script, encoding='utf-8')
    subprocess.run(
      [
        *fontforge_command,
        '-nosplash',
        '-lang=py',
        '-script',
        str(script_path),
      ],
      check=True,
      env=environment,
    )


def get_fontforge_command():
  executable = shutil.which('fontforge')
  if executable is None:
    raise FileNotFoundError('FontForge was not found on PATH.')

  if os.name != 'nt':
    return [executable], None

  executable_path = Path(executable)
  if executable_path.suffix.lower() in ('.bat', '.cmd'):
    install_path = executable_path.parent
  elif (
    executable_path.name.lower() == 'fontforge.exe'
    and executable_path.parent.name.lower() == 'bin'
  ):
    install_path = executable_path.parent.parent
  else:
    return [executable], None

  binary_path = install_path / 'bin' / 'fontforge.exe'
  if not binary_path.is_file():
    return [executable], None

  python_versions = []
  for library_path in (install_path / 'lib').glob('python*'):
    match = re.fullmatch(r'python(\d+)\.(\d+)', library_path.name.lower())
    if match:
      python_versions.append(
        (int(match.group(1)), int(match.group(2)), library_path)
      )

  if not python_versions:
    return [executable], None

  _, _, python_path = max(python_versions, key=lambda version: version[:2])
  environment = os.environ.copy()
  environment['HOME'] = str(install_path)
  environment['PYTHONHOME'] = str(install_path)
  environment['PYTHONPATH'] = str(python_path)
  environment['AUTOTRACE'] = 'potrace'
  environment['PATH'] = os.pathsep.join(
    (str(install_path), str(install_path / 'bin'), environment['PATH'])
  )

  return [str(binary_path)], environment


if __name__ == '__main__':
  try:
    main()
  except Exception as ex:
    logger.unhandled_error(ex)

  Prompt.enter_to_exit(timeout=True)
