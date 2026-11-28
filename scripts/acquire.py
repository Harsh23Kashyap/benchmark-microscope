"""Acquire the official safe-format response release with byte/hash checks."""

from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path
import time
import requests

ROOT = Path(__file__).resolve().parents[1]
REVISION = "37bbf277ba9df78da4497b3d8fb0fb03809881e1"
SIZE = 506_701_144
SHA256 = "01006b4ecbdb98ee2f3b6906caa81eaf188ea89efdce9328bcfe57fdcd29beff"
URL = f"https://huggingface.co/datasets/stair-lab/reeval/resolve/{REVISION}/display_resmat.parquet"
CHUNK = 4 * 1024 * 1024


def acquire():
    folder = ROOT / "data"
    folder.mkdir(exist_ok=True)
    target = folder / "display_resmat.parquet"
    parts = ROOT / "analysis/acquisition-parts"
    parts.mkdir(exist_ok=True)
    started = time.monotonic()

    def part(index):
        first = index * CHUNK
        last = min(first + CHUNK, SIZE) - 1
        path = parts / f"{index:04}.part"
        if path.exists() and path.stat().st_size == last - first + 1:
            return index
        for attempt in range(4):
            try:
                response = requests.get(
                    URL + f"?bounded-part={index}",
                    headers={"Range": f"bytes={first}-{last}"},
                    timeout=(20, 90),
                )
                if (
                    response.status_code != 206
                    or response.headers.get("Content-Range")
                    != f"bytes {first}-{last}/{SIZE}"
                ):
                    raise ValueError(f"Unexpected range response for part {index}")
                if len(response.content) != last - first + 1:
                    raise ValueError(f"Incomplete part {index}")
                path.write_bytes(response.content)
                return index
            except (requests.RequestException, ValueError):
                if attempt == 3:
                    raise
                time.sleep(attempt + 1)

    count = (SIZE + CHUNK - 1) // CHUNK
    with ThreadPoolExecutor(max_workers=8) as pool:
        for complete, future in enumerate(
            as_completed(pool.submit(part, i) for i in range(count)), 1
        ):
            future.result()
            if complete % 8 == 0 or complete == count:
                print(
                    json.dumps(
                        {
                            "parts_complete": complete,
                            "parts_total": count,
                            "seconds": round(time.monotonic() - started, 1),
                        }
                    ),
                    flush=True,
                )
    temporary = target.with_suffix(".partial")
    digest = hashlib.sha256()
    with temporary.open("wb") as output:
        for index in range(count):
            block = (parts / f"{index:04}.part").read_bytes()
            digest.update(block)
            output.write(block)
    if temporary.stat().st_size != SIZE or digest.hexdigest() != SHA256:
        raise ValueError("Official file identity mismatch")
    temporary.replace(target)
    for path in parts.glob("*.part"):
        path.unlink()
    report = {
        "url": URL,
        "revision": REVISION,
        "bytes": SIZE,
        "sha256": SHA256,
        "seconds": round(time.monotonic() - started, 3),
        "workers": 8,
        "range_bytes": CHUNK,
        "verified": True,
    }
    (ROOT / "analysis/acquisition.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report), flush=True)


if __name__ == "__main__":
    acquire()
