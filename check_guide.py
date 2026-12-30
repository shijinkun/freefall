"""Offline reproduction of Freefall #3262 with the repository's scripted client."""
import asyncio
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path("tests").resolve()))
from freefall.providers.fake import FakeProvider
from test_draw import client, answer_all
from test_elements import SEARCH, payload
from test_server import frame, send, until


async def check(label):
    final = "Use the highlighted control to choose which rows to display."
    answer = "Compare the totals for each month. " * 18 + final
    lines = [f'answer "{answer}"', f'point #2 "{label}"']
    planner = FakeProvider(script=["\n".join(lines) + "\n", 'say "Next step."\n'])
    with patch("freefall.server.session.get_provider", return_value=planner):
        async with client() as (ws, session):
            await send(ws, "ax.elements", **payload(SEARCH))
            await send(ws, "input.text.append", text="Explain this report", spoken=True)
            assert await answer_all(ws, 2) == lines
            await until(ws, "task.updated", state="done")
            print(f"Client acknowledged {len(answer)} characters and {lines[1]}")
            shown = session.guide_history[-1][1]
            await ws.send(frame(18, "blue"))
            await send(ws, "media.frame.meta", seq=18, display=7)
            await send(ws, "ax.elements", **payload(dict(SEARCH, title="Settings"), table="t2", seq=18))
            await send(ws, "input.text.append", text="What was the label?", spoken=True)
            await answer_all(ws, 1)
            await until(ws, "task.updated", state="done")
            prompt = planner.calls[1]["messages"][1].content
            assert shown in prompt and "Settings" in prompt and not session.acted
            print(f"Next prompt | label={label in shown} | final instruction={final in shown} | "
                  f"omission marked={'omitted' in shown} | length={len(shown)}")


async def main():
    print('Guide follow-up after #2 changes to Settings | synthetic frames, scripted planner')
    for label in ("Filters", "Columns"):
        await check(label)


asyncio.run(main())
