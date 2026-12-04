# Report format

This folder should evaluate on how the reports should be formated.

## Media to be supported

* As a comment to a github issue, for example: https://github.com/micropython/micropython/pull/19996#issuecomment-7080463096
* On a static web page, for example: https://reports.octoprobe.org/github_selfhosted_testrun_833/octoprobe_summary_report.html
* As an email.

## Formats to be tested

### Current implementation

* MD: All reports are markdown.
* HTML: markdown is converted into html, see: `<testbed_micropython_reports>/app/render_markdown.py`.

This has the downside, the HTML is limited to the features of the markdown converter.

### New format

* HTML: The use of html should be limited to the features which are implemented for the *Media to be supported*.

## Formatting features

Nice to have:

* Use of Unicode symbols like ☀️.
* Use of Icons like Material.
* Unicode symbols to be rendered bigger or blinking by html/css.
* Unicode symbols with title and link.
* Open/Close of a section.
* Table
  * html rowspan
  * html colspan
  * header with multiple rows and rowspan. For example:
    ```text
    | cpu   |    esp32     |    pico      |
    | board | C3   | C4    | pico | pico2 |
    |-------|------|-------|------|-------|
    | ... |
    ```
   * cells: rotate text by 90 degrees
   * cells: long text, links with defined line breaks. For example:
    ```text
    FAIL FAIL skip
    xfail_master_478.json
    ```
    Where `FAIL FAIL skip` must be on the first line and `xfail_master_478.json` must be on the second line.
* Hidden text

## Previous investigationes

* /home/maerki/Documents/sprints_octoprobe/2026-11-24_pr_report/
* `<testbed_micropython>`/experiments/pr-comments/add-read-pr-comments.md
