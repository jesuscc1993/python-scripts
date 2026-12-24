import os
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from generate_font_from_svg import (
  generate_font,
  get_kerning,
  get_font_metrics,
  get_glyphs,
)


class TestGetGlyphs(unittest.TestCase):
  def setUp(self):
    self.parent_path = Path(tempfile.mkdtemp())

  def tearDown(self):
    for path in self.parent_path.iterdir():
      path.unlink()
    self.parent_path.rmdir()

  def test_prefix_selects_lowercase_or_uppercase_character(self):
    (self.parent_path / 'lowercase_a.svg').touch()
    (self.parent_path / 'uppercase_a.svg').touch()

    glyphs = get_glyphs(self.parent_path)

    self.assertEqual(
      [(codepoint, name) for codepoint, name, _ in glyphs],
      [(ord('a'), 'a'), (ord('A'), 'A')],
    )

  def test_maps_named_glyph_files_using_fontforge_names(self):
    (self.parent_path / 'a.svg').touch()
    (self.parent_path / 'hyphen.svg').touch()
    (self.parent_path / 'U+002D_hyphen.svg').touch()

    glyphs = get_glyphs(self.parent_path)

    self.assertEqual(
      [(codepoint, name) for codepoint, name, _ in glyphs],
      [(None, 'a'), (None, 'hyphen'), (45, 'hyphen')],
    )

  def test_warns_and_continues_past_invalid_svg_names(self):
    (self.parent_path / 'uppercase_ab.svg').touch()
    (self.parent_path / 'lowercase_a.svg').touch()

    with patch('generate_font_from_svg.logger.warn') as warning:
      glyphs = get_glyphs(self.parent_path)

    self.assertEqual(
      [(codepoint, name) for codepoint, name, _ in glyphs], [(97, 'a')]
    )
    warning.assert_called_once_with(
      'Skipping "uppercase_ab.svg": expected '
      '"lowercase_<letter>.svg" or "uppercase_<letter>.svg".'
    )

  def test_reads_font_metrics_from_config(self):
    with (self.parent_path / 'config.json').open(
      'w', encoding='utf-8'
    ) as config:
      json.dump(
        {
          'em': 1300,
          'ascent': 900,
          'descent': 400,
          'bearing': 100,
          'space_width': 600,
          'snap': 100,
        },
        config,
      )

    self.assertEqual(
      get_font_metrics(self.parent_path), (1300, 900, 400, 100, 600, 100)
    )

  def test_snap_is_optional(self):
    with (self.parent_path / 'config.json').open(
      'w', encoding='utf-8'
    ) as config:
      json.dump(
        {
          'em': 1300,
          'ascent': 900,
          'descent': 400,
          'bearing': 100,
          'space_width': 600,
        },
        config,
      )

    self.assertEqual(
      get_font_metrics(self.parent_path), (1300, 900, 400, 100, 600, None)
    )

  def test_reads_pair_kerning_from_config(self):
    with (self.parent_path / 'config.json').open(
      'w', encoding='utf-8'
    ) as config:
      json.dump({'kerning': {'fa': -80, 'fe': -60}}, config)

    self.assertEqual(get_kerning(self.parent_path), {'fa': -80, 'fe': -60})

  def test_rejects_invalid_pair_kerning(self):
    with (self.parent_path / 'config.json').open(
      'w', encoding='utf-8'
    ) as config:
      json.dump({'kerning': {'f': -80}}, config)

    with self.assertRaisesRegex(ValueError, 'two-character glyph pairs'):
      get_kerning(self.parent_path)

  def test_rejects_font_metrics_that_do_not_sum_to_em(self):
    with (self.parent_path / 'config.json').open(
      'w', encoding='utf-8'
    ) as config:
      json.dump(
        {
          'em': 1000,
          'ascent': 800,
          'descent': 100,
          'bearing': 100,
          'space_width': 600,
          'snap': 100,
        },
        config,
      )

    with self.assertRaisesRegex(ValueError, 'ascent.*descent.*em'):
      get_font_metrics(self.parent_path)

  def test_uses_configured_font_metrics_and_trims_svg_canvas(self):
    glyphs = [(ord('a'), 'a', str(self.parent_path / 'lowercase_a.svg'))]
    output_path = self.parent_path / 'font.ttf'

    def run_fontforge(command, check, env):
      script = Path(command[-1]).read_text(encoding='utf-8')
      self.assertIn('font.em = 1300', script)
      self.assertIn('font.ascent = 900 + half_bearing', script)
      self.assertIn('font.descent = 400 + half_bearing', script)
      self.assertNotIn('source_baseline', script)
      self.assertNotIn('glyph.boundingBox()', script)
      self.assertNotIn('glyph.transform(', script)
      self.assertIn('glyph.left_side_bearing = half_bearing', script)
      self.assertIn('glyph.right_side_bearing = half_bearing', script)
      self.assertIn('fontforge.unicodeFromName(glyph_name)', script)
      self.assertIn('seen_code_points = set()', script)
      self.assertIn(
        'Warning: skipping "{svg_path}": unknown glyph name "{glyph_name}".',
        script,
      )
      self.assertIn('snap = 100', script)
      self.assertIn("space = font.createChar(32, 'space')", script)
      self.assertIn('space.width = space_width', script)
      self.assertIn("kerning = {'fa': -80}", script)
      self.assertIn('font.addLookupSubtable(', script)
      self.assertIn("'pair_kerning_subtable',", script)
      self.assertIn('left_glyph.addPosSub(', script)
      self.assertIn(
        'glyph.width = int(math.ceil(glyph.width / snap)) * snap',
        script,
      )
      self.assertIn('font.generate(', script)
      self.assertTrue(check)
      self.assertIsNone(env)

    with (
      patch('generate_font_from_svg.shutil.which', return_value='fontforge'),
      patch('generate_font_from_svg.subprocess.run', side_effect=run_fontforge),
    ):
      generate_font(
        glyphs,
        output_path,
        'TestFont',
        1300,
        900,
        400,
        100,
        600,
        100,
        {'fa': -80},
      )


if __name__ == '__main__':
  unittest.main()
