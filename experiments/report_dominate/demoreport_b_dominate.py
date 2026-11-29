"""
Render demoreport_b.html using dataclasses + dominate.

Output: demoreport_b_dominate.html (next to this file)
"""

from __future__ import annotations

import dataclasses
import enum
import itertools
import json
import pathlib

import dominate  # type: ignore[import-untyped]
from dominate import tags as t  # type: ignore[import-untyped]
from dominate.util import raw  # type: ignore[import-untyped]

DIRECTORY_OF_THIS_FILE = pathlib.Path(__file__).parent


CSS = """
  table {
    border-collapse: collapse;
    margin: 1em 0;
  }
  th, td {
    border: 1px solid #999;
    padding: 0.3em 0.6em;
    text-align: center;
  }
  th {
    background-color: #eef3f8;
  }
  td.left {
    text-align: left;
  }
  /* Unicode symbol rendered bigger */
  .icon-big {
    font-size: 2em;
    line-height: 1;
  }
  /* Unicode symbol blinking (web pages only, ignored by most email clients) */
  .icon-blink {
    animation: blink 1s step-start infinite;
  }
  @keyframes blink {
    50% { opacity: 0.15; }
  }
  /* Rotate text by 90 degrees.
     Applied to a <span> inside the cell: the cell keeps its normal
     writing-mode, so 'text-align: center' centers the span horizontally. */
  .rot90 {
    display: inline-block;
    writing-mode: vertical-rl;
    transform: rotate(180deg);
    white-space: nowrap;
  }
"""


class EnumOutcome(enum.StrEnum):
    PASSED = "passed"
    FAILED = "failed"


class EnumTestrun(enum.StrEnum):
    SUCCESS = "success"
    ERROR = "error"


# ---------------------------------------------------------------------------
# Step 1: Data model
# ---------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Board:
    port: str  # esp32, rp2
    board: str  # C3, C6, ...


@dataclasses.dataclass(frozen=True)
class Outcome:
    """
    This is the outcome of one testexecution.
    """

    enum_outcome: EnumOutcome
    href: str  # https://reports.octoprobe.org/github_selfhosted_testrun_816/
    """Points to the logfile of the testexecution."""


@dataclasses.dataclass(frozen=True)
class Testrun:
    """
    A Testrun is one testcase executed on one board.
    """

    testcase: str  # RUN-TESTS_STANDARD
    board: Board
    enum_testrun: EnumTestrun = (
        EnumTestrun.SUCCESS
    )  # EnumTestrun.ERROR for STM32_PYBV11
    outcomes: tuple[Outcome, ...] = ()
    """Typically empty if enum_testrun==EnumTestrun.ERROR."""
    xfail: str | None = None  # "xfail_master_478.json" for ESP32_C6

    @property
    def merge_key(self) -> tuple[str, str, str, str | None, str | None]:
        """Neighbouring testruns with the same key are rendered as one cell."""
        return (self.board.port, self.icon, self.text, self.href, self.xfail)

    @property
    def count_failed(self) -> int:
        return sum(1 for o in self.outcomes if o.enum_outcome == EnumOutcome.FAILED)

    @property
    def weather_icon(self) -> str:
        """
        ☀️ if all outcomes are 'passed'
        🌧️ if all outcomes are 'failed'
        🌦️ else
        """
        failed = self.count_failed
        if failed == 0:
            return "☀️"
        if failed == len(self.outcomes):
            return "🌧️"
        return "🌦️"

    @property
    def icon(self) -> str:
        """
        🔴 if enum_testrun==EnumTestrun.ERROR
        else: weather_icon
        """
        if self.enum_testrun == EnumTestrun.ERROR:
            return "🔴"
        return self.weather_icon

    @property
    def text(self) -> str:
        """Tooltip text, for example 'flaky: 2 of 5 tests failed'."""
        if self.enum_testrun == EnumTestrun.ERROR:
            return "error"
        failed = self.count_failed
        if failed == 0:
            return "passed"
        if failed == len(self.outcomes):
            return "failed"
        return f"flaky: {failed} of {len(self.outcomes)} tests failed"

    @property
    def href(self) -> str | None:
        """The logfile of the first failed test, else of the first test."""
        for outcome in self.outcomes:
            if outcome.enum_outcome == EnumOutcome.FAILED:
                return outcome.href
        if len(self.outcomes) > 0:
            return self.outcomes[0].href
        return None


class Testruns(list[Testrun]):
    @property
    def boards(self) -> set[Board]:
        """All boards."""
        return {testrun.board for testrun in self}

    @property
    def testcases(self) -> list[str]:
        """All testcases, in order of first appearance."""
        testcases: list[str] = []
        for testrun in self:
            if testrun.testcase not in testcases:
                testcases.append(testrun.testcase)
        return testcases

    def get(self, testcase: str, board: Board) -> Testrun | None:
        for testrun in self:
            if testrun.testcase == testcase and testrun.board == board:
                return testrun
        return None


@dataclasses.dataclass(frozen=True)
class Report:
    title: str
    status_icon: str
    status_text: str
    metadata: dict[str, str]
    testruns: Testruns


# ---------------------------------------------------------------------------
# Step 2: Rendering with dominate
# ---------------------------------------------------------------------------


def render_testruns(testruns: list[Testrun | None]) -> None:
    """
    Render the outcome cells of one row.
    'None': This board did not run this testcase: Render an empty cell.
    Neighbouring testruns of the same port with identical results
    are merged into one cell using colspan.
    """

    def merge_key(testrun: Testrun | None) -> object:
        if testrun is None:
            # Never merge empty cells
            return object()
        return testrun.merge_key

    for _key, _group in itertools.groupby(testruns, key=merge_key):
        group = list(_group)
        testrun = group[0]
        if testrun is None:
            t.td()
            continue
        attrs = {}
        if len(group) > 1:
            attrs["colspan"] = str(len(group))
        with t.td(**attrs):
            if testrun.href is None:
                t.span(testrun.icon, title=testrun.text)
            else:
                t.a(
                    testrun.icon,
                    cls="icon-link",
                    href=testrun.href,
                    title=testrun.text,
                )
            if testrun.xfail is not None:
                t.br()
                t.span(testrun.xfail)


def render_table(report: Report) -> None:
    # Table columns: sorted by port, then board
    all_boards = sorted(report.testruns.boards, key=lambda b: (b.port, b.board))
    with t.table():
        # Header row 1: ports
        with t.tr():
            t.th("Test", rowspan="2")
            # Boards grouped by port, used for the header rows
            ports = [
                (port, list(boards))
                for port, boards in itertools.groupby(all_boards, key=lambda b: b.port)
            ]
            for port, port_boards in ports:
                t.th(port, colspan=str(len(port_boards)))
        # Header row 2: boards
        with t.tr():
            for board in all_boards:
                if len(board.board) > 5:
                    # Long board name: rotate to keep the column narrow
                    t.th(t.span(board.board, cls="rot90"))
                else:
                    t.th(board.board)
        # Data rows
        for testcase in report.testruns.testcases:
            with t.tr():
                t.td(testcase, cls="left")
                render_testruns(
                    [report.testruns.get(testcase, board) for board in all_boards]
                )


def _render_report(report: Report) -> dominate.document:
    # doc = dominate.document(title=None if github_formatting else report.title)
    doc = dominate.document(title=report.title)
    doc.set_attribute("lang", "en")
    with doc.head:
        t.meta(charset="utf-8")
        t.meta(name="viewport", content="width=device-width, initial-scale=1")
        t.style(raw(CSS))
        # if not github_formatting:
        #     t.style(raw(CSS))
    with doc.body:
        t.comment(
            " Hidden machine readable metadata, as used by octoprobe_pr_compact.md "
        )
        # raw(): dominate would otherwise html-escape the json quotes
        raw(f"<!-- octoprobe-pr-report: {json.dumps(report.metadata)} -->")
        with t.h1("Octoprobe test report "):
            t.span(report.status_icon, cls="icon-big", title=report.status_text)
        render_table(report)
    return doc


def render_report(report: Report, github_formatting: bool) -> str:
    doc = _render_report(report=report)
    if github_formatting:
        # Only send the body to github. So all styles and the title are skipped
        # return doc.body.render()
        return "\n".join(child.render() for child in doc.body.children)
    return doc.render()


# ---------------------------------------------------------------------------
# Demo data (equivalent to demoreport_b.html)
# ---------------------------------------------------------------------------


@dataclasses.dataclass()
class HrefGenerator:
    i: int = 815

    @property
    def next(self) -> str:
        self.i += 1
        return f"https://reports.octoprobe.org/github_selfhosted_testrun_{self.i}/"


HREF = HrefGenerator()


def run_tests() -> Testruns:
    ESP32_C3 = Board("esp32", "C3")
    ESP32_C6 = Board("esp32", "C6")
    RP2_PICO = Board("rp2", "pico")
    RP2_PICO2 = Board("rp2", "pico2")
    STM32_PYBV11 = Board("stm32", "PYBV11")

    return Testruns(
        [
            Testrun(
                testcase="RUN-TESTS_STANDARD",
                board=ESP32_C3,
                outcomes=(
                    Outcome(
                        EnumOutcome.PASSED,
                        HREF.next,
                    ),
                ),
            ),
            Testrun(
                testcase="RUN-TESTS_STANDARD",
                board=ESP32_C6,
                outcomes=(
                    Outcome(
                        EnumOutcome.PASSED,
                        HREF.next,
                    ),
                    Outcome(
                        EnumOutcome.FAILED,
                        HREF.next,
                    ),
                    Outcome(
                        EnumOutcome.PASSED,
                        HREF.next,
                    ),
                    Outcome(
                        EnumOutcome.FAILED,
                        HREF.next,
                    ),
                    Outcome(
                        EnumOutcome.PASSED,
                        HREF.next,
                    ),
                ),
            ),
            Testrun(
                testcase="RUN-TESTS_STANDARD",
                board=RP2_PICO,
                outcomes=(
                    Outcome(
                        EnumOutcome.PASSED,
                        HREF.next,
                    ),
                ),
            ),
            Testrun(
                testcase="RUN-TESTS_STANDARD",
                board=RP2_PICO2,
                outcomes=(
                    Outcome(
                        EnumOutcome.PASSED,
                        HREF.next,
                    ),
                ),
            ),
            Testrun(
                testcase="RUN-TESTS_STANDARD",
                board=STM32_PYBV11,
                outcomes=(
                    Outcome(
                        EnumOutcome.FAILED,
                        HREF.next,
                    ),
                    Outcome(
                        EnumOutcome.FAILED,
                        HREF.next,
                    ),
                    Outcome(
                        EnumOutcome.FAILED,
                        HREF.next,
                    ),
                ),
            ),
            Testrun(
                testcase="RUN-TESTS_EXTMOD_HARDWARE",
                board=ESP32_C3,
                outcomes=(
                    Outcome(
                        EnumOutcome.PASSED,
                        HREF.next,
                    ),
                ),
            ),
            Testrun(
                testcase="RUN-TESTS_EXTMOD_HARDWARE",
                board=ESP32_C6,
                outcomes=(
                    Outcome(
                        EnumOutcome.PASSED,
                        HREF.next,
                    ),
                ),
            ),
            Testrun(
                testcase="RUN-TESTS_EXTMOD_HARDWARE",
                board=RP2_PICO,
                outcomes=(
                    Outcome(
                        EnumOutcome.PASSED,
                        HREF.next,
                    ),
                ),
            ),
            Testrun(
                testcase="RUN-TESTS_EXTMOD_HARDWARE",
                board=RP2_PICO2,
                outcomes=(
                    Outcome(
                        EnumOutcome.PASSED,
                        HREF.next,
                    ),
                ),
            ),
            Testrun(
                testcase="RUN-TESTS_EXTMOD_HARDWARE",
                board=STM32_PYBV11,
                enum_testrun=EnumTestrun.ERROR,
            ),
            Testrun(
                testcase="RUN-PERFBENCH",
                board=ESP32_C3,
                outcomes=(
                    Outcome(
                        EnumOutcome.PASSED,
                        HREF.next,
                    ),
                ),
            ),
            Testrun(
                testcase="RUN-PERFBENCH",
                board=ESP32_C6,
                xfail="xfail_master_478.json",
                outcomes=(
                    Outcome(
                        EnumOutcome.FAILED,
                        HREF.next,
                    ),
                    Outcome(
                        EnumOutcome.FAILED,
                        HREF.next,
                    ),
                ),
            ),
            Testrun(
                testcase="RUN-PERFBENCH",
                board=RP2_PICO,
                outcomes=(
                    Outcome(
                        EnumOutcome.PASSED,
                        HREF.next,
                    ),
                ),
            ),
            Testrun(
                testcase="RUN-PERFBENCH",
                board=RP2_PICO2,
                outcomes=(
                    Outcome(
                        EnumOutcome.PASSED,
                        HREF.next,
                    ),
                ),
            ),
            Testrun(
                testcase="RUN-PERFBENCH",
                board=STM32_PYBV11,
                outcomes=(
                    Outcome(
                        EnumOutcome.PASSED,
                        HREF.next,
                    ),
                ),
            ),
        ]
    )


def demo_report() -> Report:
    return Report(
        title="Octoprobe test report - demoreport_a",
        status_icon="🌦️",
        status_text="flaky",
        metadata={
            "sha": "a2bbe57bc517542e5be23139ba250889a123c59a",
            "status": "ok",
            "datetime": "2026-11-16_12-47-44+0100",
        },
        testruns=run_tests(),
    )


def main() -> None:

    filestem = pathlib.Path(__file__).stem
    for suffix, github_formatting in (
        ("", False),
        ("-github_formatted", True),
    ):
        html = render_report(demo_report(), github_formatting=github_formatting)
        filename_html = DIRECTORY_OF_THIS_FILE / f"{filestem}{suffix}.html"
        filename_html.write_text(html, encoding="utf-8")
        print(f"Written: {filename_html}")


if __name__ == "__main__":
    main()
