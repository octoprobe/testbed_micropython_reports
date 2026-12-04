* Tabulator
    * https://www.tabulator.info/examples/6.x/#fittowidth
    * https://www.tabulator.info/examples/6.x/#column-groups
    * https://www.tabulator.info/examples/6.x/#column-vertical
    * https://www.tabulator.info/examples/6.x/#frozen-col
    * https://www.tabulator.info/examples/6.x/#frozen-row


* Examples
    * https://www.tabulator.info/examples/6.x/#ajax
    * https://www.tabulator.info/examples/6.x/#filter-header

* Concepts
    * https://petermaerki.github.io/magloop_field/?page=compare

## Filter: the (all/failed/error) tuple

In the "Filter" table, every checkbox label is followed by three numbers, for example:

```
esp32 (1099/3 🌧️/1 🔴)
```

The failed and error counts carry the outcome icon from the data (`outcome_icon.icon`).

The numbers count the test results (rows) for this value:

| Position | Meaning | Example |
| -------- | ------- | ------- |
| all      | number of results with this value, whatever the outcome | 1099 results for `esp32` |
| failed   | how many of those have outcome `failed` | 3 of them failed |
| error    | how many of those have outcome `error`  | 1 of them is an error |

`passed` and `skipped` are not shown separately: they are part of `all`.

The counts take the selection in the *other* filter rows into account, but not the
selection in the value's own row. So `esp32 (1099/3/1)` means: with the current
selection of FUT, Testgroup, Tentacle and Outcome, ticking `esp32` adds 1099 results,
3 failed and 1 error. A value showing `(0/0/0)` matches no result and is greyed out.
