"""Reproduce #3325 with the real Session fallback and synthetic model metadata."""
import asyncio
from tempfile import TemporaryDirectory
from unittest.mock import patch

from freefall.audio import local_speech
from freefall.config import Config
from freefall.server.session import Session

READY = {"canary:180m-flash", "whisper:small", "whisper:turbo"}


async def check():
    print("Offline test | local models:", ", ".join(sorted(READY)))
    print("Speech service unavailable | synthetic PCM | no microphone or network")
    print("Language   Model receiving audio   Hint")
    for language in ("zh-CN", "ja-JP", "fr-CA", "yue", "auto"):
        session = Session(Config(stt="off", stt_language=language))
        try:
            selected = await session.transcribe(b"\x00\x01" * 24000)
            print(f"{language:<10} {selected}")
        finally:
            await session.close()


def record(spec, pcm, rate, code):
    return f"{spec:<23} {code or 'auto'}"


with (
    TemporaryDirectory() as folder,
    patch.dict("os.environ", FREEFALL_MODELS_DIR=folder),
    patch.object(local_speech, "problem", lambda spec: None if spec in READY else "missing"),
    patch.object(local_speech, "_run", record),
):
    for spec, source in [
        ("whisper:small", '{"<|zh|>":1,"<|ja|>":2,"<|fr|>":3}'),
        ("whisper:turbo", '{"<|zh|>":1,"<|ja|>":2,"<|yue|>":3}'),
    ]:
        path = local_speech.model_dir(spec)
        path.mkdir(parents=True)
        (path / "added_tokens.json").write_text(source, encoding="utf-8")
    asyncio.run(check())
