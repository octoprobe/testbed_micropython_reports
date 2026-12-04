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
esp32 (1099/3🌧️/1🔴)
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
selection in the value's own row. So a tuple is the share this value contributes:

* The tuples of the ticked boxes in one row add up to the total shown next to "Reset filter".
* Unticking a box removes exactly its tuple from the total; ticking an unticked box adds exactly its tuple.
* A box contributing nothing is greyed out and shows `(0/0/0)`.

## Filter: url parameters

The filters may be preset by url parameters, for example:

```
?outcome=failed,flaky&mcu=esp32
```

| Parameter   | Filter    |
| ----------- | --------- |
| `fut`       | FUT       |
| `testgroup` | Testgroup |
| `mcu`       | MCU       |
| `tentacle`  | Tentacle  |
| `outcome`   | Outcome   |

* For a given parameter, only the listed values are checked, all others unchecked.
* Filters without parameter are all checked.
* Values are comma separated and must match exactly (case sensitive).
