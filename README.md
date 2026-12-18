# Personal Expense Analyzer

A Python command-line application for recording expenses, understanding spending patterns and generating charts and summary reports.

## The problem

Individual purchases are easy to record but harder to interpret over time. A list of transactions does not immediately show which categories dominate spending, which payment methods are used most or how monthly totals change.

This project connects entry, persistent storage and analysis in one local workflow.

## Features

- Add, view and delete expenses.
- Record date, category, description, amount and payment method.
- Calculate total and average spending and identify the highest expense.
- Summarise spending by category, payment method and month.
- Generate category and monthly charts.
- Export a text summary report.
- Persist validated records with atomic CSV replacement and a single-writer lock.
- Use decimal arithmetic for money and reject non-finite or over-precision amounts.
- Set monthly budgets, inspect remaining balances and export spreadsheet-safe CSV.

## Tech stack

| Technology | Responsibility |
| --- | --- |
| Python | CLI, application logic and validation |
| Pandas | Tabular analysis |
| Matplotlib | Expense charts |
| CSV | Local persistent storage |

## Run locally

Use Python 3 and run commands from the repository root:

```sh
git clone https://github.com/Uday-deshmukh1/personal-expense-analyzer.git
cd personal-expense-analyzer
python -m venv .venv
```

Activate the environment with `.venv\Scripts\activate` on Windows Command Prompt, `.\.venv\Scripts\Activate.ps1` in PowerShell, or `source .venv/bin/activate` on macOS/Linux.

```sh
python -m pip install -r requirements.txt
python main.py
```

The repository includes an expense CSV. Review its contents before using the application for your own records.

## Example workflow

1. Choose **Add Expense** and enter a date, category, description, amount and payment method.
2. Use **View Expenses** to inspect stored records.
3. Compare **Category Analysis** and **Monthly Analysis**.
4. Choose **Generate Graphs** or **Generate Report** to produce local outputs.

## Architecture and repository guide

`main.py → expense_manager.py → validation / expense model / CSV storage`

Analysis and report modules read the stored records to produce summaries and visualisations.

| Path | Responsibility |
| --- | --- |
| [main.py](main.py) | Interactive menu |
| [expense.py](expense.py) | Expense representation |
| [expense_manager.py](expense_manager.py) | Add, view and delete workflows |
| [data_manager.py](data_manager.py) | CSV access and record IDs |
| [validation.py](validation.py) | Input checks |
| [analyzer.py](analyzer.py) | Spending calculations |
| [report.py](report.py) | Chart and report generation |
| [data/](data/) | Expense records |
| [graphs/](graphs/) | Generated chart directory |
| [reports/](reports/) | Generated report directory |

## Engineering decisions

CSV keeps the application inspectable and easy to run without a database server. Separate modules keep persistence, validation and analysis independent of menu presentation. The tradeoff is that file-based updates are intended for local, single-user use; concurrent editing and account-level access control are not implemented.

## Budgets and exports

Choose **13** to set or view a monthly budget (`YYYY-MM`) and **14** to export CSV. Exports neutralise spreadsheet formula prefixes and refuse to overwrite an existing file or the working database.

Data paths are anchored to the application directory, so launching from another working directory does not create a different database. Set `EXPENSE_DATA_DIR` to use an isolated data directory. Graphs and reports are created next to that data directory. Budget settings are stored in `budgets.json` inside it.

A failed save leaves the previous CSV intact. Invalid CSV records are reported with a row number and never silently discarded. Keep a backup before manually editing records. If a process is forcibly terminated while writing, a `.lock` file may remain: remove it only after confirming that no expense process is running.

## Automated verification

```sh
python -m unittest discover -s tests -v
```

The regression suite covers a real CLI add/restart/read workflow, EOF handling, UPI input, decimal totals, invalid dates and amounts, duplicate IDs, malformed records, failed writes, competing writers, monthly boundaries, formula-safe exports and generated chart/report files. The suite passed locally on the implementation checkout. GitHub Actions runs it on Windows and Linux with Python 3.11 and 3.12.

## Design tradeoffs

This is a local CLI, not a multi-user accounting service. CSV remains the inspectable storage format; a single-writer lock prevents overlapping writes rather than queueing them. Monthly budgets are total-spending limits, not per-category budgets. Charts convert decimal values to floating point only for plotting.

## Further development

- Recurring expenses and per-category budgets.
- A transaction-based SQLite backend if multi-record workflows grow.
- Optional desktop or web presentation over the tested core.
