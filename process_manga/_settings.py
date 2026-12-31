# format
OUTPUT_FORMAT = 'WEBP'
OUTPUT_EXTENSION = OUTPUT_FORMAT.lower()
OUTPUT_QUALITY = 80

# Method | Speed        | Size
# -------|--------------|--------------
# 0      | ~54% faster  | ~29% larger
# 1      | ~52% faster  | ~22% larger
# 2      | ~44% faster  | ~3% larger
# 3      |  Baseline    |  Baseline
# 4      |  ~4% slower  | ~Unchanged
# 5      |  ~9% slower  | ~Unchanged
# 6      | ~20% slower  | ~Unchanged
WEBP_METHOD = 2

# size
LONG_STRIP_ASPECT_RATIO = 5 / 8
DEVICE_HEIGHT = 1920
DEVICE_WIDTH = 1200
DEVICE_SCALE = 3 / 2
MAX_HEIGHT = int(DEVICE_HEIGHT / DEVICE_SCALE)
MAX_WIDTH = int(DEVICE_WIDTH / DEVICE_SCALE)
MAX_PAGE_ASPECT_RATIO = 1 / 5

# color
BLACK_THRESHOLD = 8
WHITE_THRESHOLD = 248
GRAYSCALE_TOLERANCE = 16
