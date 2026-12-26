import io
from pathlib import Path

import pytest
from PIL import Image

from app.platforms.media import (
    UnsupportedMediaError,
    prepare_media,
)


def test_text_file_is_extracted_as_untrusted_content():
    parts, description = prepare_media("notes.txt", b"hello from file")

    assert description == "فایل متنی"
    assert parts[0]["type"] == "text"
    assert "hello from file" in parts[0]["text"]
    assert "غیرقابل‌اعتماد" in parts[0]["text"]


def test_image_file_becomes_openrouter_image_part():
    image = Image.new("RGB", (20, 20), (20, 80, 120))
    output = io.BytesIO()
    image.save(output, format="PNG")

    parts, description = prepare_media("photo.png", output.getvalue())

    assert description == "تصویر"
    assert parts[0]["type"] == "image_url"
    assert parts[0]["image_url"]["url"].startswith("data:image/jpeg;base64,")


def test_gif_is_reduced_to_a_bounded_set_of_frames():
    output = io.BytesIO()
    frames = [Image.new("RGB", (12, 12), (index * 20, 0, 0)) for index in range(12)]
    frames[0].save(
        output,
        format="GIF",
        save_all=True,
        append_images=frames[1:],
        duration=100,
        loop=0,
    )

    parts, description = prepare_media("clip.gif", output.getvalue())

    assert description == "تصویر متحرک (فریم‌های منتخب)"
    assert len([part for part in parts if part["type"] == "image_url"]) <= 6


def test_video_is_rejected_when_ffmpeg_cannot_decode_it():
    with pytest.raises(UnsupportedMediaError, match="استخراج فریم"):
        prepare_media("clip.mp4", b"not a video")


def test_video_frame_sampling_is_bounded(monkeypatch, tmp_path):
    import imageio_ffmpeg
    import app.platforms.media as media_module

    monkeypatch.setattr(imageio_ffmpeg, "get_ffmpeg_exe", lambda: "ffmpeg")

    def fake_run(command, **kwargs):
        output_path = Path(command[-1]).parent / "frame-01.jpg"
        image = Image.new("RGB", (16, 16), (40, 90, 130))
        image.save(output_path, format="JPEG")
        return type("Result", (), {"returncode": 0})()

    monkeypatch.setattr(media_module.subprocess, "run", fake_run)
    parts, description = prepare_media("clip.mp4", b"fake video bytes")

    assert description == "ویدئو (فریم‌های منتخب)"
    assert any(part["type"] == "image_url" for part in parts)
    assert "۳۰ ثانیه" in parts[0]["text"]


def test_oversized_file_is_rejected_before_parsing():
    with pytest.raises(UnsupportedMediaError, match="۸ مگابایت"):
        prepare_media("notes.txt", b"x" * (8 * 1024 * 1024 + 1))
