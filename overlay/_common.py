import os
import sys
import tkinter

from PIL import Image, ImageTk
from enum import Enum
from functools import partial
from mtlogger import logger


class Anchor(Enum):
  TOP_LEFT = (0, 0)
  TOP_CENTER = (0.5, 0)
  TOP_RIGHT = (1, 0)
  CENTER_LEFT = (0, 0.5)
  CENTER_CENTER = (0.5, 0.5)
  CENTER_RIGHT = (1, 0.5)
  BOTTOM_LEFT = (0, 1)
  BOTTOM_CENTER = (0.5, 1)
  BOTTOM_RIGHT = (1, 1)


def run_overlay(
  default_image_path,
  draggable=True,
  hide_on_key_press=True,
  x_offset=None,
  y_offset=None,
  anchor=Anchor.CENTER_CENTER,
):
  if len(sys.argv) > 1:
    image_path = sys.argv[1]
  else:
    image_path = default_image_path

  if not os.path.isfile(image_path):
    logger.error(f'File "{image_path}" does not exist')
    sys.exit(1)

  root = tkinter.Tk()
  root.overrideredirect(True)
  root.attributes('-topmost', True)
  root.wm_attributes('-transparentcolor', 'magenta')
  screen_width = root.winfo_screenwidth()
  screen_height = root.winfo_screenheight()

  image = Image.open(image_path).convert('RGBA')
  photo_image = ImageTk.PhotoImage(image)
  width, height = image.size
  anchor_x, anchor_y = anchor.value

  start_x = (screen_width - width) * anchor_x
  start_y = (screen_height - height) * anchor_y
  start_x += (x_offset or 0) * (-1 if anchor_x == 1 else 1)
  start_y += (y_offset or 0) * (-1 if anchor_y == 1 else 1)
  set_root_geometry(root, width, height, start_x, start_y)

  canvas = tkinter.Canvas(
    root, width=width, height=height, highlightthickness=0, bd=0, bg='magenta'
  )
  canvas.pack()
  canvas.create_image(0, 0, anchor='nw', image=photo_image)

  root.lift()

  if hide_on_key_press:
    bind_hide_on_key(root)

  if draggable:
    canvas.bind('<B1-Motion>', partial(drag_root, root))
    canvas.bind('<Button-1>', partial(start_root_drag, root))
    canvas.bind(
      '<Double-Button-1>',
      partial(reset_root_position, root, width, height, start_x, start_y),
    )

  canvas.bind('<Button-2>', partial(destroy_root, root))

  root.bind('<Escape>', partial(destroy_root, root))

  root.mainloop()


def start_root_drag(root, ev):
  show_root(root)
  root.x_offset = ev.x
  root.y_offset = ev.y


def drag_root(root, _=None):
  x = root.winfo_pointerx() - root.x_offset
  y = root.winfo_pointery() - root.y_offset
  set_root_geometry(root, root.winfo_width(), root.winfo_height(), x, y)


def reset_root_position(root, width, height, x, y, _=None):
  set_root_geometry(root, width, height, x, y)


def set_root_geometry(root, width, height, x, y):
  screen_width = root.winfo_screenwidth()
  screen_height = root.winfo_screenheight()
  x = x if x >= 0 else x - screen_width + width
  y = y if y >= 0 else y - screen_height + height
  root.geometry(f'{width}x{height}{int(x):+}{int(y):+}')


def hide_root(root, _=None):
  root.attributes('-alpha', 0.0)


def show_root(root, _=None):
  root.attributes('-alpha', 1.0)


def destroy_root(root, _=None):
  root.destroy()


def bind_hide_on_key(root, key='Control_L'):
  root.bind(f'<KeyPress-{key}>', partial(hide_root, root))
  root.bind(f'<KeyRelease-{key}>', partial(show_root, root))
