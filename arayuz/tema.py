"""Renk ve yazı ayarları tek yerde tutulur."""

RENKLER = {
    "zemin": "#F3F6F7", "kart": "#FFFFFF", "yazi": "#172F3C",
    "ikincil": "#748590", "vurgu": "#159D91", "kenar": "#E4EBEE",
    "menu": "#142F3B",
}

STIL = """
QWidget { font-family: 'Segoe UI'; font-size: 13px; color: #172F3C; }
QMainWindow, QWidget#uygulamaZemini { background: #F3F6F7; }
QLabel { background: transparent; border: none; }
QLabel#baslik { font-size: 24px; font-weight: 700; }
QLabel#alt_baslik { font-size: 17px; font-weight: 600; }
QLabel#ikincil { color: #748590; font-size: 12px; }
QLabel#kucuk { color: #748590; font-size: 11px; }
QLabel#deger { font-size: 32px; font-weight: 700; }
QFrame#kart { background: white; border: 1px solid #E4EBEE; border-radius: 16px; }
QLabel[rozet='turkuaz'] { color: #117D74; background: #E7F5F1; border-radius: 10px; padding: 5px 10px; font-size: 11px; font-weight: 600; }
QLabel[rozet='sari'] { color: #98652A; background: #FFF2DC; border-radius: 10px; padding: 5px 10px; font-size: 11px; font-weight: 600; }
QLabel[rozet='gri'] { color: #657883; background: #EDF2F4; border-radius: 10px; padding: 5px 10px; font-size: 11px; font-weight: 600; }
QPushButton { background: white; border: 1px solid #DBE5E8; border-radius: 9px; padding: 9px 14px; font-weight: 600; }
QPushButton:hover { background: #F0F7F6; border-color: #A8D4CD; }
QPushButton:pressed { background: #D9EEEA; }
QPushButton:focus { border: 1px solid #159D91; }
QPushButton:disabled { color: #93A3AB; background: #EDF2F4; border-color: #E4EBEE; }
QPushButton[birincil='true'] { color: white; background: #138D82; border-color: #138D82; }
QPushButton[birincil='true']:hover { background: #0C7B72; }
QPushButton[birincil='true']:disabled { background: #8ABFB8; border-color: #8ABFB8; }
QPushButton:checked { color: #117D74; background: #E7F5F1; border-color: #B4DCD4; }
QLineEdit, QDateEdit { background: white; border: 1px solid #DDE6E9; border-radius: 10px; padding: 8px 12px; selection-background-color: #159D91; }
QLineEdit:focus, QDateEdit:focus { border-color: #159D91; }
QComboBox {
    background: #F8FCFB; border: 1px solid #D6E5E5; border-radius: 10px;
    padding: 6px 36px 6px 12px; font-weight: 600; color: #172F3C;
    combobox-popup: 0;
}
QComboBox:hover { border-color: #8AC5BE; background: #F0F9F7; }
QComboBox:focus, QComboBox:on { border-color: #159D91; background: white; }
QComboBox:disabled { color: #93A3AB; background: #F0F4F6; border-color: #E4EBEE; }
QComboBox::drop-down {
    subcontrol-origin: padding; subcontrol-position: top right; width: 32px;
    background: #EAF5F3; border: none; border-left: 1px solid #DCEAEA;
    border-top-right-radius: 9px; border-bottom-right-radius: 9px;
}
QComboBox::drop-down:hover { background: #DFF1ED; }
QComboBox::drop-down:disabled { background: #E9EFF2; border-left-color: #E0E7EB; }
QComboBox::down-arrow { image: none; width: 0px; height: 0px; }
QComboBox QAbstractItemView, QListView#secimListesi {
    background: white; border: 1px solid #C5DCDA; border-radius: 12px;
    padding: 6px; outline: 0; color: #172F3C;
    selection-background-color: #DFF4EF; selection-color: #0D5F58;
}
QComboBox QAbstractItemView::item { min-height: 32px; padding: 4px 10px; border-radius: 7px; }
QComboBox QAbstractItemView::item:hover { background: #EFF8F6; color: #172F3C; }
QComboBox QAbstractItemView::item:selected { background: #DFF4EF; color: #0D5F58; }
QFrame#kart[gecmisSecimleri='true'] { border-color: #D9E6E7; }
QLabel#gecmisAlanAdi { color: #536E75; font-size: 10px; font-weight: 700; }
QDateEdit#gecmisTarih {
    background: #F8FCFB; border: 1px solid #D6E5E5; border-radius: 10px;
    padding: 3px 3px 3px 10px; font-weight: 600;
}
QDateEdit#gecmisTarih:hover { border-color: #8AC5BE; background: #F0F9F7; }
QDateEdit#gecmisTarih:focus { border-color: #159D91; background: white; }
QDateEdit#gecmisTarih::drop-down {
    subcontrol-origin: padding; subcontrol-position: top right; width: 32px;
    background: #EAF5F3; border: none; border-left: 1px solid #DCEAEA;
    border-top-right-radius: 9px; border-bottom-right-radius: 9px;
}
QDateEdit#gecmisTarih QLineEdit { border: none; background: transparent; padding: 0; }
QDateEdit#gecmisTarih::down-arrow { image: none; }
QCalendarWidget#gecmisTakvim { background: white; }
QCalendarWidget#gecmisTakvim QWidget#qt_calendar_navigationbar { background: #153D47; }
QCalendarWidget#gecmisTakvim QToolButton {
    color: white; background: #153D47; border: 0; padding: 5px 7px; font-weight: 600;
}
QCalendarWidget#gecmisTakvim QToolButton:hover { background: #235661; }
QCalendarWidget#gecmisTakvim QToolButton#qt_calendar_prevmonth,
QCalendarWidget#gecmisTakvim QToolButton#qt_calendar_nextmonth { font-size: 18px; min-width: 24px; padding: 0; }
QCalendarWidget#gecmisTakvim QMenu { background: white; color: #172F3C; selection-background-color: #DFF4EF; }
QCalendarWidget#gecmisTakvim QAbstractItemView { background: white; selection-background-color: #137D73; selection-color: white; outline: 0; }
QPushButton#gecmisYenile { background: #EEF7F5; color: #0D6B62; border-color: #D1E5E1; }
QPushButton#gecmisYenile:hover { background: #E0F2ED; border-color: #A6D3CC; }
QScrollArea { background: transparent; border: none; }
QScrollArea > QWidget > QWidget { background: transparent; }
QScrollBar:vertical { width: 7px; background: transparent; margin: 2px; }
QScrollBar::handle:vertical { background: #CCD8DD; min-height: 30px; border-radius: 2px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QProgressBar { background: #EDF2F4; border: none; border-radius: 4px; min-height: 7px; max-height: 7px; text-align: center; }
QProgressBar::chunk { background: #159D91; border-radius: 4px; }
QTableWidget { background: white; border: none; gridline-color: #EEF2F4; selection-background-color: #E7F5F1; selection-color: #172F3C; }
QTableWidget::item { padding: 8px; border-bottom: 1px solid #EEF2F4; }
QHeaderView::section { background: #F7F9FA; color: #748590; border: none; padding: 10px 8px; font-weight: 600; font-size: 11px; }
QToolTip { background: #172F3C; color: white; border: none; padding: 8px; }
QFrame#yanMenu { background: #142F3B; border: none; border-radius: 18px; }
QFrame#yanMenu QLabel { color: #A6BDC6; }
QFrame#yanMenu QLabel#marka { color: white; font-size: 24px; font-weight: 700; }
QFrame#yanMenu QLabel#kucuk { font-size: 12px; }
QFrame#yanMenu QPushButton { color: #B6C9D1; background: transparent; border: none; border-radius: 10px; padding: 13px 16px; text-align: left; font-size: 16px; }
QFrame#yanMenu QPushButton:hover { background: #203E4A; color: white; }
QFrame#yanMenu QPushButton:checked { color: white; background: #24515A; }
QFrame#yanMenu QPushButton:focus { border: 1px solid #50B7AD; }
QFrame#yanMenu QFrame#menuAlt { background: #1E3B47; border: 1px solid #31505C; border-radius: 12px; }
QFrame#yanMenu QLabel#menuAltBaslik { color: #E4F3F4; font-size: 15px; font-weight: 600; }
QPushButton#simgeDugmesi { padding: 9px; min-width: 18px; }
"""
