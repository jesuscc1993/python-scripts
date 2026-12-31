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

  json_path = parse_arg(2, DataType.FILE)
  if json_path is None:
    json_path = Prompt.file('Enter the path to your config JSON file')

  parent_path = Path(parent_path)
  json_path = Path(json_path)
  glyphs = get_glyphs(parent_path)
  (
    font_em,
    font_ascent,
    font_descent,
    bearing,
    space_width,
    snap,
  ) = get_font_metrics(json_path)
  kerning = get_kerning(json_path)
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
    kerning,
  )
  logger.success(f'Generated "{output_path}".')


def get_font_metrics(
  json_path: Path,
) -> tuple[int, int, int, int, int, int | None]:
  with json_path.open(encoding='utf-8') as config_file:
    config = json.load(config_file)

  if not isinstance(config, dict):
    raise TypeError('Config JSON must contain an object.')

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
      'Config JSON must contain positive integer "em", "ascent", and '
      '"descent" values.'
    )

  if isinstance(bearing, bool) or not isinstance(bearing, int) or bearing < 0:
    raise ValueError(
      'Config JSON must contain a non-negative integer "bearing".'
    )

  if (
    isinstance(space_width, bool)
    or not isinstance(space_width, int)
    or space_width <= 0
  ):
    raise ValueError(
      'Config JSON must contain a positive integer "space_width".'
    )

  if snap is not None and (
    isinstance(snap, bool) or not isinstance(snap, int) or snap <= 0
  ):
    raise ValueError(
      'Config JSON "snap" must be a positive integer when provided.'
    )

  return font_em, font_ascent, font_descent, bearing, space_width, snap


def get_kerning(json_path: Path) -> dict[str, int]:
  with json_path.open(encoding='utf-8') as config_file:
    config = json.load(config_file)

  if not isinstance(config, dict):
    raise TypeError('Config JSON must contain an object.')

  kerning = config.get('kerning', {})
  if not isinstance(kerning, dict):
    raise TypeError('Config JSON "kerning" must be an object.')

  for key, adjustment in kerning.items():
    if not isinstance(key, str):
      raise TypeError('Config JSON "kerning" keys must be strings.')
    if len(key) not in (1, 2):
      raise ValueError(
        'Config JSON "kerning" keys must be one character or a '
        'two-character glyph pair.'
      )
    if isinstance(adjustment, bool) or not isinstance(adjustment, int):
      raise TypeError(
        'Config JSON "kerning" values must be integer adjustments.'
      )

  return kerning


def get_glyphs(parent_path: Path):
  glyphs = []
  glyph_paths_by_code_point = {}

  for svg_path in sorted(
    parent_path.iterdir(), key=lambda path: path.name.lower()
  ):
    if not svg_path.is_file() or svg_path.suffix.lower() != '.svg':
      continue

    prefix, separator, suffix = svg_path.stem.partition('_')
    code_point = None
    glyph_name = svg_path.stem

    if prefix in ('lowercase', 'uppercase'):
      if (
        not separator
        or len(suffix) != 1
        or not suffix.isascii()
        or not suffix.isalpha()
      ):
        logger.warn(
          f'Skipping "{svg_path.name}": expected '
          '"lowercase_<letter>.svg" or "uppercase_<letter>.svg".'
        )
        continue

      glyph_name = suffix.lower() if prefix == 'lowercase' else suffix.upper()
      code_point = ord(glyph_name)
    elif prefix.upper().startswith('U+') and separator:
      try:
        code_point = int(f'0x{prefix[2:]}', 0)
      except ValueError:
        logger.warn(
          f'Skipping "{svg_path.name}": invalid Unicode code point prefix.'
        )
        continue
      glyph_name = suffix

    if code_point is not None and code_point in glyph_paths_by_code_point:
      raise ValueError(
        f'"{svg_path.name}" and "{glyph_paths_by_code_point[code_point].name}" '
        f'both define U+{code_point:04X}.'
      )

    if code_point is not None:
      glyph_paths_by_code_point[code_point] = svg_path
    glyphs.append((code_point, glyph_name, str(svg_path.resolve())))

  if not glyphs:
    raise ValueError('No valid SVG glyph files were found.')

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
  kerning: dict[str, int] | None = None,
):
  font_forge_command, environment = get_font_forge_command()

  postscript_name = re.sub(r'[^A-Za-z0-9-]', '', font_name) or 'GeneratedFont'
  font_forge_script = f"""import fontforge
import math

snap = {snap!r}
half_bearing = {int(bearing / 2)}
space_width = {space_width}

font = fontforge.font()
font.ascent = {font_ascent}
font.descent = {font_descent}
font.em = {font_em}
font.encoding = 'UnicodeFull'
font.familyname = {font_name!r}
font.fontname = {postscript_name!r}
font.fullname = {font_name!r}

seen_code_points = set()

for codepoint, glyph_name, svg_path in {glyphs!r}:
  if codepoint is None:
    codepoint = fontforge.unicodeFromName(glyph_name)
  if codepoint < 0:
    print(f'Warning: skipping "{{svg_path}}": unknown glyph name "{{glyph_name}}".')
    continue
  if codepoint in seen_code_points:
    raise ValueError(f'Multiple SVG files define U+{{codepoint:04X}}.')
  seen_code_points.add(codepoint)

  glyph = font.createChar(codepoint, glyph_name)
  glyph.importOutlines(svg_path)
  glyph.left_side_bearing = half_bearing
  glyph.right_side_bearing = half_bearing

  if snap is not None:
    glyph.width = int(math.ceil(glyph.width / snap)) * snap

space = font.createChar(32, 'space')
space.width = space_width

kerning = {kerning or {}!r}
for character, adjustment in kerning.items():
  if len(character) == 1:
    font[ord(character)].width += adjustment

pair_kerning = {{
  pair: adjustment for pair, adjustment in kerning.items() if len(pair) == 2
}}
if pair_kerning:
  font.addLookup(
    'pair_kerning',
    'gpos_pair',
    (),
    (('kern', (('latn', ('dflt',)),)),),
  )
  font.addLookupSubtable('pair_kerning', 'pair_kerning_subtable')
  for pair, adjustment in pair_kerning.items():
    left_glyph = font[ord(pair[0])]
    right_glyph = font[ord(pair[1])]
    left_glyph.addPosSub(
      'pair_kerning_subtable',
      right_glyph.glyphname,
      adjustment,
    )

font.generate({str(output_path.resolve())!r})
font.close()
"""

  with tempfile.TemporaryDirectory() as temp_dir:
    script_path = Path(temp_dir) / 'generate_font.py'
    script_path.write_text(font_forge_script, encoding='utf-8')
    subprocess.run(
      [
        *font_forge_command,
        '-nosplash',
        '-lang=py',
        '-script',
        str(script_path),
      ],
      check=True,
      env=environment,
    )


def get_font_forge_command():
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
    logger.unhandled_exception(ex)

  Prompt.enter_to_exit(timeout=True)
