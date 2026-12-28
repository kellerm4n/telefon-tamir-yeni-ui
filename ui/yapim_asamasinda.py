from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel


def yer_tutucu(ekran_adi):
    widget = QWidget()
    duzen = QVBoxLayout()
    duzen.addWidget(QLabel(ekran_adi + " ekrani yapim asamasinda..."))
    widget.setLayout(duzen)
    return widget