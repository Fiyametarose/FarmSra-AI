"""Shared, in-memory image factory; no database or storage side effects."""
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image


def image_upload(image_format="PNG", size=(20, 20), name="leaf.png"):
    content = BytesIO()
    Image.new("RGB", size, "green").save(content, image_format)
    return SimpleUploadedFile(name, content.getvalue(), content_type=f"image/{image_format.lower()}")
