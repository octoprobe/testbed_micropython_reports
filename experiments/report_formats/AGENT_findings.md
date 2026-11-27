# Findings

### Tested 2026-11-27 (Reports in Github Issues)

Test artifacts (demoreport_a.html):

* Issue body (GitHub-safe variant: markdown + allowlisted HTML, no head/style/class): https://github.com/octoprobe/experiment_report_format/issues/1
  (initially the raw HTML file was posted as-is, which leaked the escaped `<title>`/`<style>` text as visible content — fixed with `gh issue edit`)
* Comment (GitHub-optimized variant, no CSS): https://github.com/octoprobe/experiment_report_format/issues/1#issuecomment-7217086295

Commands used:

```bash
gh issue create --repo octoprobe/experiment_report_format --title "..." --body-file demoreport_a.html
gh issue comment 1 --repo octoprobe/experiment_report_format --body-file comment.md
# Inspect what the sanitizer kept (rendered HTML):
gh api repos/octoprobe/experiment_report_format/issues/1 -H "Accept: application/vnd.github.html+json" --jq .body_html
# Inspect the raw body (HTML comments are preserved here):
gh api repos/octoprobe/experiment_report_format/issues/1 --jq .body
```

Findings (GitHub HTML sanitizer):

| Feature | Supported | Notes |
| - | :-: | - |
| `rowspan`/`colspan` on `th`/`td` | ✅ | Survive sanitization, multi-row headers work. |
| `title` attribute (tooltip) on `a`/`span`/`td` | ✅ | Hover tooltips work, also on links. |
| `<details>`/`<summary>`, incl. `open` | ✅ | Open/close sections work. |
| `<br>`, `&nbsp;` | ✅ | Defined line breaks in cells work. |
| HTML comments `<!-- ... -->` | ✅ | Stripped from rendering but preserved in the raw body (API) → good for machine-readable metadata. |
| Unicode symbols ☀️🌦️🌧️🔵🔴 | ✅ | Render fine. |
| `<style>` block | ❌ | Tags stripped, the CSS **text becomes visible content**. Never include `<style>` in issue bodies. |
| `class`/`style` attributes | ❌ | Stripped → no big/blinking/rotated symbols, no CSS-hidden text (`display:none` text becomes visible). |
| `<small>` | ❌ | Stripped. |
| Literal `@keyframes` in text | ⚠️ | Auto-linked as `@Keyframes` user mention! Escape `@` in any CSS/text. |

Conclusion: a GitHub issue report must be a dedicated variant: markdown + allowlisted
HTML (`table` with `rowspan`/`colspan`, `details`, `br`, `title` attributes), no `<head>`/`<style>`/`class`.

### Tested 2026-11-27 (static web pages)

```bash
cd experiments/report_formats && python3 -m http.server 8713
# then open http://localhost:8713/demoreport_a.html
```

Verified in the Chromium-based integrated browser of VS Code (Copilot browser tools
`openBrowserPage`/`screenshotPage` work well for automated verification — no manual
Chrome session needed).

Findings: everything in demoreport_a.html works on a static web page:
bigger symbols (`font-size`), blinking (`@keyframes`), rotated cells
(`writing-mode: vertical-rl; transform: rotate(180deg)`), tooltips, `details`,
`rowspan`/`colspan`, defined line breaks, CSS-hidden text.


### Tested 2026-11-27 (Reports in emails)

Sent demoreport_a.html as `multipart/alternative` (plain text + HTML) using Python
`smtplib`, STARTTLS on port 587, with the SMTP account from the environment variables
`OCTOPROBE_SMTP_HOST` / `OCTOPROBE_SMTP_USERNAME` / `OCTOPROBE_SMTP_PASSWORD`
(smtp.forwardemail.net), From: `octoprobe-report@ergoinfo.ch`.
The send succeeded; rendering must be checked manually in the mail client.

Expectations to verify manually (typical email client limitations):

* `<style>` in `<head>`: Gmail supports it, many clients strip it → inline `style="..."` attributes are safer for email.
* CSS animations (blinking): ignored by most clients.
* `<details>`/`<summary>`: not interactive in most clients, content usually shown expanded.
* `rowspan`/`colspan`, `<br>`, `title` tooltips: expected to work.

## Discussion: HTML report rendering

### User

Read the AGENT_*.md files in this folder.

You created demoreport_a.html and tested it on email, github issues and static web page.

When I look at [octoprobe/experiment_report_format#1](https://github.com/octoprobe/experiment_report_format/issues/1) it looks very much as markdown with html elements.

May the same HTML be used for all 3? Or does it have to be rendered differntly? Or are the tools which do the conversion? How should I write a HTML renderer?

### Assistant

**Yes, you can share much of the HTML**, but I recommend a shared report model and small destination-specific renderers—not sending [demoreport_a.html](./demoreport_a.html) unchanged everywhere.

The issue looks like Markdown because **I replaced the original HTML with a GitHub-specific mixture of Markdown and HTML** after the original exposed its `<title>` and CSS as text. Sorry—that distinction was not clear. The current [issue](https://github.com/octoprobe/experiment_report_format/issues/1) is not a direct rendering of the demo file.

#### What happens in each destination?

| Destination | Input | Processing |
|---|---|---|
| Web page | HTML document | Browser renders HTML and CSS. |
| GitHub issue | GitHub-flavored Markdown, optionally containing HTML | GitHub parses Markdown, then sanitizes the resulting HTML. CSS and some HTML are removed. |
| Email | HTML email body | Each mail client applies its own HTML/CSS restrictions. |

A **plain HTML fragment** using their common subset can work in all three, but it will not necessarily look identical. In our GitHub experiment, tables with `rowspan` and `colspan`, links, `<br>`, and `<details>` worked; styles and classes did not. Email delivery succeeded, but **email rendering has not yet been verified** in your mail client.

#### Recommended renderer

Start with one shared report data model and one function producing the common HTML content. Then adapt only where needed:

```text
Report data
    ├── GitHub: HTML fragment, no CSS or document head
    ├── Web:    HTML document + stylesheet
    └── Email:  HTML document + conservative inline styles
```

For GitHub, you can use HTML for the entire fragment; Markdown is **optional**, not mandatory. If you mix them, remember that Markdown inside HTML blocks is subject to [GitHub’s Markdown parsing rules](https://github.github.com/gfm/), including blank-line behavior.

For email, render details **expanded**, rather than relying on `<details>` working. Use absolute links, and provide a `text/plain` alternative. Inline CSS is safer across clients; an optional tool such as [css-inline](https://pypi.org/project/css-inline/) can do that conversion, but cannot make unsupported features work. Avoid making meaning depend on color, hover, animation, or hidden content.

The current web server already serves `.html` directly; [render_markdown.py](../../app/render_markdown.py) is only needed for Markdown. The existing [email sender](../../../testbed_micropython/src/testbed_micropython/report_test/util_email.py) reads HTML but currently attaches no plain-text alternative.

I would first implement the **shared HTML fragment**, then add wrappers and email-specific fallbacks only where tests show they are needed. GitHub comments can hold machine-readable markers, but they are **not secret**.

### User

Explain me the difference between GitHub HTML and Web HTML. Web HTML may have a stylesheet. Is there a tool which converts a WebHTML into a GitHub HTML which uses inline styles?

### Assistant

**GitHub HTML is ordinary HTML, but GitHub filters it before displaying it.**

| | Web page | GitHub issue or comment |
|---|---|---|
| Input | Complete HTML document | Markdown, optionally containing an HTML fragment |
| Stylesheets | Supported | Removed |
| Inline `style="..."` | Supported | Removed |
| Tables and links | Supported | Supported, subject to filtering |
| Appearance | Your CSS controls it | GitHub’s own CSS controls it |

For example, this works on a web page:

```html
<span style="font-size: 2em; color: red">Failed</span>
```

On GitHub, the text remains, but the **inline style is removed**. So converting a stylesheet to inline styles does **not** solve the GitHub problem. An inliner such as [css-inline](https://pypi.org/project/css-inline/) is useful for email, not for retaining styling on GitHub.

You could use an HTML parser or sanitizer to remove the document wrapper and unsupported styling from web HTML, but it cannot preserve features GitHub forbids, such as custom colors or rotated text. Also, simply removing the `<style>` tags is insufficient: their CSS text can become visible, as happened in our experiment.

My recommendation: generate a **shared, unstyled HTML fragment**, then add a stylesheet for the web and inline styles for email. Send the unstyled fragment to GitHub. Where GitHub or email cannot support a feature, provide a readable fallback.

### User

I used jinja to create markdown reports. I am going to use jinja to create html reports.

Are the better ways for rendering? For example NiceGUI renders python structures.

### Assistant

For these reports, **Jinja is a good choice**. It produces standalone HTML strings, which you can save, email, or submit to GitHub. It also lets you see and control the exact tags each destination receives.

[NiceGUI](https://nicegui.io/documentation) is aimed at **interactive web applications**. Its Python components rely on a web application and frontend framework; they are not a straightforward way to produce portable HTML for GitHub and email. It would be useful for a live dashboard, but I wouldn’t use it for these reports.

An alternative closer to what you describe is [Dominate](https://github.com/Knio/dominate): it builds an HTML tree in Python and serializes it to HTML. That can be attractive for highly dynamic tables, but adds a dependency and does not solve GitHub or email compatibility automatically.

#### My recommendation

Keep **Jinja + Python data structures**:

* Prepare table rows, spans, links, and statuses in Python.
* Use Jinja templates or macros to generate the shared HTML fragment.
* Use small destination-specific templates for GitHub, web, and email.

One important detail: your existing [JinjaEnv](../../../octoprobe/src/octoprobe/util_jinja2.py) does **not** enable HTML autoescaping. Enable it for HTML templates so test output and other data cannot accidentally become HTML. Also, your existing [report template](../../../testbed_micropython/src/testbed_micropython/report_test/octoprobe_summary_report.jinja) uses some Markdown-specific values and filters; those need HTML equivalents rather than being reused unchanged.

### User

Save this chat to the end of AGENT_findings.md

