# NOTES:
# * background color applies both to the background and shadow.
# * outline thickness and shadow offset are combined into a single setting
# because they depend on the combination of the ScaledBorderAndShadow flag and
# the video resolution.

SETTINGS = {
  'extract_to_folder': False,
  'strip_settings': {
    'enabled': True,
    'color': False,
    'face': False,
    'fonts': True,
    'size': False,
  },
  'replace_background_color': True,
  'replace_font_family': False,
  'replace_foreground_color': True,
  'replace_outline_color': True,
  'force_background_color': True,
  'force_font_family': True,
  'force_foreground_color': False,
  'force_outline_color': False,
  'force_outline_thickness': True,
  'force_shadow_offset': True,
  'lookup_background_colors': ['000040FF', '000050FF'],
  'lookup_font_families': [],
  'lookup_foreground_colors': ['FFFFFFFF'],
  'lookup_outline_colors': ['000040FF', '000050FF'],
  'preferred_background_color': '000000FF',
  'preferred_font_family': 'Parkinsans Medium',
  'preferred_foreground_color': 'FFFF55FF',
  'preferred_outline_color': '000000FF',
  'preferred_outline_thickness': '4.0',
  'preferred_shadow_offset': '2.0',
}
