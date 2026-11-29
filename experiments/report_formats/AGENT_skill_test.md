# How to test reports

## Reports in Github Issues

### Links

* https://github.com/mganss/htmlsanitizer
  * https://xss.ganss.org/
  * https://dotnetfiddle.net/892nOk
* https://pypi.org/project/css-inline/ css-inline


### Test without posting

```bash
jq -n --rawfile t /home/maerki/work_octoprobe/testbed_micropython_reports/experiments/report_dominate/demoreport_b_dominate.html '{text:$t, mode:"gfm"}' | gh api markdown --input - > rendered.html
grep -q "&lt;style" rendered.html && echo "FAIL: CSS visible"
```

### Create a Issue

This is a repo which may be used to test: https://github.com/octoprobe/experiment_report_format

`gh` may be usued to create issues and add comments to issues.

This way we may verify which formatting features are supported by github issues.

```bash
gh issue create --repo octoprobe/experiment_report_format --title "..." --body-file demoreport_a.html
gh issue comment 1 --repo octoprobe/experiment_report_format --body-file comment.md
# Inspect what the sanitizer kept (rendered HTML):
gh api repos/octoprobe/experiment_report_format/issues/1 -H "Accept: application/vnd.github.html+json" --jq .body_html
# Inspect the raw body (HTML comments are preserved here):
gh api repos/octoprobe/experiment_report_format/issues/1 --jq .body
```



## Reports on static web pages

You may use `python -m http.server` to serve a webpage to chrome to verify the results.
Please update this page if there is a better way to test web pages.

Headless chrome takes a screenshot without an interactive browser session
(a separate `--user-data-dir` avoids interfering with a running chrome):

```bash
python3 -m http.server 8713 --bind 127.0.0.1 &
google-chrome --headless=new --disable-gpu --user-data-dir=/tmp/chrome-profile \
  --window-size=700,400 --screenshot=/tmp/web.png \
  http://127.0.0.1:8713/demoreport_b_dominate.html
```

The same works for a public github issue (`--virtual-time-budget=8000` waits for the page to load;
use a tall `--window-size` and crop, as comments further down are not scrolled into view).


## Reports in emails

Send a report to `experiment_report_format.hans.maerki@ergoinfo.ch`. I then have to manually check the result.
