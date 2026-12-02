MAX_PARAMETER_VALUE = 1_000_000
POPULAR_CATEGORY_MINIMUM = 2

MAX_IMAGE_SIZE_MB = 5
MAX_IMAGE_SIZE_BYTES = MAX_IMAGE_SIZE_MB * 1024 * 1024
IMAGE_FORMATS = {
    "JPEG": ("JPEG", "image/jpeg"),
    "PNG": ("PNG", "image/png"),
    "WEBP": ("WebP", "image/webp"),
}
IMAGE_FORMAT_NAMES = ", ".join(label for label, _ in IMAGE_FORMATS.values())
IMAGE_ACCEPT = ",".join(mime for _, mime in IMAGE_FORMATS.values())
