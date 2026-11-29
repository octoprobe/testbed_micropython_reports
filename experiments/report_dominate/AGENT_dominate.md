# Goal

Render this report
experimeexperiments/report_dominate/demoreport_b.html
and name it
experimeexperiments/report_dominate/demoreport_b_dominate.html

## Implementation

demoreport_b_dominate.py

Step 1: Model the data using dataclasses. For example:

```python
class Board:
    port: str # esp32, rp2
    board: str # C3, C6, ...

class Outcome:
    board: Board
    icon: str # ☀️, 🌦️
    text: str # passed
    href: str # https://reports.octoprobe.org/github_selfhosted_testrun_816/

class Testrun:
    name: str # RUN-TESTS_STANDARD
    outcomes: list[Outcome]
```

Step 2: Use `dominate` to render `experimeexperiments/report_dominate/demoreport_b_dominate.html`

## python

Use `/home/maerki/work_octoprobe/testbed_micropython_reports/.venv/bin/python`
