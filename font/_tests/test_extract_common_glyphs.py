import os
import sys
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from extract_common_glyphs import export_glyphs


class TestExportGlyphs(unittest.TestCase):
  def test_runs_glyph_export_in_fontforge(self):
    with tempfile.TemporaryDirectory() as temp_dir:
      font_path = Path(temp_dir) / 'TestFont.ttf'

      def run_fontforge(command, check, env):
        script = Path(command[-1]).read_text(encoding='utf-8')
        self.assertEqual(command[:1], ['fontforge'])
        self.assertEqual(command[1:4], ['-nosplash', '-lang=py', '-script'])
        self.assertIn('import fontforge', script)
        self.assertIn(f'font_path = Path({str(font_path)!r})', script)
        self.assertIn('output_dir = font_path.parent / font_path.stem', script)
        self.assertIn('output_dir.mkdir(parents=True, exist_ok=True)', script)
        self.assertIn('def export_glyphs(font, output_dir):', script)
        self.assertIn('font = fontforge.open(str(font_path))', script)
        self.assertIn('exported = export_glyphs(font, output_dir)', script)
        self.assertNotIn('font.close()', script)
        self.assertIn('glyph.export(str(output_dir / filename))', script)
        self.assertIn("filename = f'U+{glyph.unicode:04X}_{name}.svg'", script)
        self.assertIn("filename = f'{index:04d}_{name}.svg'", script)
        self.assertTrue(check)
        self.assertIsNone(env)

      with (
        patch(
          'extract_common_glyphs.get_font_forge_command',
          return_value=(['fontforge'], None),
        ),
        patch(
          'extract_common_glyphs.subprocess.run', side_effect=run_fontforge
        ),
      ):
        export_glyphs(font_path)


if __name__ == '__main__':
  unittest.main()
