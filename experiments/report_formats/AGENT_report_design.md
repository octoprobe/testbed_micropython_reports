# Design of the reports

## Terminology

| Topic | Term | Icon | Icon (obsolete) | Comments |
| :-: | :-: | :-: | :-: | - |
| Test outcome | passed | ✅ | ☀️ |  One or more tests passed. |
| Test outcome | flaky | ✅† | 🌦️ | Some tests passed, others failed. |
| Test outcome | failed | ❌ | 🌧️ |  All tests failed. |
| Test outcome | skipped | ↷ | ↷ |  Skipped. |
| Test outcome | xfailed | ✅‡ | - |  Failed. But this is accepted. |
| Test run | success | 🔵 | 🔵 | The test could be executed successfuly. The test outcome is valid. |
| Test run | error | 🔴 | 🔴 | Test test could not be executed. For example the flashing failed. There is NO test outcome. |

Collected icons: ☀️🟢🔵 🔴🟠🟡🔆⛅🌤️🌥️🌦️☁️🌧️🌪️✅❌↷⚠️✅†∼±💥🧨💣🚫

See also: [Jenkins](https://wiki.jenkins-ci.org/JENKINS/Custom-View-Tabs-Plugin.html)

See also: 
* [VSCode Icons](https://code.visualstudio.com/api/references/icons-in-labels)
* [VSCode Icons](https://code.visualstudio.com/docs/debugtest/testing)
* [vscode-codicons](https://github.com/microsoft/vscode-codicons)
* [vscode-codicons-browser](https://microsoft.github.io/vscode-codicons/)

<details>
<summary>Click to expand</summary>
```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>VS Code Codicons Demo</title>

    <!-- Import VS Code Codicons -->
    <link
        rel="stylesheet"
        href="https://cdn.jsdelivr.net/npm/@vscode/codicons@0.0.36/dist/codicon.css"
    />

    <style>
        body {
            font-family: Arial, sans-serif;
            background: #1e1e1e;
            color: #cccccc;
            padding: 30px;
        }

        .codicon {
            font-size: 20px;
            margin-right: 8px;
            vertical-align: middle;
        }

        .icon-list {
            display: flex;
            flex-direction: column;
            gap: 16px;
        }
    </style>
</head>
<body>

    <h2>VS Code Codicons</h2>

    <div class="icon-list">
        <div><i class="codicon codicon-add"></i> Add</div>
        <div><i class="codicon codicon-search"></i> Search</div>
        <div><i class="codicon codicon-settings-gear"></i> Settings</div>
        <div><i class="codicon codicon-filter"></i> Filter</div>
        <div><i class="codicon codicon-file"></i> File</div>
        <div><i class="codicon codicon-folder"></i> Folder</div>
        <div><i class="codicon codicon-check"></i> Check</div>
        <div><i class="codicon codicon-close"></i> Close</div>
        <div><i class="codicon codicon-debug"></i> Debug</div>
    </div>

</body>
</html>
```
</hide>
</details>
