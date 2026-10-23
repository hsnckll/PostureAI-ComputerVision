"""Sayfaların paylaştığı küçük, yeniden kullanılabilir PyQt5 bileşenleri."""

import math
from PyQt5.QtCore import QByteArray, QPointF, QRectF, QSize, Qt
from PyQt5.QtGui import QColor, QFont, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PyQt5.QtSvg import QSvgRenderer
from PyQt5.QtWidgets import (QBoxLayout, QFrame, QGridLayout, QLabel, QPushButton,
                            QSizePolicy, QToolTip, QVBoxLayout, QWidget)


def sayi_var(deger):
    return isinstance(deger, (int, float)) and not isinstance(deger, bool) and math.isfinite(deger)


def deger_yazisi(deger, son_ek="", ondalik=None):
    """Boş değeri sıfıra dönüştürmez; gerçek 0 değerini ise gösterir."""
    if deger is None or (isinstance(deger, (int, float)) and not sayi_var(deger)):
        return "—"
    metin = f"{deger:.{ondalik}f}" if ondalik is not None and sayi_var(deger) else str(deger)
    return metin + son_ek


def sure_yazisi(saniye):
    if not sayi_var(saniye) or saniye < 0:
        return "—"
    saniye = int(saniye)
    saat, kalan = divmod(saniye, 3600)
    dakika, saniye = divmod(kalan, 60)
    return f"{saat} sa {dakika} dk" if saat else f"{dakika} dk {saniye} sn"


def etiket(metin, rol="govde", kaydir=True):
    sonuc = QLabel(str(metin))
    sonuc.setObjectName(rol)
    sonuc.setWordWrap(kaydir)
    sonuc.setTextFormat(Qt.PlainText)
    sonuc.setMinimumWidth(0)
    return sonuc


def dugme(metin, birincil=False):
    sonuc = QPushButton(metin)
    sonuc.setProperty("birincil", birincil)
    sonuc.setCursor(Qt.PointingHandCursor)
    sonuc.setMinimumHeight(36)
    return sonuc


class Kart(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("kart")
        self.setMinimumWidth(0)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.icerik = QVBoxLayout(self)
        self.icerik.setContentsMargins(20, 20, 20, 20)
        self.icerik.setSpacing(12)


class Rozet(QLabel):
    def __init__(self, metin, ton="turkuaz"):
        super().__init__(metin)
        self.setProperty("rozet", ton)
        self.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
        self.setAlignment(Qt.AlignCenter)


def ikon(ad, renk="#637581", boyut=20):
    # Harici görsel/font bağımlılığı olmadan aynı çizgi kalınlığında ikonlar.
    yollar = {
        "genel": '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
        "gecmis": '<path d="M3 11a9 9 0 1 1 2 7M3 4v7h7M12 7v5l3 2"/>',
        "kalibrasyon": '<rect x="3" y="6" width="18" height="14" rx="3"/><path d="m8 6 1-3h6l1 3"/><circle cx="12" cy="13" r="3.5"/>',
        "yapay_zeka": '<path d="M20 15a3 3 0 0 1-3 3H9l-5 3V6a3 3 0 0 1 3-3h10a3 3 0 0 1 3 3zM8 8h8M8 12h5"/>',
        "raporlar": '<path d="M5 3h10l4 4v14H5zM14 3v5h5M8 16v-3M12 16v-5M16 16v-2"/>',
        "logo": '<path d="M2 13h5l3-8 4 15 3-9 2 2h3"/>',
        "ok": '<path d="m9 5 7 7-7 7"/>',
        "kontrol": '<path d="m5 12 4 4L19 6"/>',
        "indirme": '<path d="M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5"/>',
        "oynat": '<path d="m8 4 12 8-12 8z"/>',
        "duraklat": '<path d="M8 4v16M16 4v16"/>',
        "bildirim": '<path d="M6 9a6 6 0 0 1 12 0v6l2 3H4l2-3zM10 21h4"/>',
        "takvim": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4M17 3v4M3 10h18"/>',
        "saat": '<circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/>',
    }
    yollar["kamera"] = yollar["kalibrasyon"]
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{renk}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{yollar.get(ad, yollar["logo"])}</svg>'
    resim = QPixmap(boyut * 2, boyut * 2)
    resim.fill(Qt.transparent)
    cizici = QPainter(resim)
    QSvgRenderer(QByteArray(svg.encode())).render(cizici)
    cizici.end()
    resim.setDevicePixelRatio(2)
    return QIcon(resim)


class UyarlanirIzgara(QWidget):
    """Kart sayısını değiştirmeden, kullanılabilir genişliğe göre sütunları değiştirir."""
    def __init__(self, widgetlar, en_fazla_sutun=4, en_az_genislik=190):
        super().__init__()
        self.widgetlar = list(widgetlar)
        self.en_fazla_sutun = en_fazla_sutun
        self.en_az_genislik = en_az_genislik
        self.sutun_sayisi = 0
        self.izgara = QGridLayout(self)
        self.izgara.setContentsMargins(0, 0, 0, 0)
        self.izgara.setSpacing(16)
        self._yerlestir(en_fazla_sutun)

    def _yerlestir(self, sutun):
        if sutun == self.sutun_sayisi:
            return
        for sira in range(self.en_fazla_sutun):
            self.izgara.setColumnStretch(sira, 0)
        for widget in self.widgetlar:
            self.izgara.removeWidget(widget)
        for sira, widget in enumerate(self.widgetlar):
            self.izgara.addWidget(widget, sira // sutun, sira % sutun)
        for sira in range(sutun):
            self.izgara.setColumnStretch(sira, 1)
        self.sutun_sayisi = sutun

    def resizeEvent(self, olay):
        sutun = max(1, min(self.en_fazla_sutun, (self.width() + 16) // (self.en_az_genislik + 16)))
        if self.en_fazla_sutun == 4 and sutun == 3:
            sutun = 2
        self._yerlestir(sutun)
        super().resizeEvent(olay)


class EsnekSatir(QWidget):
    def __init__(self, sol, sag, esik=780, oranlar=(2, 1)):
        super().__init__()
        self.esik = esik
        self.duzen = QBoxLayout(QBoxLayout.LeftToRight, self)
        self.duzen.setContentsMargins(0, 0, 0, 0)
        self.duzen.setSpacing(18)
        self.duzen.addWidget(sol, oranlar[0])
        self.duzen.addWidget(sag, oranlar[1])

    def resizeEvent(self, olay):
        self.duzen.setDirection(QBoxLayout.LeftToRight if self.width() >= self.esik else QBoxLayout.TopToBottom)
        super().resizeEvent(olay)


class SkorHalkasi(QWidget):
    def __init__(self, deger=None):
        super().__init__()
        self.deger = deger
        self.setMinimumSize(120, 120)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

    def deger_ayarla(self, deger):
        self.deger = max(0, min(100, deger)) if sayi_var(deger) else None
        self.update()

    def sizeHint(self):
        return QSize(170, 170)

    def paintEvent(self, olay):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cap = min(self.width(), self.height()) - 22
        alan = QRectF((self.width() - cap) / 2, (self.height() - cap) / 2, cap, cap)
        p.setPen(QPen(QColor("#E8F1F1"), 10, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(alan, 90 * 16, -360 * 16)
        p.setPen(QPen(QColor("#159D91"), 10, Qt.SolidLine, Qt.RoundCap))
        if sayi_var(self.deger):
            p.drawArc(alan, 90 * 16, -int(360 * 16 * self.deger / 100))
        p.setPen(QColor("#172F3C"))
        p.setFont(QFont("Segoe UI", 26, QFont.DemiBold))
        p.drawText(alan.adjusted(0, -8, 0, -8), Qt.AlignCenter, deger_yazisi(self.deger, "%"))
        p.setPen(QColor("#748590"))
        p.setFont(QFont("Segoe UI", 9))
        p.drawText(alan.adjusted(0, 50, 0, 0), Qt.AlignCenter, "referansa yakın süre")


class CizgiGrafik(QWidget):
    """Qt ile çizilen, boyutu değişebilen ve üzerine gelince değer gösteren grafik."""
    def __init__(self):
        super().__init__()
        self.noktalar = []
        self.birim = "°"
        self.setMinimumHeight(240)
        self.setMouseTracking(True)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def veri_ayarla(self, noktalar, birim="°"):
        self.noktalar = list(noktalar)
        self.birim = birim
        self.update()

    def _alan(self):
        return QRectF(42, 18, max(1, self.width() - 60), max(1, self.height() - 56))

    def paintEvent(self, olay):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setFont(QFont("Segoe UI", 9))
        alan = self._alan()
        degerler = [nokta[1] for nokta in self.noktalar if sayi_var(nokta[1])]
        if not degerler:
            p.setPen(QColor("#748590"))
            p.drawText(self.rect(), Qt.AlignCenter, "Bu tarih için ölçüm kaydı bulunamadı.")
            return
        alt = math.floor(min(degerler) - 2)
        ust = math.ceil(max(degerler) + 2)
        for adim in range(5):
            y = alan.top() + adim * alan.height() / 4
            p.setPen(QPen(QColor("#E7EEF0"), 1, Qt.DashLine))
            p.drawLine(QPointF(alan.left(), y), QPointF(alan.right(), y))
            p.setPen(QColor("#83929B"))
            p.drawText(QRectF(0, y - 10, 33, 20), Qt.AlignRight | Qt.AlignVCenter, f"{ust - adim * (ust - alt) / 4:.0f}{self.birim}")
        konumlar = [QPointF(alan.left() + i * alan.width() / max(1, len(self.noktalar) - 1),
                           alan.bottom() - (v - alt) / (ust - alt) * alan.height())
                    if sayi_var(v) else None for i, (_, v) in enumerate(self.noktalar)]
        yol = QPainterPath()
        onceki_var = False
        for konum in konumlar:
            if konum is None:
                onceki_var = False
            else:
                if onceki_var:
                    yol.lineTo(konum)
                else:
                    yol.moveTo(konum)
                onceki_var = True
        p.setPen(QPen(QColor("#159D91"), 2.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPath(yol)
        # Tek başına kalan dakika da görünür; eksik aralıkların üstünden çizgi geçmez.
        for i, konum in enumerate(konumlar):
            if konum is not None and (i == 0 or konumlar[i - 1] is None) and (i == len(konumlar) - 1 or konumlar[i + 1] is None):
                p.drawEllipse(konum, 3, 3)
        adim_sayisi = min(5, len(self.noktalar))
        p.setPen(QColor("#83929B"))
        for i in range(adim_sayisi):
            index = round(i * (len(self.noktalar) - 1) / max(1, adim_sayisi - 1))
            x = alan.left() + index * alan.width() / max(1, len(self.noktalar) - 1)
            p.drawText(QRectF(x - 25, alan.bottom() + 12, 50, 20), Qt.AlignCenter, self.noktalar[index][0])

    def mouseMoveEvent(self, olay):
        if self.noktalar and self._alan().contains(QPointF(olay.pos())):
            oran = (olay.x() - self._alan().left()) / self._alan().width()
            sira = max(0, min(len(self.noktalar) - 1, round(oran * (len(self.noktalar) - 1))))
            saat, deger = self.noktalar[sira]
            metin = f"{deger:.1f}{self.birim}" if sayi_var(deger) else "Ölçüm yok"
            QToolTip.showText(olay.globalPos(), f"{saat}  ·  {metin}", self)
        else:
            QToolTip.hideText()

    def leaveEvent(self, olay):
        QToolTip.hideText()


class CubukGrafik(QWidget):
    def __init__(self):
        super().__init__()
        self.etiketler, self.degerler = [], []
        self.setMinimumHeight(220)
        self.setMouseTracking(True)

    def veri_ayarla(self, etiketler, degerler):
        self.etiketler, self.degerler = list(etiketler), list(degerler)
        self.update()

    def paintEvent(self, olay):
        if not self.degerler:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        alan = QRectF(8, 30, self.width() - 16, self.height() - 66)
        sutun = alan.width() / len(self.degerler)
        etiket_adimi = max(1, math.ceil(50 / sutun))
        maksimum = max(1, max(self.degerler))
        p.setFont(QFont("Segoe UI", 9))
        for sira, (ad, deger) in enumerate(zip(self.etiketler, self.degerler)):
            yukseklik = deger / maksimum * alan.height()
            genislik = min(40, sutun * 0.5)
            x = alan.left() + sira * sutun + (sutun - genislik) / 2
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#159D91" if sira == len(self.degerler) - 1 else "#C7E6E1"))
            p.drawRoundedRect(QRectF(x, alan.bottom() - yukseklik, genislik, yukseklik), 5, 5)
            p.setPen(QColor("#172F3C"))
            if sutun >= 35:
                p.drawText(QRectF(x - 10, alan.bottom() - yukseklik - 25, genislik + 20, 20), Qt.AlignCenter, str(deger))
            p.setPen(QColor("#748590"))
            if sira % etiket_adimi == 0:
                p.drawText(QRectF(x + genislik / 2 - 25, alan.bottom() + 10, 50, 20), Qt.AlignCenter, ad)

    def mouseMoveEvent(self, olay):
        alan = QRectF(8, 30, self.width() - 16, self.height() - 66)
        if self.degerler and alan.contains(QPointF(olay.pos())):
            sira = min(len(self.degerler) - 1, int((olay.x() - alan.left()) / alan.width() * len(self.degerler)))
            QToolTip.showText(olay.globalPos(), f"{self.etiketler[sira]} · {self.degerler[sira]} uyarı", self)
        else:
            QToolTip.hideText()

    def leaveEvent(self, olay):
        QToolTip.hideText()
