"""Shared display helpers for offline assessment dialogs."""
from PySide6 import QtGui, QtWidgets

COLORS = {"PASS": "#5ee6af", "FAIL": "#ff8585", "INCONCLUSIF": "#f9ca74"}

def table(headers, rows):
    widget = QtWidgets.QTableWidget(len(rows), len(headers))
    widget.setHorizontalHeaderLabels(headers)
    widget.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.ResizeMode.ResizeToContents)
    widget.horizontalHeader().setStretchLastSection(True)
    widget.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
    widget.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows)
    widget.verticalHeader().hide()
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            text = str(value)
            item = QtWidgets.QTableWidgetItem(text)
            item.setToolTip(text)
            if text in COLORS:
                item.setForeground(QtGui.QBrush(QtGui.QColor(COLORS[text])))
            widget.setItem(i, j, item)
    return widget

def title_label(result):
    source = "SYNTHÉTIQUE — démonstration" if result["source"] == "SYNTHETIC" else "EXTERNE — origine non authentifiée"
    title = QtWidgets.QLabel(f"{result['profile']} · {source} · {result['status']}")
    title.setWordWrap(True)
    title.setStyleSheet(f"font-size:17px;font-weight:bold;color:{COLORS[result['status']]}")
    return title

def filterable_table(headers, rows):
    container = QtWidgets.QWidget()
    layout = QtWidgets.QVBoxLayout(container)
    layout.setContentsMargins(0, 0, 0, 0)
    toggle = QtWidgets.QCheckBox("Afficher uniquement les défauts et résultats inconclusifs")
    layout.addWidget(toggle)
    widget = table(headers, rows)
    layout.addWidget(widget, 1)
    def apply(checked):
        for i, row in enumerate(rows):
            widget.setRowHidden(i, checked and row[-1] == "PASS")
    toggle.toggled.connect(apply)
    return container
