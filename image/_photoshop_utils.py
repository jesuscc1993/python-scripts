import struct


def extract_vector_layers(photoshop_data: bytes):
  header = b'Adobe Photoshop Document Data Block\0'
  if not photoshop_data.startswith(header):
    raise ValueError('Invalid Layer data.')

  offset = len(header)
  while offset + 12 <= len(photoshop_data):
    if photoshop_data[offset : offset + 4] != b'MIB8':
      if not any(photoshop_data[offset:]):
        break
      raise ValueError('Invalid data block signature.')

    key, payload, payload_end = _read_photoshop_block(
      photoshop_data,
      offset,
      'Data block',
    )
    if key == b'Layr':
      return parse_layer_records(payload)

    offset = (payload_end + 3) & ~3

  return []


def _read_photoshop_block(data: bytes, offset: int, description: str):
  signature = data[offset : offset + 4][::-1]
  if signature not in (b'8BIM', b'8B64'):
    raise ValueError(f'Invalid {description.lower()} signature.')

  key = data[offset + 4 : offset + 8][::-1]
  size = struct.unpack_from('<I', data, offset + 8)[0]
  payload_start = offset + 12
  payload_end = payload_start + size
  if payload_end > len(data):
    raise ValueError(f'{description} exceeds its container.')

  return key, data[payload_start:payload_end], payload_end


def parse_layer_records(layer_data: bytes):
  if len(layer_data) < 2:
    raise ValueError('Layer data is incomplete.')

  layer_count = abs(struct.unpack_from('<h', layer_data)[0])
  offset = 2
  layers = []

  for _ in range(layer_count):
    if offset + 18 > len(layer_data):
      raise ValueError('Layer record is incomplete.')
    offset += 16
    channel_count = struct.unpack_from('<H', layer_data, offset)[0]
    offset += 2 + channel_count * 6
    if offset + 16 > len(layer_data):
      raise ValueError('Layer record is incomplete.')

    signature = layer_data[offset : offset + 4][::-1]
    if signature not in (b'8BIM', b'8B64'):
      raise ValueError('Invalid Layer signature.')
    offset += 12
    extra_size = struct.unpack_from('<I', layer_data, offset)[0]
    offset += 4
    extra_end = offset + extra_size
    if extra_end > len(layer_data):
      raise ValueError('Layer data exceeds its container.')

    name, vector_paths, layer_color, section_type = parse_layer_extra(
      layer_data[offset:extra_end]
    )
    offset = extra_end
    layers.append((name, vector_paths, layer_color, section_type))

  groups = []
  vector_layers = []
  for name, vector_paths, layer_color, section_type in reversed(layers):
    if section_type == 3:
      if groups:
        groups.pop()
      continue
    if section_type in (1, 2):
      groups.append(name)
    elif vector_paths:
      vector_layers.append((name, vector_paths, layer_color, tuple(groups)))

  vector_layers.reverse()
  return vector_layers


def parse_layer_extra(extra: bytes):
  offset = 0
  if len(extra) < 8:
    raise ValueError('Layer metadata is incomplete.')

  mask_size = struct.unpack_from('<I', extra, offset)[0]
  offset += 4 + mask_size
  if offset + 4 > len(extra):
    raise ValueError('Layer blending data is incomplete.')
  blending_size = struct.unpack_from('<I', extra, offset)[0]
  offset += 4 + blending_size
  if offset >= len(extra):
    raise ValueError('Layer name is missing.')

  name_size = extra[offset]
  name_start = offset + 1
  name_end = name_start + name_size
  if name_end > len(extra):
    raise ValueError('Layer name is incomplete.')
  name = extra[name_start:name_end].decode('macroman')
  offset += (name_size + 4) & ~3

  vector_paths = []
  layer_color = None
  section_type = None
  while offset + 12 <= len(extra):
    signature = extra[offset : offset + 4][::-1]
    if signature not in (b'8BIM', b'8B64'):
      break
    key, block_data, offset = _read_photoshop_block(
      extra,
      offset,
      'Layer block',
    )

    if key == b'luni':
      name = parse_unicode_layer_name(block_data)
    elif key == b'vscg':
      layer_color = parse_layer_color(block_data)
    elif key in (b'lsct', b'lsdk'):
      if len(block_data) < 4:
        raise ValueError('Layer section divider is incomplete.')
      section_type = struct.unpack_from('<I', block_data)[0]
    elif key in (b'vmsk', b'vsms'):
      parsed_paths = parse_vector_mask(block_data)
      if parsed_paths and (key == b'vmsk' or not vector_paths):
        vector_paths = parsed_paths

  return name, vector_paths, layer_color, section_type


def parse_unicode_layer_name(data: bytes):
  if len(data) < 4:
    raise ValueError('Layer name is incomplete.')
  character_count = struct.unpack_from('<I', data)[0]
  name_end = 4 + character_count * 2
  if name_end > len(data):
    raise ValueError('Layer name is incomplete.')
  return data[4:name_end].decode('utf-16-le')


def parse_layer_color(data: bytes):
  if b'CBGR' not in data:
    return None

  channel_keys = (b'  dR', b' nrG', b'  lB')
  channels = []
  for key in channel_keys:
    offset = data.find(key + b'buod')
    if offset < 0 or offset + 16 > len(data):
      raise ValueError('Layer color is incomplete.')
    value = struct.unpack_from('<d', data, offset + 8)[0]
    if not 0 <= value <= 255:
      raise ValueError('Layer color is out of range.')
    channels.append(round(value))

  return f'#{channels[0]:02x}{channels[1]:02x}{channels[2]:02x}'


def parse_vector_mask(data: bytes):
  if len(data) < 8:
    raise ValueError('Mask is incomplete.')
  version, _ = struct.unpack_from('<II', data)
  if version != 3:
    raise ValueError(f'Unsupported Mask version: {version}.')

  subpaths = []
  offset = 8
  while offset + 26 <= len(data):
    selector = struct.unpack_from('<H', data, offset)[0]
    record = data[offset + 2 : offset + 26]
    offset += 26

    if selector in (6, 7, 8):
      continue
    if selector not in (0, 3):
      raise ValueError(f'Unsupported Path record: {selector}.')

    knot_count = struct.unpack_from('<H', record)[0]
    knots = []
    for _ in range(knot_count):
      if offset + 26 > len(data):
        raise ValueError('Path is incomplete.')
      knot_selector = struct.unpack_from('<H', data, offset)[0]
      knot_data = data[offset + 2 : offset + 26]
      offset += 26
      valid_selectors = (1, 2) if selector == 0 else (4, 5)
      if knot_selector not in valid_selectors:
        raise ValueError('Path has an invalid knot.')
      values = struct.unpack('<6i', knot_data)
      knots.append(tuple(value / 0x01000000 for value in values))
    if knots:
      subpaths.append((selector == 0, knots))

  return subpaths


def format_svg_subpath(is_closed: bool, knots, width: int, height: int):
  if not knots:
    return []

  def point(y: float, x: float):
    return f'{format_number(x * width)} {format_number(y * height)}'

  commands = [f'M {point(*knots[0][2:4])}']
  segment_count = len(knots) if is_closed else len(knots) - 1
  for index in range(segment_count):
    current = knots[index]
    following = knots[(index + 1) % len(knots)]
    commands.append(
      'C '
      f'{point(*current[4:6])} '
      f'{point(*following[0:2])} '
      f'{point(*following[2:4])}'
    )
  if is_closed:
    commands.append('Z')
  return commands


def format_number(value: float):
  return f'{value:.6f}'.rstrip('0').rstrip('.') or '0'
