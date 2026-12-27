"""Run with python tests/test_api.py after installing httpx."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx

from profilelab.main import app, web

async def test():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        for url in ["/", "/assets/app.js", "/assets/style.css"]:
            assert (await client.get(url)).status_code == 200
        async def send(body, mime="text/plain"):
            return await client.post("/api/parse", content=body, headers={"content-type": mime})

        sample = (web / "app.js").read_text(encoding="utf8").split("`")[1]
        response = await send(sample)
        p = response.json()
        assert p["full_name"] == "Nour Ali" and len(p["experience"]) == 2
        assert p["education"][0]["year"] == 2025 and "SQL" in p["skills"]
        cv = await send("Ali Hassan\nali@example.com\nSkills\nPython, SQL\nEducation\nCairo University 2024\nBSc CS")
        assert cv.json()["education"][0]["degree"] == "BSc CS"
        for invalid in ["", "missing email", "Ali a@example.org\nEducation: unknown"]:
            assert (await send(invalid)).status_code == 422
        assert (await send(b"bad", "application/pdf")).status_code == 422
        assert (await send("x"*100001)).status_code == 413
        assert (await send("x", "image/png")).status_code == 415
        print("Passed assets, sample, section CV, invalid inputs, size and media checks.")

if __name__ == "__main__":
    asyncio.run(test())
