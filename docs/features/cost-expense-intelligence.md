# Cost & Expense Intelligence

Local-first personal finance tracker for SHIVAM.

## Features
- Record income and expenses with category, date, and optional note.
- Edit and delete a record after an explicit user action.
- Monthly income, expense, and balance summaries.
- Category-level expense analysis.
- Monthly total or per-category budgets with over-budget indicators.
- Marathi UI and INR formatting.

## Storage and privacy
Records and budgets are stored in the local SHIVAM server's `finance_records.json` file. The file is permission-restricted where supported. No bank connection, payment initiation, cloud sync, or automatic transaction import is included.

## Validation
Frontend unit tests cover monthly summaries, category aggregation, and budget status. The dedicated GitHub Actions workflow runs frontend tests, TypeScript, production build, and Python syntax checks for both server copies.
