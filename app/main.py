import gzip
import io
import logging
import pathlib
import shutil
import tarfile
import threading
import typing
import urllib.parse

from fastapi import (
    FastAPI,
    File,
    Form,
    HTTPException,
    Header,
    Request,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.responses import (
    FileResponse,
    HTMLResponse,
    JSONResponse,
    RedirectResponse,
    Response,
)
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from testbed_micropython.report_test import util_constants
from testbed_micropython.report_test.util_create_reports import (
    FILENAMES_REPORTS,
    create_reports,
    is_uptodate,
)

from app import util_github, util_github2, util_logging, util_validate, util_webhooks

from . import constants
from .render_directory import render_directory_or_file
from .render_log import SEVERITY_DEFAULT
from .util_status import STATUS_BROADCASTER

logger = logging.getLogger(__name__)

util_logging.init_logging(level=logging.INFO)

app = FastAPI()

DIRECTORY_OF_THIS_FILE = pathlib.Path(__file__).parent
DIRECTORY_TEMPLATES = DIRECTORY_OF_THIS_FILE / "templates"
assert DIRECTORY_TEMPLATES.is_dir()
JINJA2_TEMPLATES = Jinja2Templates(directory=DIRECTORY_TEMPLATES)

constants.assert_directory_reports()


@app.post("/github-webhook")
async def github_webhook(
    request: Request,
    x_github_event: str = Header(None),
    x_hub_signature_256: str = Header(None),
):
    logger.info("/github-webhook")

    body = await request.body()

    if not util_webhooks.verify_signature(body=body, signature=x_hub_signature_256):
        logger.warning("/github-webhook: verify_signature() failed!")
        raise HTTPException(status_code=401, detail="Invalid signature")

    payload = await request.json()

    if x_github_event in ("ping", "pull_request"):
        util_webhooks.save_webhook(x_github_event=x_github_event, payload=payload)

    return {"status": "ok"}


@app.get("/index")
def read_root(request: Request):
    return JINJA2_TEMPLATES.TemplateResponse(
        request=request,
        name="index.html",
        context={"request": request},
    )


def _index_start(
    request: Request,
    form_startjob: util_github.FormStartJob,
    form_rc: util_github.ReturncodeStartJob,
    file_html: str,
) -> HTMLResponse:
    return JINJA2_TEMPLATES.TemplateResponse(
        request=request,
        name=file_html,
        context={
            "request": request,
            "form_startjob": form_startjob,
            "form_rc": form_rc,
        },
    )


@app.post("/jobs/start_pr")
def jobs_start_pr_POST(
    request: Request, form_startjob: typing.Annotated[util_github.FormStartJob, Form()]
):
    # form_data = await request.form()
    # action = form_data.get("action", "start")
    # Need to examine which will be the next job number
    assert isinstance(form_startjob, util_github.FormStartJob)

    if form_startjob.do_validate:
        form_rc_pr = util_validate.validate_pr(form_startjob=form_startjob)

        return _index_start(
            request=request,
            form_startjob=form_startjob,
            form_rc=form_rc_pr,
            file_html="jobs_pr.html",
        )

    form_startjob.username = util_github.USER_HMAERKI
    form_rc = util_github2.run_job2(form_startjob=form_startjob)

    return _index_start(
        request=request,
        form_startjob=form_startjob,
        form_rc=form_rc,
        file_html="jobs_pr.html",
    )


@app.get("/jobs/start_pr")
def jobs_start_pr_GET(request: Request):
    form_startjob = util_github.FormStartJob()
    form_startjob.pr_number = "17782"
    return _index_start(
        request=request,
        form_startjob=form_startjob,
        form_rc=util_github.ReturncodeStartJob(),
        file_html="jobs_pr.html",
    )


@app.get("/jobs/start")
def jobs_start_GET(request: Request):
    return _index_start(
        request=request,
        form_startjob=util_github.FormStartJob(),
        form_rc=util_github.ReturncodeStartJob(),
        file_html="jobs.html",
    )


@app.post("/jobs/start")
def jobs_start_POST(
    request: Request, form_startjob: typing.Annotated[util_github.FormStartJob, Form()]
):
    # form_data = await request.form()
    # action = form_data.get("action", "start")
    # Need to examine which will be the next job number
    assert isinstance(form_startjob, util_github.FormStartJob)
    if form_startjob.action == "validate":
        form_rc = util_validate.validate_repos(form_startjob=form_startjob)
        return _index_start(
            request=request,
            form_startjob=form_startjob,
            form_rc=form_rc,
            file_html="jobs.html",
        )

    gh_list = util_github2.get_gh_list()
    if gh_list.next_directory_metadata is not None:
        util_github2.save_as_workflow_input(
            form_startjob=form_startjob,
            directory_metadata=gh_list.next_directory_metadata,
        )
    form_rc = util_github.gh_start_job(form_startjob=form_startjob)
    if form_rc.msg_error is not None:
        # It typically takes some time till the new job appears in the list
        # time.sleep(2.0)
        pass
    return _index_start(
        request=request,
        form_startjob=form_startjob,
        form_rc=form_rc,
        file_html="jobs.html",
    )


@app.get("/jobs/next_jobs")
def jobs_next_GET(request: Request):

    return JINJA2_TEMPLATES.TemplateResponse(
        request=request,
        name="next_jobs.html",
        context={
            "request": request,
            "list_repos": util_webhooks.REPOS,
        },
    )


@app.post("/upload")
async def upload_tar_file(
    file: UploadFile = File(...),
    label: str = Form(...),
):
    """
    Endpoint to upload a tar file via HTTPS POST.

    curl -X POST -F "label=github_selfhosted_testrun_107" -F "file=@/home/maerki/Downloads/testresults/github_selfhosted_testrun_107.tgz" -k http://localhost:8000/upload

    curl -X POST -F "label=ch_hans_1-2025-04-22_12-33-22" -F "file=@/home/maerki/work_octoprobe_testbed_micropython/results_yoga_2025-04-21b.tgz" -k https://reports.octoprobe.org/upload

    -k: Skips SSL verification
    """
    max_file_size_bytes = 10_1024_1024  # 10 MB in bytes

    final_dir = constants.DIRECTORY_REPORTS / label
    filename_tgz = final_dir / f"{label}.tgz"
    try:
        # Download tarfile and keep in memory
        tarfile_bytes = await file.read()

        # Check file size
        tarfile_size_bytes = len(tarfile_bytes)
        if tarfile_size_bytes > max_file_size_bytes:
            raise HTTPException(
                status_code=413,  # Payload Too Large
                detail=f"File size {tarfile_size_bytes / (1024 * 1024):0.1f} MB exceeds the {max_file_size_bytes / (1024 * 1024):0.1f} MB limit!",
            )

        # Prepare folder
        shutil.rmtree(final_dir, ignore_errors=True)
        final_dir.parent.mkdir(parents=True, exist_ok=True)

        # Untar into tmp_dir
        with tarfile.open(fileobj=io.BytesIO(tarfile_bytes), mode="r:gz") as tar:
            tar.extractall(path=final_dir)

        # Save tar file
        filename_tgz.write_bytes(tarfile_bytes)

        # The testrun is done: There will be no status updates anymore
        await STATUS_BROADCASTER.reset(label=label)

        return JSONResponse(
            content={"message": f"File '{filename_tgz}' uploaded successfully."},
            status_code=200,
        )
    except Exception as e:
        logger.exception(e)
        # Clean up directory
        shutil.rmtree(final_dir, ignore_errors=True)
        raise HTTPException(
            status_code=500, detail=f"Failed to upload file: {str(e)}"
        ) from e


@app.get("/status")
async def status(label: str, progress: str):
    """
    Called by 'mptest test' every time a test is started.
    The status is forwarded via websocket to all browsers displaying 'reports.html'.

    curl "http://localhost:8000/status?label=github_selfhosted_testrun_876&progress=hello"
    """
    await STATUS_BROADCASTER.update(label=label, progress=progress)
    return {"status": "ok"}


@app.websocket("/ws/status")
async def websocket_status(websocket: WebSocket):
    """
    'reports.html' connects to this websocket to receive the status updates.
    """
    await STATUS_BROADCASTER.connect(websocket)
    try:
        while True:
            # We do not expect messages from the browser. But this detects the disconnect.
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        STATUS_BROADCASTER.disconnect(websocket)


@app.get("/purge")
def purge_expired_reports(request: Request):
    return JINJA2_TEMPLATES.TemplateResponse(
        request=request,
        name="purge_expired_reports.html",
        context={
            "request": request,
            "list_reports": util_github2.list_reports,
        },
    )


# Mount the 'uploads' directory for browsing
app.mount("/static", StaticFiles(directory="app/static"), name="static")


@app.get("/favicon.ico", include_in_schema=False)
def favicon() -> FileResponse:
    """
    Browsers request '/favicon.ico' for pages without '<link rel="icon">',
    for example the report files served by '/{path:path}'.
    Must be defined before '/{path:path}'.
    """
    return FileResponse("app/static/favicon_octoprobe.png", media_type="image/png")


@app.get("/")
def reports(request: Request, read_github: bool = False):
    """
    This top route '/' overrides the following '/{path:path}'!

    read_github: http://localhost:8000/?read_github=1
    """
    workflow_unique_id = request.query_params.get("workflow_unique_id", None)
    if workflow_unique_id is not None:
        # Expiry dialog. Write back values
        tag = request.query_params["tag"]
        expiry = request.query_params["expiry"]
        workflow_expiry = util_github2.WorkflowExpiry(tag=tag, expiry=expiry)
        workflow_expiry.write(workflow_unique_id=workflow_unique_id)

    if read_github:
        try:
            util_github2.get_gh_list()
        except Exception as e:
            logger.warning(f"ERROR: {e}")

    list_reports = util_github2.list_reports()
    return JINJA2_TEMPLATES.TemplateResponse(
        request=request,
        name="reports.html",
        context={
            "request": request,
            "list_reports": list_reports,
        },
    )


def _directory_testresults(*, label: str) -> pathlib.Path:
    """
    label: Example: github_selfhosted_testrun_822
    Returns: Example: /server/reports/github_selfhosted_testrun_822
    """
    directory = constants.DIRECTORY_REPORTS / label
    if (
        label.startswith(".")
        or not (directory / util_constants.FILENAME_CONTEXT_JSON).is_file()
    ):
        raise HTTPException(status_code=404, detail=f"No testresults for '{label}'")
    return directory


@app.get(f"/{{label}}/{util_constants.FILENAME_OCTOPROBE_DETAIL_REPORT_STEM}.html")
def detail_report_html(label: str) -> FileResponse:
    """
    Example: http://localhost:8000/github_selfhosted_testrun_822/octoprobe_detail_report.html
    The page loads its data from 'octoprobe_detail_report.json' in the same folder.
    """
    _directory_testresults(label=label)
    return FileResponse(
        DIRECTORY_TEMPLATES
        / f"{util_constants.FILENAME_OCTOPROBE_DETAIL_REPORT_STEM}.html"
    )


LOCK_CREATE_REPORTS = threading.Lock()
"""
The browser requests the json and the include at the same time: Create the reports only once.
"""


def _assert_reports_uptodate(*, label: str) -> None:
    """
    If 'uptodate' exists: The reports are handed out as they are.
    If 'uptodate' is missing: Recreate all reports and 'uptodate'.
      Example: /server/reports/github_selfhosted_testrun_822/uptodate

    Delete 'uptodate' to recreate the reports, for example after the format of the reports changed.
    """
    directory = _directory_testresults(label=label)
    if is_uptodate(directory):
        return
    with LOCK_CREATE_REPORTS:
        if is_uptodate(directory):
            # Created by a concurrent request while waiting for the lock
            return
        logger.info(f"Create reports: {directory}")
        try:
            create_reports(
                directory_results=directory,
                label=label,
                url_reports=util_constants.URL_REPORTS,
            )
        except Exception as e:
            # For example an old testrun with an incompatible format:
            # Fall back to the previous report, if there is one.
            logger.exception(f"Failed to create reports '{directory}': {e!r}")


@app.get(f"/{{label}}/{util_constants.FILENAME_OCTOPROBE_DETAIL_REPORT_STEM}.json")
def detail_report_json(request: Request, label: str) -> Response:
    """
    Example: http://localhost:8000/github_selfhosted_testrun_822/octoprobe_detail_report.json

    Reads 'octoprobe_detail_report.json.gz'.
    Served gzip compressed if the browser accepts it: this is the normal case.
    """
    _assert_reports_uptodate(label=label)
    filename = (
        constants.DIRECTORY_REPORTS
        / label
        / util_constants.FILENAME_OCTOPROBE_DETAIL_REPORT_JSON_GZ
    )
    if not filename.is_file():
        raise HTTPException(
            status_code=500, detail=f"Failed to create the reports for '{label}'"
        )
    content = filename.read_bytes()
    if "gzip" in request.headers.get("accept-encoding", ""):
        return Response(
            content=content,
            media_type="application/json",
            headers={"Content-Encoding": "gzip", "Vary": "Accept-Encoding"},
        )
    return Response(content=gzip.decompress(content), media_type="application/json")


def _report_file(request: Request, label: str) -> Response:
    """
    Example: http://localhost:8000/github_selfhosted_testrun_822/octoprobe_pr_report.html
    """
    filename = pathlib.PurePosixPath(request.url.path).name
    if (
        constants.DIRECTORY_REPORTS / label / util_constants.FILENAME_CONTEXT_JSON
    ).is_file():
        _assert_reports_uptodate(label=label)
    return render_directory_or_file(
        request=request,
        path=f"{label}/{filename}",
        url=request.url,
        severity=SEVERITY_DEFAULT,
    )


for _filename in FILENAMES_REPORTS:
    # Must be defined before '/{path:path}'.
    app.get(f"/{{label}}/{_filename}")(_report_file)


PYTESTOUTPUT_SUFFIX_EXP = ".py.exp"
PYTESTOUTPUT_SUFFIX_OUT = ".py.out"
PYTESTOUTPUT_SUFFIX_HTML = ".py.html"


def _pytestoutput_filename_report(*, path: str) -> pathlib.Path:
    """
    path: Example: github_selfhosted_testrun_871/RUN-TESTS_NET_HOSTED@0c30-ESP32_C3_DEVKIT2,a/net_hosted_ssl_verify_callback.py.out
    Returns the file in DIRECTORY_REPORTS. Raises 404 if the path escapes DIRECTORY_REPORTS.
    """
    filename = (constants.DIRECTORY_REPORTS / path).resolve()
    if not filename.is_relative_to(constants.DIRECTORY_REPORTS.resolve()):
        raise HTTPException(status_code=404, detail=f"Not found: '{path}'")
    return filename


def _pytestoutput_or_file(request: Request, path: str, suffix: str) -> Response:
    """
    If both 'xy.py.exp' and 'xy.py.out' exist: redirect to 'xy.py.html'.
    Otherwise (or with '?raw=1'): return the file itself.
    """
    if not request.query_params.get("raw"):
        filename_exp = _pytestoutput_filename_report(
            path=path + PYTESTOUTPUT_SUFFIX_EXP
        )
        filename_out = _pytestoutput_filename_report(
            path=path + PYTESTOUTPUT_SUFFIX_OUT
        )
        if filename_exp.is_file() and filename_out.is_file():
            # Relative url: the html is in the same directory
            name = pathlib.PurePosixPath(path).name
            return RedirectResponse(
                url=urllib.parse.quote(name + PYTESTOUTPUT_SUFFIX_HTML)
            )
    return render_directory_or_file(
        request=request,
        path=path + suffix,
        url=request.url,
        severity=SEVERITY_DEFAULT,
    )


@app.get(f"/{{path:path}}{PYTESTOUTPUT_SUFFIX_EXP}")
def pytestoutput_exp(request: Request, path: str) -> Response:
    """
    Example: http://localhost:8000/github_selfhosted_testrun_871/RUN-TESTS_NET_HOSTED@0c30-ESP32_C3_DEVKIT2,a/net_hosted_ssl_verify_callback.py.exp
    """
    return _pytestoutput_or_file(
        request=request, path=path, suffix=PYTESTOUTPUT_SUFFIX_EXP
    )


@app.get(f"/{{path:path}}{PYTESTOUTPUT_SUFFIX_OUT}")
def pytestoutput_out(request: Request, path: str) -> Response:
    """
    Example: http://localhost:8000/github_selfhosted_testrun_871/RUN-TESTS_NET_HOSTED@0c30-ESP32_C3_DEVKIT2,a/net_hosted_ssl_verify_callback.py.out
    """
    return _pytestoutput_or_file(
        request=request, path=path, suffix=PYTESTOUTPUT_SUFFIX_OUT
    )


@app.get(f"/{{path:path}}{PYTESTOUTPUT_SUFFIX_HTML}", response_class=HTMLResponse)
def pytestoutput_html(request: Request, path: str):
    """
    Example: http://localhost:8000/github_selfhosted_testrun_871/RUN-TESTS_NET_HOSTED@0c30-ESP32_C3_DEVKIT2,a/net_hosted_ssl_verify_callback.py.html

    Displays 'xy.py.exp' and 'xy.py.out' side by side.
    """
    name = pathlib.PurePosixPath(path).name
    columns: list[dict[str, str]] = []
    for suffix in (PYTESTOUTPUT_SUFFIX_EXP, PYTESTOUTPUT_SUFFIX_OUT):
        filename = _pytestoutput_filename_report(path=path + suffix)
        if not filename.is_file():
            raise HTTPException(status_code=404, detail=f"Not found: '{path}{suffix}'")
        columns.append(
            {
                "filename": filename.name,
                "url": urllib.parse.quote(filename.name),
                "content": filename.read_bytes().decode("utf-8", errors="replace"),
            }
        )
    return JINJA2_TEMPLATES.TemplateResponse(
        request=request,
        name="pytestoutput.html",
        context={
            "request": request,
            "name": name + ".py",
            "url_directory": "./",
            "columns": columns,
        },
    )


@app.get("/{path:path}", response_class=HTMLResponse)
async def browse_directory(
    request: Request,
    path: str = "",
    severity: str = SEVERITY_DEFAULT,
):
    """
    Custom endpoint to browse the 'uploads' directory and list files.
    """
    url = request.url_for("browse_directory", path=path)
    return render_directory_or_file(
        request=request,
        path=path,
        url=url,
        severity=severity,
    )
