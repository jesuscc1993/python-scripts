import subprocess
import tempfile

from pathlib import Path

from mtlogger import logger
from mtprompt import Prompt
from mtvalidation import DataType, parse_arg
from generate_font_from_svg import get_font_forge_command


def main():
  font_path = parse_arg(1, DataType.FILE)
  if font_path is None:
    font_path = Prompt.file(
      'Enter the path to the font file to extract glyphs from'
    )

  export_glyphs(font_path)


def export_glyphs(font_path):
  font_path = Path(font_path).resolve()

  font_forge_command, environment = get_font_forge_command()
  font_forge_script = f"""import fontforge
import re
from pathlib import Path

font_path = Path({str(font_path)!r})
output_dir = font_path.parent / font_path.stem
output_dir.mkdir(parents=True, exist_ok=True)

def export_glyphs(font, output_dir):
  exported = 0

  for index, glyph in enumerate(font.glyphs()):
    if not glyph.isWorthOutputting():
      continue

    name = re.sub(r'[<>:"/\\|?*]', '_', glyph.glyphname)
    if glyph.unicode >= 0:
      filename = f'U+{{glyph.unicode:04X}}_{{name}}.svg'
    else:
      filename = f'{{index:04d}}_{{name}}.svg'

    glyph.export(str(output_dir / filename))
    exported += 1

  return exported

font = fontforge.open(str(font_path))
exported = export_glyphs(font, output_dir)
print(f'Exported {{exported}} glyphs to {{output_dir}}')
"""

  with tempfile.TemporaryDirectory() as temp_dir:
    script_path = Path(temp_dir) / 'extract_common_glyphs.py'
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


if __name__ == '__main__':
  try:
    main()
  except Exception as ex:
    logger.unhandled_exception(ex)

  Prompt.enter_to_exit(timeout=True)
