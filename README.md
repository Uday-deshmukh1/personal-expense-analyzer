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
- Persist records in CSV and validate interactive input.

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

## Next improvements

- Add tests for malformed CSV records, empty datasets and month boundaries.
- Add budgets, recurring expenses and spreadsheet export.
- Consider SQLite if transactional updates or richer queries are needed.
