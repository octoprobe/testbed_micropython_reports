# How to test reports

## Reports in Github Issues

### Links

* https://github.com/mganss/htmlsanitizer
  * https://xss.ganss.org/
  * https://dotnetfiddle.net/892nOk
* https://pypi.org/project/css-inline/ css-inline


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


## Reports in emails

Send a report to `experiment_report_format.hans.maerki@ergoinfo.ch`. I then have to manually check the result.
