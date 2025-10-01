"""
PyQt5 Temperature Plotter with Graph Type Selection

Description:
- A PyQt5 GUI application that loads a CSV file containing a Date column and a Temperature column
  and plots the temperature over a user-selectable date range.
- Users can now choose whether they want to see a Line Graph or a Bar Graph.

Dependencies:
- Python 3.8+
- PyQt5
- pandas
- matplotlib

Install dependencies with:
    pip install PyQt5 pandas matplotlib

Run:
    python pyqt_temperature_plot.py
"""

import sys
import os
from datetime import datetime

from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QFileDialog, QMessageBox, QDateEdit, QGroupBox, QFormLayout,
    QComboBox
)
from PyQt5.QtCore import QDate

import pandas as pd
import matplotlib
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

matplotlib.use('Qt5Agg')


class TemperaturePlotCanvas(FigureCanvas):
    def __init__(self, parent=None, width=6, height=4, dpi=100):
        fig = Figure(figsize=(width, height), dpi=dpi)
        self.ax = fig.add_subplot(111)
        super().__init__(fig)
        self.setParent(parent)

    def plot(self, dates, temps, graph_type="Line", title="Temperature vs Date"):
        self.ax.clear()
        if len(dates) == 0:
            self.ax.text(0.5, 0.5, 'No data for selected range',
                         horizontalalignment='center', verticalalignment='center')
        else:
            if graph_type == "Line":
                self.ax.plot(dates, temps, marker='o', linestyle='-')
            elif graph_type == "Bar":
                self.ax.bar(dates, temps)
            self.ax.set_xlabel('Date')
            self.ax.set_ylabel('Temperature (°C)')
            self.ax.grid(True, linestyle='--', alpha=0.5)
            self.ax.set_title(title)
            self.ax.tick_params(axis='x', rotation=45)
        self.draw()


class TempPlotterApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Temperature Plotter')
        self.resize(900, 600)

        self.dataframe = None
        self.date_col = None
        self.temp_col = None
        self.graph_type = "Line"

        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout()

        # Top controls: file open + date range + buttons
        top_box = QGroupBox('Controls')
        top_layout = QHBoxLayout()

        # File load
        self.load_btn = QPushButton('Open CSV')
        self.load_btn.clicked.connect(self.open_csv)
        self.file_label = QLabel('No file loaded')
        top_layout.addWidget(self.load_btn)
        top_layout.addWidget(self.file_label)

        # Date selectors
        date_group = QGroupBox('Select Date Range')
        date_layout = QFormLayout()
        self.start_date_edit = QDateEdit(calendarPopup=True)
        self.end_date_edit = QDateEdit(calendarPopup=True)
        today = QDate.currentDate()
        self.start_date_edit.setDate(today)
        self.end_date_edit.setDate(today)
        date_layout.addRow('Start Date:', self.start_date_edit)
        date_layout.addRow('End Date:', self.end_date_edit)
        date_group.setLayout(date_layout)

        top_layout.addWidget(date_group)

        # Graph type selector
        self.graph_type_combo = QComboBox()
        self.graph_type_combo.addItems(["Line", "Bar"])
        self.graph_type_combo.currentTextChanged.connect(self.set_graph_type)
        top_layout.addWidget(QLabel("Graph Type:"))
        top_layout.addWidget(self.graph_type_combo)

        # Buttons
        btn_layout = QVBoxLayout()
        self.plot_btn = QPushButton('Plot Selected Range')
        self.plot_btn.clicked.connect(self.plot_range)
        self.plot_btn.setEnabled(False)

        self.reset_btn = QPushButton('Reset Range to Full Data')
        self.reset_btn.clicked.connect(self.reset_range)
        self.reset_btn.setEnabled(False)

        btn_layout.addWidget(self.plot_btn)
        btn_layout.addWidget(self.reset_btn)

        top_layout.addLayout(btn_layout)
        top_box.setLayout(top_layout)

        layout.addWidget(top_box)

        # Canvas
        self.canvas = TemperaturePlotCanvas(self, width=8, height=5, dpi=100)
        layout.addWidget(self.canvas)

        # Footer info
        footer = QLabel('Load a CSV, choose start/end dates, select graph type, then click "Plot Selected Range"')
        layout.addWidget(footer)

        self.setLayout(layout)

    def set_graph_type(self, graph_type):
        self.graph_type = graph_type

    def open_csv(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Open CSV file', os.getcwd(), 'CSV Files (*.csv);;All Files (*)')
        if not path:
            return

        try:
            df = pd.read_csv(path)
        except Exception as e:
            QMessageBox.critical(self, 'Error', f'Failed to read CSV: {e}')
            return

        # Attempt to identify date and temperature columns
        date_col = None
        temp_col = None
        for col in df.columns:
            low = col.strip().lower()
            if 'date' in low or 'day' in low or 'time' in low:
                date_col = col
                break
        for col in df.columns:
            low = col.strip().lower()
            if 'temp' in low or 'temperature' in low or '°c' in low or 'c' == low:
                temp_col = col
                break

        if date_col is None:
            for col in df.columns:
                try:
                    pd.to_datetime(df[col])
                    date_col = col
                    break
                except Exception:
                    continue

        if temp_col is None:
            for col in df.columns:
                if col == date_col:
                    continue
                if pd.api.types.is_numeric_dtype(df[col]):
                    temp_col = col
                    break

        if date_col is None or temp_col is None:
            QMessageBox.critical(self, 'Error', 'Could not find a date column and temperature column automatically.')
            return

        try:
            df[date_col] = pd.to_datetime(df[date_col])
        except Exception as e:
            QMessageBox.critical(self, 'Error', f'Failed to parse dates in column "{date_col}": {e}')
            return

        df = df.sort_values(by=date_col).reset_index(drop=True)

        self.dataframe = df
        self.date_col = date_col
        self.temp_col = temp_col

        self.file_label.setText(os.path.basename(path) + f'  (Date: {self.date_col}, Temp: {self.temp_col})')
        self.plot_btn.setEnabled(True)
        self.reset_btn.setEnabled(True)

        min_date = df[date_col].min().date()
        max_date = df[date_col].max().date()
        self.start_date_edit.setDate(QDate(min_date.year, min_date.month, min_date.day))
        self.end_date_edit.setDate(QDate(max_date.year, max_date.month, max_date.day))

        self._plot_full_data()

    def _plot_full_data(self):
        if self.dataframe is None:
            return
        dates = self.dataframe[self.date_col]
        temps = self.dataframe[self.temp_col]
        self.canvas.plot(dates, temps, graph_type=self.graph_type, title='Full Data')

    def plot_range(self):
        if self.dataframe is None:
            QMessageBox.warning(self, 'No data', 'Please load a CSV first.')
            return

        start_qdate = self.start_date_edit.date()
        end_qdate = self.end_date_edit.date()
        start_dt = datetime(start_qdate.year(), start_qdate.month(), start_qdate.day())
        end_dt = datetime(end_qdate.year(), end_qdate.month(), end_qdate.day())
        if end_dt < start_dt:
            QMessageBox.warning(self, 'Invalid range', 'End date must not be before start date.')
            return

        mask = (self.dataframe[self.date_col].dt.date >= start_dt.date()) & (self.dataframe[self.date_col].dt.date <= end_dt.date())
        sub = self.dataframe.loc[mask]
        if sub.empty:
            QMessageBox.information(self, 'No data', 'There are no records in the selected date range.')
            self.canvas.plot([], [], graph_type=self.graph_type)
            return

        dates = sub[self.date_col]
        temps = sub[self.temp_col]
        self.canvas.plot(dates, temps, graph_type=self.graph_type,
                         title=f'Temperature from {start_dt.date()} to {end_dt.date()}')

    def reset_range(self):
        if self.dataframe is None:
            return
        min_date = self.dataframe[self.date_col].min().date()
        max_date = self.dataframe[self.date_col].max().date()
        self.start_date_edit.setDate(QDate(min_date.year, min_date.month, min_date.day))
        self.end_date_edit.setDate(QDate(max_date.year, max_date.month, max_date.day))
        self._plot_full_data()


def main():
    app = QApplication(sys.argv)
    win = TempPlotterApp()
    win.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()