"""
Extract all testresults from testdata_testrun_810 into one flat json file.

The json file is an array of row objects - the format tabulator reads directly
(`ajaxURL` or `data`): one row per test outcome.

Testgroups without outcomes (for example a testgroup which terminated with an error)
result in one row with outcome 'error' (or 'skipped') and the message in 'text'.
"""

from __future__ import annotations

import json
import pathlib

DIRECTORY_OF_THIS_FILE = pathlib.Path(__file__).parent
DIRECTORY_TESTDATA = (
    DIRECTORY_OF_THIS_FILE.parents[2]
    / "testbed_micropython"
    / "tests"
    / "test_report_summary"
    / "testdata_testrun_810"
)
FILENAME_JSON = DIRECTORY_OF_THIS_FILE / f"{DIRECTORY_TESTDATA.name}.json"


def extract_testgroup(filename: pathlib.Path) -> list[dict]:
    context = json.loads(filename.read_text())

    # 'RUN-TESTS_STANDARD@3c2a-ARDUINO_NANO_33,b' -> 'b'
    _, _, run = context["directory_relative"].rpartition(",")

    row_testgroup = {
        "directory": context["directory_relative"],
        "testgroup": context["testgroup"],
        "tentacle": context["tentacle_variant"],
        "run": run,
        "mcu": context["tentacle_mcu"],
        "reference": context["tentacle_reference"],
        "commandline": context["commandline"],
        "time_start": context["time_start"],
        "time_end": context["time_end"],
    }

    outcomes = context["outcomes"]
    if len(outcomes) == 0:
        if context["msg_error"]:
            outcomes = [{"name": "", "outcome": "error", "text": context["msg_error"]}]
        elif context["msg_skipped"]:
            outcomes = [
                {"name": "", "outcome": "skipped", "text": context["msg_skipped"]}
            ]

    return [
        {
            **row_testgroup,
            "name": outcome["name"],
            "outcome": outcome["outcome"],
            "text": outcome["text"],
        }
        for outcome in outcomes
    ]


def main() -> None:
    rows: list[dict] = []
    for filename in sorted(DIRECTORY_TESTDATA.glob("*/context_testgroup.json")):
        rows.extend(extract_testgroup(filename))

    for i, row in enumerate(rows):
        row["id"] = i

    FILENAME_JSON.write_text(json.dumps(rows, indent=1))
    print(f"Wrote {len(rows)} rows to {FILENAME_JSON}")


if __name__ == "__main__":
    main()
