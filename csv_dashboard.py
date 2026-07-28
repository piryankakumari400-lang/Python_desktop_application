
"""CSV Filter Dashboard - a small PyQt5 desktop CSV explorer."""
 
import csv
import os
import re
import sqlite3
import sys
 
import pandas as pd
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt5.QtCore import Qt 
from PyQt5.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
 
 
class CsvDashboard(QMainWindow):
    def __init__(self):
        super().__init__()
        self.original_data = pd.DataFrame()
        self.filtered_data = pd.DataFrame()
        self.csv_path = None
 
        self.setWindowTitle("CSV Filter Dashboard")
        self.resize(1100, 700)
        self._build_ui()
 
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
 
        controls = QHBoxLayout()
        load_button = QPushButton("Load CSV")
        load_button.clicked.connect(self.load_csv)
        controls.addWidget(load_button)
 
        controls.addWidget(QLabel("Filter column:"))
        self.filter_column = QComboBox()
        self.filter_column.currentTextChanged.connect(self.apply_filter)
        controls.addWidget(self.filter_column)
 
        controls.addWidget(QLabel("Contains:"))
        self.filter_input = QLineEdit()
        self.filter_input.setPlaceholderText("Type to filter rows...")
        self.filter_input.textChanged.connect(self.apply_filter)
        controls.addWidget(self.filter_input, 1)
 
        controls.addWidget(QLabel("Chart column:"))
        self.chart_column = QComboBox()
        self.chart_column.currentTextChanged.connect(self.update_chart)
        controls.addWidget(self.chart_column)
 
        self.export_button = QPushButton("Export to SQLite")
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self.export_sqlite)
        controls.addWidget(self.export_button)
        layout.addLayout(controls)
 
        self.status = QLabel("Load a CSV file to begin.")
        layout.addWidget(self.status)
 
        splitter = QSplitter(Qt.Vertical)
        self.table = QTableWidget()
        self.table.setSortingEnabled(True)
        self.table.setAlternatingRowColors(True)
        splitter.addWidget(self.table)
 
        self.figure = Figure(tight_layout=True)
        self.canvas = FigureCanvas(self.figure)
        splitter.addWidget(self.canvas)
        splitter.setSizes([420, 280])
        layout.addWidget(splitter)
 
    def load_csv(self):
        path, _ = QFileDialog.getOpenFileName(self, "Choose a CSV file", "", "CSV files (*.csv);;All files (*)")
        if not path:
            return
 
        if not os.path.exists(path):
            self.show_error("File not found", "The selected CSV file no longer exists.")
            return
 
        try:
            # The Python engine provides clearer exceptions for irregular CSV files.
            data = pd.read_csv(path, engine="python")
        except FileNotFoundError:
            self.show_error("File not found", "The selected CSV file no longer exists.")
            return
        except (pd.errors.ParserError, UnicodeDecodeError, csv.Error) as error:
            self.show_error("Invalid CSV", f"Could not read this CSV file.\n\n{error}")
            return
        except pd.errors.EmptyDataError:
            self.show_error("Empty CSV", "The CSV file has no columns or data.")
            return
        except Exception as error:
            self.show_error("Could not load CSV", str(error))
            return
 
        if data.empty:
            self.show_error("Empty CSV", "The CSV has no data rows to display.")
            return
 
        self.csv_path = path
        self.original_data = data
        self.filtered_data = data.copy()
        self.filter_input.clear()
        self.filter_column.blockSignals(True)
        self.chart_column.blockSignals(True)
        self.filter_column.clear()
        self.chart_column.clear()
        columns = [str(column) for column in data.columns]
        self.filter_column.addItems(columns)
        # Include every column: numeric columns show values, text columns show counts.
        self.chart_column.addItems(columns)
        self.filter_column.blockSignals(False)
        self.chart_column.blockSignals(False)
        self.export_button.setEnabled(True)
        self.populate_table()
        self.update_chart()
        self.status.setText(f"Loaded {os.path.basename(path)}: {len(data)} rows.")
 
    def apply_filter(self):
        if self.original_data.empty or not self.filter_column.currentText():
            return
        column = self.filter_column.currentText()
        text = self.filter_input.text().strip()
        if text:
            mask = self.original_data[column].astype(str).str.contains(text, case=False, na=False, regex=False)
            self.filtered_data = self.original_data.loc[mask].copy()
        else:
            self.filtered_data = self.original_data.copy()
        self.populate_table()
        self.update_chart()
        self.status.setText(f"Showing {len(self.filtered_data)} of {len(self.original_data)} rows.")
 
    def populate_table(self):
        self.table.setSortingEnabled(False)
        self.table.clear()
        data = self.filtered_data
        self.table.setRowCount(len(data))
        self.table.setColumnCount(len(data.columns))
        self.table.setHorizontalHeaderLabels([str(column) for column in data.columns])
        for row_number, (_, row) in enumerate(data.iterrows()):
            for column_number, value in enumerate(row):
                display = "" if pd.isna(value) else str(value)
                item = QTableWidgetItem(display)
                item.setData(Qt.UserRole, value)
                self.table.setItem(row_number, column_number, item)
        self.table.resizeColumnsToContents()
        self.table.setSortingEnabled(True)
 
    def update_chart(self):
        self.figure.clear()
        axis = self.figure.add_subplot(111)
        column = self.chart_column.currentText()
        if not column:
            axis.text(0.5, 0.5, "Select a column to chart", ha="center", va="center")
        elif self.filtered_data.empty:
            axis.text(0.5, 0.5, "No rows match the current filter", ha="center", va="center")
        else:
            values = pd.to_numeric(self.filtered_data[column], errors="coerce")
            if values.notna().any():
                values = values.dropna()
                axis.bar(range(len(values)), values, color="#3b82f6")
                axis.set_title(f"{column} - filtered data")
                axis.set_xlabel("Filtered row number")
                axis.set_ylabel(column)
            else:
                counts = self.filtered_data[column].fillna("(blank)").astype(str).value_counts()
                axis.bar(counts.index, counts.values, color="#3b82f6")
                axis.set_title(f"{column} - value counts")
                axis.set_xlabel(column)
                axis.set_ylabel("Count")
                axis.tick_params(axis="x", rotation=30)
        self.canvas.draw_idle()
 
    def export_sqlite(self):
        if self.filtered_data.empty:
            self.show_error("Nothing to export", "There are no filtered rows to export.")
            return
        default_name = os.path.splitext(os.path.basename(self.csv_path))[0] + ".db"
        database_path, _ = QFileDialog.getSaveFileName(
            self, "Save SQLite database", default_name, "SQLite databases (*.db *.sqlite);;All files (*)"
        )
        if not database_path:
            return
        if not database_path.lower().endswith((".db", ".sqlite")):
            database_path += ".db"
        table_name = self.safe_table_name(os.path.splitext(os.path.basename(self.csv_path))[0])
        try:
            with sqlite3.connect(database_path) as connection:
                self.filtered_data.to_sql(table_name, connection, if_exists="append", index=False)
        except (sqlite3.Error, OSError, ValueError) as error:
            self.show_error("Database export failed", f"Could not write the database.\n\n{error}")
            return
        QMessageBox.information(self, "Export complete", f"Exported {len(self.filtered_data)} rows to '{table_name}'.")
 
    @staticmethod
    def safe_table_name(filename):
        name = re.sub(r"[^A-Za-z0-9_]", "_", filename)
        if not name or name[0].isdigit():
            name = "csv_" + name
        return name
 
    def show_error(self, title, message):
        QMessageBox.critical(self, title, message)
 
 
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = CsvDashboard()
    window.show()
    sys.exit(app.exec_())