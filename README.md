
//CSV Filter Dashboard

A PyQt5 desktop application for viewing, sorting, filtering, charting, and exporting CSV data.

//Setup

bashpython -m pip install -r requirements.txt
python csv_dashboard.py

//Use


Click Load CSV and select a CSV file.
Click table headings to sort the visible rows.
Select a filter column and type text in Contains; the table and chart update immediately.
Choose a Chart column — numeric columns are plotted as a bar chart of their values; text columns are plotted as a bar chart of value counts.
Click Export to SQLite and choose (or create) a .db file. The currently filtered rows are written to a table named after the original CSV file.


If the SQLite table already exists, new rows are appended; if it doesn't exist, it is created automatically.

//Error handling


Missing file: if the selected CSV can't be found on disk, a dialog explains this instead of crashing.
Malformed CSV: parser errors, encoding errors, and malformed rows are caught and reported with the underlying error message.
Empty CSV: files with no data rows are rejected with a clear message.
Database write failures: SQLite errors, OS-level errors (e.g. disk full, permission denied), and value errors during export are caught and reported.


//Sample data

sample.csv is included for quick testing.
