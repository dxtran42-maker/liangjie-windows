"""Text to speech through Microsoft Edge's online voices (edge-tts), cached on disk.

When the voice service can't be reached the server answers 503 and the app
falls back to the Windows voice on the PC (spec rule: local fallbacks).
"""

import asyncio
import hashlib
from collections.abc import Awaitable, Callable
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query, Request, status
from fastapi.responses import FileResponse

from ..deps import UserDep

router = APIRouter(tags=["audio"])

VOICES = {
    "female": "zh-CN-XiaoxiaoNeural",
    "male": "zh-CN-YunxiNeural",
}
Synthesizer = Callable[[str, str, str, Path], Awaitable[None]]


async def edge_synthesize(text: str, voice: str, rate: str, target: Path) -> None:
    import edge_tts  # imported here so the server starts even without it

    await edge_tts.Communicate(text, voice, rate=rate).save(str(target))


@router.get("/tts", response_class=FileResponse, responses={200: {"content": {"audio/mpeg": {}}}})
async def tts(
    request: Request,
    _: UserDep,
    text: str = Query(min_length=1, max_length=500),
    voice: str = Query("female", pattern="^(female|male)$"),
    speed: str = Query("normal", pattern="^(slow|normal)$"),
) -> FileResponse:
    rate = "-30%" if speed == "slow" else "+0%"
    folder: Path = request.app.state.settings.resolved_data_dir() / "tts-cache"
    folder.mkdir(exist_ok=True)
    key = hashlib.sha256(f"{VOICES[voice]}|{rate}|{text}".encode()).hexdigest()[:32]
    target = folder / f"{key}.mp3"
    if not target.exists() or target.stat().st_size == 0:
        partial = target.with_suffix(".part")
        synthesize: Synthesizer = getattr(request.app.state, "synthesizer", edge_synthesize)
        try:
            await asyncio.wait_for(synthesize(text, VOICES[voice], rate, partial), timeout=15)
            partial.replace(target)
        except Exception as error:  # noqa: BLE001 - any failure means "use the local voice"
            partial.unlink(missing_ok=True)
            raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail="The online voice is not available right now.") from error
    return FileResponse(target, media_type="audio/mpeg", headers={"Cache-Control": "private, max-age=31536000"})
