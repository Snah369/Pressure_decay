import csv
import math
import sys

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QApplication,
    QDoubleSpinBox,
    QFormLayout,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure


class PressureLossWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Pressure loss simulation")
        self.resize(920, 680)

        self.central_widget = QWidget(self)
        self.setCentralWidget(self.central_widget)
        self.current_times = []
        self.current_pressures = []

        main_layout = QVBoxLayout(self.central_widget)
        main_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        title = QLabel("Pressure decay over 6 seconds")
        title.setStyleSheet("font-size: 16px; font-weight: bold;")
        main_layout.addWidget(title)

        form_widget = QWidget(self)
        form_layout = QFormLayout(form_widget)
        form_layout.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)

        self.temperature_input = QDoubleSpinBox()
        self.temperature_input.setRange(0.0, 1000.0)
        self.temperature_input.setValue(293.15)
        self.temperature_input.setSuffix(" K")
        self.temperature_input.setDecimals(2)
        form_layout.addRow("Temperature", self.temperature_input)

        self.pressure_input = QDoubleSpinBox()
        self.pressure_input.setRange(0.0, 10000.0)
        self.pressure_input.setValue(1200.0)
        self.pressure_input.setSuffix(" kPa")
        self.pressure_input.setDecimals(2)
        form_layout.addRow("Initial pressure", self.pressure_input)

        self.leakage_input = QDoubleSpinBox()
        self.leakage_input.setRange(0.0, 5.0)
        self.leakage_input.setValue(0.18)
        self.leakage_input.setSingleStep(0.01)
        self.leakage_input.setDecimals(2)
        form_layout.addRow("Leakage coefficient", self.leakage_input)

        self.head_loss_input = QDoubleSpinBox()
        self.head_loss_input.setRange(0.0, 5.0)
        self.head_loss_input.setValue(0.42)
        self.head_loss_input.setSingleStep(0.01)
        self.head_loss_input.setDecimals(2)
        form_layout.addRow("Head loss coefficient", self.head_loss_input)

        button_row = QHBoxLayout()
        calculate_button = QPushButton("Calculate")
        calculate_button.clicked.connect(self.calculate_pressure_decay)
        button_row.addWidget(calculate_button)

        export_button = QPushButton("Download curve")
        export_button.clicked.connect(self.export_curve)
        button_row.addWidget(export_button)

        reset_button = QPushButton("Reset")
        reset_button.clicked.connect(self.reset_inputs)
        button_row.addWidget(reset_button)

        form_layout.addRow(button_row)
        main_layout.addWidget(form_widget)

        self.result_label = QLabel("Result will be shown here")
        self.result_label.setWordWrap(True)
        self.result_label.setStyleSheet("font-size: 14px; padding: 6px;")
        main_layout.addWidget(self.result_label)

        self.figure = Figure(figsize=(8, 4.5), dpi=100)
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.canvas.setMinimumHeight(300)
        main_layout.addWidget(self.canvas)

        self.calculate_pressure_decay()

    def calculate_pressure_decay(self):
        temperature = self.temperature_input.value()
        initial_pressure = self.pressure_input.value()
        leakage = self.leakage_input.value()
        head_loss = self.head_loss_input.value()

        if initial_pressure <= 0:
            self.result_label.setText("Initial pressure must be greater than zero.")
            self.clear_plot()
            return

        times = [t / 10.0 for t in range(61)]
        pressures = []
        thermal_factor = 1.0 + 0.005 * max(temperature - 293.15, 0.0)
        decay_rate = (leakage + head_loss) / thermal_factor

        for t in times:
            pressure = initial_pressure * math.exp(-decay_rate * t)
            pressures.append(pressure)

        self.current_times = list(times)
        self.current_pressures = list(pressures)

        final_pressure = pressures[-1]
        self.result_label.setText(
            f"Pressure after 6 s: {final_pressure:.6f} kPa\n"
            f"Decay rate: {decay_rate:.6f} 1/s"
        )

        self.plot_curve(times, pressures)

    def plot_curve(self, times, pressures):
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        ax.plot(times, pressures, color="#1f77b4", linewidth=2.2)
        ax.set_title("Pressure decrease during 6 seconds")
        ax.set_xlabel("Time (s)")
        ax.set_ylabel("Pressure (kPa)")
        ax.grid(True, linestyle="--", alpha=0.4)
        ax.set_xlim(0, 6)
        ax.set_ylim(0, max(pressures) * 1.05 + 0.1)
        self.figure.tight_layout()
        self.canvas.draw()

    def clear_plot(self):
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        ax.text(0.5, 0.5, "No data yet", ha="center", va="center")
        ax.set_axis_off()
        self.figure.tight_layout()
        self.canvas.draw()

    def export_curve(self):
        if not self.current_times or not self.current_pressures:
            return

        file_path, selected_filter = QFileDialog.getSaveFileName(
            self,
            "Save pressure curve",
            "pressure_curve.csv",
            "CSV files (*.csv);;XY files (*.xy)",
        )
        if not file_path:
            return

        if selected_filter.lower().endswith(".xy") or file_path.lower().endswith(".xy"):
            with open(file_path, "w", encoding="utf-8") as handle:
                for time_value, pressure_value in zip(self.current_times, self.current_pressures):
                    handle.write(f"{time_value:.2f}\t{pressure_value:.2f}\n")
        else:
            with open(file_path, "w", newline="", encoding="utf-8") as handle:
                writer = csv.writer(handle)
                writer.writerow(["time_s", "pressure_kPa"])
                for time_value, pressure_value in zip(self.current_times, self.current_pressures):
                    writer.writerow([f"{time_value:.2f}", f"{pressure_value:.2f}"])

    def reset_inputs(self):
        self.temperature_input.setValue(293.15)
        self.pressure_input.setValue(1200.0)
        self.leakage_input.setValue(0.18)
        self.head_loss_input.setValue(0.42)
        self.calculate_pressure_decay()


def main():
    app = QApplication(sys.argv)
    window = PressureLossWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
