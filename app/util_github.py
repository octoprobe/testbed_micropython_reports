import json
import os
import subprocess

from pydantic import BaseModel, Field
from testbed_micropython.pr_check import util_github, util_pr_check
from testbed_micropython.report_test.util_constants import (
    GITHUB_EVENT,
    GITHUB_REPO,
    GITHUB_WORKFLOW,
)

from . import util_github_mockdata

USER_NOBODY = "nobody"
USER_HMAERKI = "hmaerki"
MOCKED_GITHUB_RESULTS = False

# Provoke errors if the environment variable is NOT defined
EMAIL_USERS: list[str] = os.environ.get("EMAIL_USERS", "hmaerki").split(",")


# TODO: This method may probably be removed!
def gh_jobs_obsolete() -> list[dict[str, str | int]]:
    if MOCKED_GITHUB_RESULTS:
        return [
            *util_github_mockdata.gh_queued,  # type: ignore[list-item]
            *util_github_mockdata.gh_progress,  # type: ignore[list-item]
            *util_github_mockdata.gh_completed,  # type: ignore[list-item]
        ]

    # Provoke errors if the environment variable is NOT defined
    _ = os.environ["GH_TOKEN"]

    list_result: list[dict[str, str | int]] = []
    for status in ("queued", "in_progress", "completed"):
        args = [
            "gh",
            "run",
            "list",
            f"--repo={GITHUB_REPO}",
            f"--workflow={GITHUB_WORKFLOW}",
            f"--event={GITHUB_EVENT}",
            "--status",
            status,
            "--json",
            "name,number,status,conclusion,url,event,createdAt,startedAt",
        ]

        data = util_github.subprocess_json(args=args)
        list_result.extend(data)  # type: ignore
    return list_result


def get_gh_jobs() -> list[dict[str, str | int]]:
    # TODO: Add mocked results
    if MOCKED_GITHUB_RESULTS:
        # TODO
        return [
            *util_github_mockdata.gh_queued,  # type: ignore[list-item]
            *util_github_mockdata.gh_progress,  # type: ignore[list-item]
            *util_github_mockdata.gh_completed,  # type: ignore[list-item]
        ]

    # Provoke errors if the environment variable is NOT defined
    _ = os.environ["GH_TOKEN"]

    args = [
        "gh",
        "run",
        "list",
        f"--repo={GITHUB_REPO}",
        f"--workflow={GITHUB_WORKFLOW}",
        f"--event={GITHUB_EVENT}",
        "--json",
        # "name,number,status,conclusion,url,event,createdAt,startedAt",
        "attempt,conclusion,createdAt,event,name,number,startedAt,status,updatedAt,url",
    ]

    data = util_github.subprocess_json(args=args)
    assert isinstance(data, list)
    return data


def gh_resolve_email(username: str) -> str | None:
    if username == "":
        return None

    def get_result() -> dict | list:
        if MOCKED_GITHUB_RESULTS:
            return util_github_mockdata.gh_users_hmaerki

        args = [
            "gh",
            "api",
            f"users/{username}",
        ]

        return util_github.subprocess_json(args=args)

    data = get_result()
    assert isinstance(data, dict)
    return data.get("email", None)


class FormStartJob(BaseModel):
    action: str = ""
    username: str = USER_NOBODY
    arguments: str | None = ""
    arguments_report: str | None = ""
    repo_tests: str | None = "https://github.com/micropython/micropython.git@master"
    repo_firmware: str | None = "https://github.com/micropython/micropython.git@master"
    pr_number: str = ""
    pr_repo: str = ""
    job_title: str = ""
    micropython_ports: str = ""

    def set_defaults(
        self,
        git_ref: str,
        pr_check: util_pr_check.PrCheck,
        job_title: str,
    ) -> None:
        ports_comma_delimited = ",".join(pr_check.json_pr_ports.ports)
        self.arguments = f"--count=3 --skip-fut=FUT_WLAN --skip-fut=FUT_BLE --only-tag='mcu={ports_comma_delimited}'"
        if self.pr_number != "17782":
            self.arguments_report = "--xfailed=xfailed_master_478.json"
        self.username = USER_HMAERKI
        self.repo_firmware = git_ref
        self.repo_tests = git_ref
        self.pr_repo = pr_check.json_pr_ports.pr_repo
        self.job_title = job_title
        self.micropython_ports = ports_comma_delimited

    @staticmethod
    def arguments_prefilled() -> list[str]:
        return [
            "",
            "--only-test=RUN-NATMODTESTS",
            "--only-test=RUN-TESTS_EXTMOD_HARDWARE_NATIVE --only-board=RPI_PICO_W",
            "--only-board=LOLIN_D1_MINI --skip-test=RUN-MULTITESTS_MULTINET",
            "--only-test='RUN-TESTS_STANDARD:run-tests.py --test-dirs=micropython' --only-board=RPI_PICO2-RISCV",
        ]

    @property
    def do_validate(self) -> bool:
        assert self.action in ("", "validate", "start")
        return self.action == "validate"


class ReturncodeStartJob(BaseModel):
    msg_ok: str | None = None
    msg_error: str | None = None
    stdout: str | None = None
    stderr: str | None = None
    micropython_ports: list[str] = Field(default_factory=list)

    @property
    def button_start_disabled(self) -> str:
        if isinstance(self.msg_ok, str):
            return ""
        return "disabled"


def gh_start_job(form_startjob: FormStartJob) -> ReturncodeStartJob:
    form_rc = ReturncodeStartJob()

    if form_startjob.username == USER_NOBODY:
        form_rc.msg_error = "Skipped: User unknown..."
        return form_rc

    email_testreport: str | None = ""
    email_warning = ""
    if form_startjob.username != "":
        email_testreport = gh_resolve_email(form_startjob.username)
        if email_testreport is None:
            email_warning = (
                f" Could not resolve email address for '{form_startjob.username}'!"
            )

    args = [
        "gh",
        "workflow",
        "run",
        "selfhosted_testrun.yml",
        "--repo=octoprobe/testbed_micropython",
        "--field",
        f"job_title={form_startjob.job_title}",
        "--field",
        f"micropython_ports={form_startjob.micropython_ports}",
        "--field",
        f"pr_number={form_startjob.pr_number}",
        "--field",
        f"pr_repo={form_startjob.pr_repo}",
        "--field",
        f"arguments={form_startjob.arguments}",
        "--field",
        f"arguments_report={form_startjob.arguments_report}",
        "--field",
        f"repo_firmware={form_startjob.repo_firmware}",
        "--field",
        f"repo_tests={form_startjob.repo_tests}",
        "--field",
        f"email_testreport={email_testreport}",
    ]

    try:
        result = subprocess.run(
            args=args,
            capture_output=True,
            text=True,
            check=True,
        )
        assert result.returncode == 0
    except subprocess.CalledProcessError as e:
        form_rc.msg_error = f"Error executing command: {e}"
        return form_rc
    except json.JSONDecodeError as e:
        form_rc.msg_error = f"Error decoding JSON: {e}"
        return form_rc

    form_rc.msg_ok = (
        "Job successfully added. The new job will appear on the 'Reports' page."
        + email_warning
    )
    return form_rc
