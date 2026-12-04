"""
Minimal FastAPI app serving index.html and the json data for tabulator.

Run:
  ../testbed_micropython/.venv/bin/python experiments/report_tabulator/run_0_fastapi.py
Open:
  http://localhost:8000
"""

import pathlib

import uvicorn
from fastapi import FastAPI
from fastapi.responses import FileResponse

DIRECTORY_OF_THIS_FILE = pathlib.Path(__file__).parent
FILENAME_INDEX = DIRECTORY_OF_THIS_FILE / "index.html"
FILENAME_JSON = DIRECTORY_OF_THIS_FILE / "octoprobe_detail_report.json"

app = FastAPI()


@app.get("/")
def index() -> FileResponse:
    return FileResponse(FILENAME_INDEX)


@app.get(f"/{FILENAME_JSON.name}")
def data() -> FileResponse:
    return FileResponse(FILENAME_JSON)


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
