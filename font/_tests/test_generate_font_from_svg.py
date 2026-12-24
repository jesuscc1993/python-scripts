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
  main,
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
    config_path = self.parent_path / 'font-settings.json'
    with config_path.open('w', encoding='utf-8') as config:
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
      get_font_metrics(config_path), (1300, 900, 400, 100, 600, 100)
    )

  def test_snap_is_optional(self):
    with (self.parent_path / 'font-settings.json').open(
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
      get_font_metrics(self.parent_path / 'font-settings.json'),
      (1300, 900, 400, 100, 600, None),
    )

  def test_reads_pair_kerning_from_config(self):
    config_path = self.parent_path / 'font-settings.json'
    with config_path.open('w', encoding='utf-8') as config:
      json.dump({'kerning': {'f': -100, 'fa': -80, 'fe': -60}}, config)

    self.assertEqual(
      get_kerning(config_path), {'f': -100, 'fa': -80, 'fe': -60}
    )

  def test_rejects_invalid_pair_kerning(self):
    with (self.parent_path / 'font-settings.json').open(
      'w', encoding='utf-8'
    ) as config:
      json.dump({'kerning': {'foo': -80}}, config)

    with self.assertRaisesRegex(ValueError, 'one character.*two-character'):
      get_kerning(self.parent_path / 'font-settings.json')

  def test_reads_font_metrics_that_do_not_sum_to_em(self):
    config_path = self.parent_path / 'font-settings.json'
    with config_path.open('w', encoding='utf-8') as config:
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

    self.assertEqual(
      get_font_metrics(config_path), (1000, 800, 100, 100, 600, 100)
    )

  def test_uses_configured_font_metrics_and_trims_svg_canvas(self):
    glyphs = [(ord('a'), 'a', str(self.parent_path / 'lowercase_a.svg'))]
    output_path = self.parent_path / 'font.ttf'

    def run_fontforge(command, check, env):
      script = Path(command[-1]).read_text(encoding='utf-8')
      self.assertIn('font.em = 1300', script)
      self.assertIn('font.ascent = 900', script)
      self.assertIn('font.descent = 400', script)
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
      self.assertIn("kerning = {'f': -100, 'fa': -80}", script)
      self.assertIn('font[ord(character)].width += adjustment', script)
      self.assertIn('if pair_kerning:', script)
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
        {'f': -100, 'fa': -80},
      )


class TestMain(unittest.TestCase):
  def test_uses_the_selected_json_path(self):
    with tempfile.TemporaryDirectory() as temp_dir:
      parent_path = Path(temp_dir)
      json_path = parent_path / 'custom-settings.json'
      font_metrics = (1000, 800, 200, 100, 500, None)

      with (
        patch(
          'generate_font_from_svg.parse_arg',
          side_effect=[parent_path, json_path],
        ),
        patch('generate_font_from_svg.get_glyphs', return_value=[]),
        patch(
          'generate_font_from_svg.get_font_metrics',
          return_value=font_metrics,
        ) as get_font_metrics_mock,
        patch(
          'generate_font_from_svg.get_kerning', return_value={}
        ) as get_kerning_mock,
        patch('generate_font_from_svg.generate_font'),
        patch('generate_font_from_svg.logger.success'),
      ):
        main()

      get_font_metrics_mock.assert_called_once_with(json_path)
      get_kerning_mock.assert_called_once_with(json_path)


if __name__ == '__main__':
  unittest.main()
