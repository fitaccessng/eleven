import hashlib
import html
import io
import os
import random
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from app.core.config import settings


SKIN_TONES = ("#70432B", "#9A6548", "#C98D65", "#E0B58D", "#F1CDA9")
HAIR_COLORS = ("#17120F", "#3A250F", "#6A4A31", "#A36A3F", "#D8C5A3")
SHIRT_COLORS = ("#21C76A", "#2D65A8", "#C84A4A", "#D2A53C", "#7A4DB3")
_generation_locks: dict[Path, threading.Lock] = {}
_generation_locks_guard = threading.Lock()
_IMAGE_TYPES = {
    "image/jpeg": ("jpeg", b"\xff\xd8\xff"),
    "image/png": ("png", b"\x89PNG\r\n\x1a\n"),
    "image/webp": ("webp", b"RIFF"),
}
_ORGANISATION_KIT_PALETTES = {
    "shield-green": ("#21C76A", "#063B25", "#F4C542"),
    "round-blue": ("#3478C8", "#102F5A", "#F4C542"),
    "classic-red": ("#C84A4A", "#681E2A", "#E4BD69"),
    "gold-star": ("#D2A53C", "#49351A", "#F8F3DE"),
}
_RETRYABLE_STATUSES = {429, 500, 502, 503, 504}


def pollinations_api_configured() -> bool:
    return bool(settings.pollinations_api_key and settings.pollinations_api_key.strip())


def _crop_portrait_without_kit_marks(image_data: bytes, image_format: str) -> bytes:
    try:
        with Image.open(io.BytesIO(image_data)) as image:
            image.load()
            width, height = image.size
            crop_size = min(width, int(height * 0.62))
            if crop_size < 1:
                raise RuntimeError("Pollinations returned an empty player portrait")
            left = (width - crop_size) // 2
            portrait = image.crop((left, 0, left + crop_size, crop_size))
            if image_format == "JPEG":
                portrait = portrait.convert("RGB")
            output = io.BytesIO()
            if image_format == "PNG":
                portrait.save(output, format=image_format, optimize=True)
            else:
                portrait.save(output, format=image_format, quality=92)
            return output.getvalue()
    except (UnidentifiedImageError, OSError) as exc:
        raise RuntimeError("Pollinations returned invalid image data") from exc


def ensure_player_portrait(output_dir: Path, player_id: int, first_name: str,
                          last_name: str, nationality: str, position: str) -> str:
    output_dir.mkdir(parents=True, exist_ok=True)
    if any(
        (output_dir / f"{player_id}.{extension}").is_file()
        for extension in ("png", "jpeg", "webp", "svg")
    ):
        return player_portrait_url(player_id)

    identity = hashlib.sha256(f"elevenquest-fallback-{player_id}".encode()).digest()
    primary = f"#{identity[0]:02x}{identity[1]:02x}{identity[2]:02x}"
    secondary = f"#{identity[3]:02x}{identity[4]:02x}{identity[5]:02x}"
    initials = html.escape(f"{first_name[:1]}{last_name[:1]}".upper())
    accessible_name = html.escape(f"{first_name} {last_name}")
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 500" role="img" aria-label="{accessible_name}">
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#172522"/><stop offset="1" stop-color="#0b1216"/></linearGradient>
  <linearGradient id="kit" x1="0" y1="0" x2="1" y2="1"><stop stop-color="{primary}"/><stop offset="1" stop-color="{secondary}"/></linearGradient>
  <radialGradient id="light"><stop stop-color="#dce8d2" stop-opacity=".18"/><stop offset="1" stop-color="#dce8d2" stop-opacity="0"/></radialGradient>
</defs>
<rect width="400" height="500" fill="url(#bg)"/>
<circle cx="200" cy="170" r="165" fill="url(#light)"/>
<path d="M56 500c7-99 38-164 94-194l50 26 50-26c56 30 87 95 94 194z" fill="url(#kit)"/>
<path d="M150 304l50 45 50-45-18-20h-64z" fill="#d4aa88"/>
<ellipse cx="200" cy="185" rx="74" ry="91" fill="#b9825f"/>
<path d="M127 177c2-66 37-104 82-104 47 0 79 41 75 102-17-12-29-34-34-52-28 25-71 38-123 36z" fill="#211915"/>
<path d="M128 184c-13 9-17 31-4 42l13 6m135-48c13 9 17 31 4 42l-13 6" fill="#a96e50"/>
<ellipse cx="173" cy="185" rx="6" ry="4" fill="#211915"/><ellipse cx="227" cy="185" rx="6" ry="4" fill="#211915"/>
<path d="M187 224q13 9 26 0" fill="none" stroke="#714335" stroke-width="4" stroke-linecap="round"/>
<path d="M166 282h68l16 22-50 45-50-45z" fill="#d6b08e"/>
<path d="M56 500c8-92 35-151 83-184l61 62 61-62c48 33 75 92 83 184z" fill="url(#kit)"/>
<path d="M175 353l25 24 25-24-25-20z" fill="#f3f0e2" fill-opacity=".92"/>
<path d="M85 500l22-129 43 21-12 108m177 0-22-129-43 21 12 108" fill="#07110d" fill-opacity=".45"/>
<rect x="18" y="18" width="364" height="464" rx="18" fill="none" stroke="#ffffff" stroke-opacity=".09"/>
<text x="200" y="460" text-anchor="middle" fill="#f3f0e2" fill-opacity=".72" font-family="sans-serif" font-size="12" font-weight="700" letter-spacing="3">{initials} · {html.escape(position.upper())}</text>
</svg>'''
    image_path = output_dir / f"{player_id}.svg"
    temporary_path = output_dir / f".{player_id}.svg.tmp"
    temporary_path.write_text(svg, encoding="utf-8")
    os.replace(temporary_path, image_path)
    return player_portrait_url(player_id)
def player_portrait_prompt(
    player_id: int,
    first_name: str,
    last_name: str,
    age: int,
    nationality: str,
    position: str,
    organisation_id: int | None = None,
    organisation_crest_style: str | None = None,
) -> str:
    identity = hashlib.sha256(f"elevenquest-player-{player_id}".encode()).digest()
    kit_identity = hashlib.sha256(
        f"elevenquest-organisation-{organisation_id if organisation_id is not None else player_id}".encode()
    ).digest()
    appearance = random.Random(int.from_bytes(identity, "big"))
    palette = _ORGANISATION_KIT_PALETTES.get(organisation_crest_style or "")
    color_one = palette[0] if palette else f"#{kit_identity[0]:02x}{kit_identity[1]:02x}{kit_identity[2]:02x}"
    color_two = palette[1] if palette else f"#{kit_identity[3]:02x}{kit_identity[4]:02x}{kit_identity[5]:02x}"
    trim_color = palette[2] if palette else f"#{kit_identity[6]:02x}{kit_identity[7]:02x}{kit_identity[8]:02x}"
    kit_patterns = (
        "fine vertical pinstripes",
        "a bold diagonal sash",
        "subtle tonal hoops",
        "a clean half-and-half panel",
        "narrow geometric chest bands",
        "a restrained lightning motif",
        "a classic solid body with contrasting sleeves",
        "a modern offset chevron",
    )
    face_shapes = (
        "a long narrow face with a defined jaw",
        "a broad softly squared face",
        "an oval face with high cheekbones",
        "a rounded face with a gentle chin",
        "a sharply angular face",
        "a heart-shaped face with a tapered jaw",
        "a wide face with pronounced cheekbones",
        "a lean face with a long chin",
    )
    complexions = (
        "deep brown",
        "rich dark brown",
        "warm medium brown",
        "golden olive",
        "light olive",
        "warm tan",
        "medium beige",
        "light peach",
    )
    eye_colors = ("dark brown", "amber brown", "hazel", "green", "blue", "gray")
    hairstyles = (
        "short tight curls with a low fade",
        "wavy medium-length hair swept back",
        "close-cropped coiled hair",
        "a textured crop with a subtle taper",
        "short straight hair with a side part",
        "dense natural curls with a clean neckline",
        "a neat buzz cut",
        "thick loose curls swept to one side",
        "shoulder-length tied-back curls",
        "a short afro with softly faded sides",
    )
    hair_colors = ("black", "dark brown", "chestnut brown", "auburn", "sandy brown", "dark blond")
    facial_hair = (
        "clean-shaven",
        "a light natural moustache",
        "short even stubble",
        "a neatly trimmed short beard",
        "a narrow moustache and small goatee",
        "a close-cropped full beard",
        "a subtle soul patch with light jaw stubble",
    )
    distinguishing_features = (
        "a small natural freckle cluster across the nose",
        "a faint eyebrow scar",
        "subtle dimples",
        "a slightly prominent nose bridge",
        "a softly cleft chin",
        "naturally thick eyebrows",
        "a small birthmark near the temple",
        "an even, unmarked complexion",
    )
    kit_pattern = kit_patterns[identity[9] % len(kit_patterns)]

    return (
        "CRITICAL KIT RULE: the entire shirt is fictional and completely unbranded. "
        "No logos, emblems, crests, badges, sponsors, text, numbers or recognizable marks "
        "anywhere on the shirt; both chest panels show only the described abstract fabric "
        "pattern. Do not imitate any real team or sportswear brand. "
        "Photorealistic professional football scouting portrait, square crop, chest-up, "
        "one fictional adult athlete centered and looking directly into the camera. "
        f"Player identity: {first_name} {last_name}, age {age}, nationality and country "
        f"of origin {nationality}, playing position {position}. This is a newly invented "
        f"person with portrait identity key {player_id}, not a real person or celebrity. "
        "Distinct identity "
        f"details: {appearance.choice(face_shapes)}, {appearance.choice(complexions)} "
        f"skin, {appearance.choice(eye_colors)} eyes, {appearance.choice(hairstyles)} "
        f"with {appearance.choice(hair_colors)} hair, {appearance.choice(facial_hair)}, "
        f"and {appearance.choice(distinguishing_features)}. Preserve realistic human "
        "facial proportions, pores and fine skin texture, a believable athletic build, "
        "natural expression and professional editorial sports photography. Use soft "
        "even studio lighting, a pale cool-neutral softly blurred stadium background "
        "and crisp focus on the face, matching the polished quality of a professional "
        "football player media-day portrait. Wear a fictional football jersey with "
        f"{kit_pattern}, primary color {color_one}, secondary color {color_two}, and "
        f"fine trim {trim_color}. The palette is unique to this player's organisation "
        "and should be consistent for players from the same organisation. Keep the front "
        "of the jersey visibly plain apart from abstract color blocking. Use no logos, "
        "crests, badges, sponsors, lettering, numbers, trademarks, real club designs, "
        "watermarks, frames, collages or extra people."
    )


def generate_player_portrait_image(
    output_dir: Path,
    player_id: int,
    first_name: str,
    last_name: str,
    age: int,
    nationality: str,
    position: str,
    organisation_id: int | None = None,
    organisation_crest_style: str | None = None,
    force: bool = False,
) -> str:
    api_key = settings.pollinations_api_key.strip() if settings.pollinations_api_key else None
    if not api_key:
        raise RuntimeError("POLLINATIONS_API_KEY must be configured to generate player portraits")

    output_dir.mkdir(parents=True, exist_ok=True)
    with _generation_locks_guard:
        lock = _generation_locks.setdefault(output_dir / f"{player_id}.lock", threading.Lock())

    with lock:
        image_paths = [
            output_dir / f"{player_id}.{extension}"
            for extension, _ in _IMAGE_TYPES.values()
        ]
        existing_image = next((path for path in image_paths if path.is_file()), None)
        if existing_image is not None and not force:
            return player_portrait_url(player_id)

        prompt = player_portrait_prompt(
            player_id,
            first_name,
            last_name,
            age,
            nationality,
            position,
            organisation_id,
            organisation_crest_style,
        )
        query = urllib.parse.urlencode({
            "model": settings.pollinations_image_model,
            "width": 768,
            "height": 1024,
            "seed": player_id,
            "nologo": "true",
            "enhance": "false",
        })
        url = f"https://gen.pollinations.ai/image/{urllib.parse.quote(prompt, safe='')}?{query}"
        request = urllib.request.Request(
            url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Accept": "image/png,image/jpeg,image/webp",
                "User-Agent": "ELEVENQUEST/1.0",
            },
        )
        response_data: bytes | None = None
        image_extension: str | None = None
        last_error: str | None = None
        for attempt in range(3):
            wait_seconds = 2 ** attempt
            try:
                with urllib.request.urlopen(request, timeout=180) as response:
                    content_type = response.headers.get_content_type()
                    image_type = _IMAGE_TYPES.get(content_type)
                    if image_type is None:
                        raise RuntimeError(
                            f"Pollinations returned unsupported content type for player {player_id}"
                        )
                    response_data = response.read(20_000_001)
                    if len(response_data) > 20_000_000:
                        raise RuntimeError(f"Pollinations image is too large for player {player_id}")
                    image_extension, signature = image_type
                    if not response_data.startswith(signature):
                        raise RuntimeError(
                            f"Pollinations returned invalid image data for player {player_id}"
                        )
                    if content_type == "image/webp" and response_data[8:12] != b"WEBP":
                        raise RuntimeError(
                            f"Pollinations returned invalid image data for player {player_id}"
                        )
                break
            except urllib.error.HTTPError as exc:
                if exc.code not in _RETRYABLE_STATUSES:
                    if exc.code == 401:
                        raise RuntimeError("Pollinations rejected the API key (HTTP 401)") from exc
                    if exc.code == 402:
                        raise RuntimeError("Pollinations account has insufficient image-generation credits") from exc
                    raise RuntimeError(
                        f"Pollinations image generation failed with HTTP {exc.code}"
                    ) from exc
                retry_after = exc.headers.get("Retry-After")
                if retry_after and retry_after.isdigit():
                    wait_seconds = min(int(retry_after), 60)
                last_error = f"Pollinations is rate limited or temporarily unavailable (HTTP {exc.code})"
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                last_error = "Pollinations image request failed due to a network error"
                if attempt == 2:
                    raise RuntimeError(f"{last_error} for player {player_id}") from exc

            if attempt < 2:
                time.sleep(wait_seconds)

        if response_data is None or image_extension is None:
            raise RuntimeError(f"{last_error or 'Pollinations image request failed'} for player {player_id}")

        image_format = {"jpeg": "JPEG", "png": "PNG", "webp": "WEBP"}[image_extension]
        response_data = _crop_portrait_without_kit_marks(response_data, image_format)
        image_path = output_dir / f"{player_id}.{image_extension}"
        temporary_path = output_dir / f".{player_id}.{image_extension}.tmp"
        try:
            temporary_path.write_bytes(response_data)
            os.replace(temporary_path, image_path)
        finally:
            temporary_path.unlink(missing_ok=True)

        if existing_image is not None and existing_image != image_path:
            existing_image.unlink(missing_ok=True)
        return player_portrait_url(player_id)


def player_portrait_url(player_id: int) -> str:
    return f"/api/players/{player_id}/portrait"
