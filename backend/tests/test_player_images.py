from io import BytesIO
import urllib.error
import urllib.parse

import pytest
from PIL import Image

from app.core.config import settings
from app.api.routes import system
from app.engines.player_engine import player_images


_png_buffer = BytesIO()
Image.new("RGB", (768, 768), (80, 90, 100)).save(_png_buffer, format="PNG")
PNG_DATA = _png_buffer.getvalue()


class FakeHeaders:
    def get_content_type(self):
        return "image/png"


class FakeResponse:
    headers = FakeHeaders()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self, size: int) -> bytes:
        return PNG_DATA


def test_generate_player_portrait_image_persists_and_reuses_image(tmp_path, monkeypatch):
    calls = []

    def fake_urlopen(request, timeout):
        calls.append((request, timeout))
        return FakeResponse()

    monkeypatch.setattr(settings, "pollinations_api_key", "test-api-key")
    monkeypatch.setattr(player_images.urllib.request, "urlopen", fake_urlopen)

    portrait_url = player_images.generate_player_portrait_image(
        tmp_path, 42, "Ari", "Silva", 24, "Brazil", "Striker", organisation_id=7
    )
    reused_url = player_images.generate_player_portrait_image(
        tmp_path, 42, "Ari", "Silva", 24, "Brazil", "Striker", organisation_id=7
    )

    assert portrait_url == "/api/players/42/portrait"
    assert reused_url == portrait_url
    with Image.open(tmp_path / "42.png") as image:
        assert image.size == (476, 476)
    assert len(calls) == 1
    request, timeout = calls[0]
    assert request.get_header("Authorization") == "Bearer test-api-key"
    assert timeout == 180
    query = urllib.parse.parse_qs(urllib.parse.urlparse(request.full_url).query)
    prompt = urllib.parse.unquote(urllib.parse.urlparse(request.full_url).path.rsplit("/", 1)[1])
    assert query["model"] == ["black-forest-labs/flux.1-schnell"]
    assert query["seed"] == ["42"]
    assert "Ari Silva" in prompt
    assert "Brazil" in prompt
    assert "Striker" in prompt
    assert "portrait identity key 42" in prompt
    assert "No logos" in prompt


def test_portrait_prompts_vary_for_1000_players():
    prompts = [
        player_images.player_portrait_prompt(
            player_id,
            "Ari",
            "Silva",
            24,
            "Brazil",
            "Striker",
        )
        for player_id in range(1, 1001)
    ]

    appearances = {
        prompt.split("Distinct identity details: ", 1)[1].split(". Preserve", 1)[0]
        for prompt in prompts
    }
    assert len(set(prompts)) == 1000
    assert len(appearances) > 990
    assert all("Photorealistic professional football scouting portrait" in prompt for prompt in prompts)


def test_players_in_same_organisation_share_kit_palette():
    first = player_images.player_portrait_prompt(
        1, "Ari", "Silva", 24, "Brazil", "Striker", 7, "round-blue"
    )
    second = player_images.player_portrait_prompt(
        2, "Bo", "Costa", 25, "Portugal", "Midfielder", 7, "round-blue"
    )

    assert "#3478C8" in first
    assert "#3478C8" in second
    assert "#102F5A" in first
    assert "#102F5A" in second


def test_portrait_crop_keeps_head_and_shoulder_frame_square():
    cropped = player_images._crop_portrait_without_kit_marks(PNG_DATA, "PNG")

    with Image.open(BytesIO(cropped)) as image:
        assert image.size == (476, 476)


def test_ensure_player_portrait_creates_a_fallback_image_for_missing_players(tmp_path):
    portrait_url = player_images.ensure_player_portrait(
        tmp_path, 31, "Ada", "Okafor", "Nigeria", "CM"
    )

    fallback = tmp_path / "31.svg"
    assert portrait_url == "/api/players/31/portrait"
    assert fallback.is_file()
    content = fallback.read_text(encoding="utf-8")
    assert '<svg' in content
    assert 'aria-label="Ada Okafor"' in content
    assert 'AO · CM' in content


def test_ensure_player_portrait_preserves_existing_ai_portrait(tmp_path):
    existing = tmp_path / "32.png"
    existing.write_bytes(PNG_DATA)

    player_images.ensure_player_portrait(
        tmp_path, 32, "Sam", "Reed", "England", "GK"
    )

    assert existing.read_bytes() == PNG_DATA
    assert not (tmp_path / "32.svg").exists()


def test_rate_limit_retries_without_overwriting_existing_portrait(tmp_path, monkeypatch):
    existing = tmp_path / "42.png"
    existing.write_bytes(b"approved image")
    calls = []

    def fake_urlopen(request, timeout):
        calls.append(request)
        raise urllib.error.HTTPError(
            request.full_url, 429, "Too Many Requests", {"Retry-After": "0"}, None
        )

    monkeypatch.setattr(settings, "pollinations_api_key", "test-api-key")
    monkeypatch.setattr(player_images.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(player_images.time, "sleep", lambda _: None)

    with pytest.raises(RuntimeError, match="HTTP 429"):
        player_images.generate_player_portrait_image(
            tmp_path, 42, "Ari", "Silva", 24, "Brazil", "Striker", force=True
        )

    assert len(calls) == 3
    assert existing.read_bytes() == b"approved image"


def test_generate_player_portrait_image_requires_api_key(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "pollinations_api_key", None)

    with pytest.raises(RuntimeError, match="POLLINATIONS_API_KEY"):
        player_images.generate_player_portrait_image(
            tmp_path, 1, "Ari", "Silva", 24, "Brazil", "Striker"
        )


def test_admin_portrait_batch_requires_provider_key(monkeypatch):
    from fastapi import HTTPException

    monkeypatch.setattr(system, "pollinations_api_configured", lambda: False)

    with pytest.raises(HTTPException) as error:
        import asyncio
        asyncio.run(system.admin_generate_missing_portraits(db=None, identity={"role": "admin"}))

    assert error.value.status_code == 503
    assert "POLLINATIONS_API_KEY" in error.value.detail
