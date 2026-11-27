"""Sayfaların paylaştığı küçük, yeniden kullanılabilir PyQt5 bileşenleri."""

import math
from itertools import groupby
from PyQt5.QtCore import QByteArray, QPointF, QRectF, QSize, Qt
from PyQt5.QtGui import QColor, QFont, QIcon, QLinearGradient, QPainter, QPen, QPixmap, QPolygonF
from PyQt5.QtSvg import QSvgRenderer
from PyQt5.QtWidgets import (
    QApplication, QBoxLayout, QComboBox, QFrame, QGridLayout, QLabel, QListView,
    QPushButton, QSizePolicy, QStyle, QStyledItemDelegate, QToolTip, QVBoxLayout, QWidget,
)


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


class _SecimSatirTemsilcisi(QStyledItemDelegate):
    """Açılır liste satırlarını kırpılmadan, yuvarlatılmış seçim vurgusu ve onay işaretiyle çizer."""
    SATIR_YUKSEKLIGI = 38

    def __init__(self, kutu):
        super().__init__(kutu)
        self._kutu = kutu

    def sizeHint(self, option, index):
        temel = super().sizeHint(option, index)
        metin = str(index.data(Qt.DisplayRole) or "")
        fm = option.fontMetrics
        genislik = max(temel.width(), fm.horizontalAdvance(metin) + 52)
        return QSize(genislik, self.SATIR_YUKSEKLIGI)

    def paint(self, painter, option, index):
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        secili_oge = index.row() == self._kutu.currentIndex()
        uzerinde = bool(option.state & QStyle.State_MouseOver)
        vurgulu = bool(option.state & QStyle.State_Selected)

        kutu = QRectF(option.rect).adjusted(2.0, 2.0, -2.0, -2.0)
        if secili_oge:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor("#DFF4EF"))
            painter.drawRoundedRect(kutu, 8.0, 8.0)
        elif uzerinde or vurgulu:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor("#EFF8F6"))
            painter.drawRoundedRect(kutu, 8.0, 8.0)

        yazi_fontu = QFont(option.font)
        if secili_oge:
            yazi_fontu.setWeight(QFont.DemiBold)
        painter.setFont(yazi_fontu)
        painter.setPen(QColor("#0D5F58") if secili_oge else QColor("#172F3C"))
        metin_alani = kutu.adjusted(10.0, 0.0, -28.0, 0.0)
        metin = painter.fontMetrics().elidedText(
            str(index.data(Qt.DisplayRole) or ""), Qt.ElideRight, int(metin_alani.width()),
        )
        painter.drawText(metin_alani, Qt.AlignLeft | Qt.AlignVCenter, metin)

        if secili_oge:
            cx = kutu.right() - 15.0
            cy = kutu.center().y()
            painter.setPen(QPen(QColor("#138D82"), 1.9, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            painter.drawLine(QPointF(cx - 4.0, cy + 0.5), QPointF(cx - 1.2, cy + 3.4))
            painter.drawLine(QPointF(cx - 1.2, cy + 3.4), QPointF(cx + 4.4, cy - 3.0))

        painter.restore()


class SecimKutusu(QComboBox):
    """Proje genelinde tutarlı, açılır listesi kırpılmayan modern seçim kutusu."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._acik = False
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(38)
        self.setMaxVisibleItems(8)

        liste = QListView(self)
        liste.setObjectName("secimListesi")
        liste.setMouseTracking(True)
        liste.setFrameShape(QFrame.NoFrame)
        liste.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        liste.setVerticalScrollMode(QListView.ScrollPerPixel)
        liste.setUniformItemSizes(True)
        liste.setSpacing(0)
        liste.setItemDelegate(_SecimSatirTemsilcisi(self))
        liste.setStyleSheet(
            "QListView#secimListesi {"
            "  background: #FFFFFF;"
            "  border: 1.2px solid #BFD8D6;"
            "  border-radius: 12px;"
            "  padding: 6px;"
            "  outline: 0;"
            "}"
        )
        self.setView(liste)

        kapsayici = liste.window()
        if kapsayici is not None and kapsayici is not self.window():
            kapsayici.setObjectName("secimPopupKapsayici")
            kapsayici.setWindowFlags(
                kapsayici.windowFlags() | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint
            )
            kapsayici.setAttribute(Qt.WA_TranslucentBackground, True)
            kapsayici.setStyleSheet("QFrame#secimPopupKapsayici { background: transparent; border: none; }")

    def showPopup(self):
        self._acik = True
        self.update()
        super().showPopup()

        liste = self.view()
        kapsayici = liste.window()
        if kapsayici is None or kapsayici is self.window():
            return

        adet = self.count()
        gosterilen = max(1, min(adet, self.maxVisibleItems()))
        kaydirma_gerekli = adet > self.maxVisibleItems()
        liste.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded if kaydirma_gerekli else Qt.ScrollBarAlwaysOff)

        satir_h = _SecimSatirTemsilcisi.SATIR_YUKSEKLIGI
        # padding (6 üst + 6 alt) + border (3) + güvenlik payı (3) = 18 px
        ic_yukseklik = gosterilen * satir_h + 18

        fm = self.fontMetrics()
        en_genis = max(
            (fm.horizontalAdvance(self.itemText(i)) for i in range(adet)),
            default=100,
        )
        hedef_genislik = max(self.width(), en_genis + (72 if kaydirma_gerekli else 60))

        ekran = QApplication.desktop().availableGeometry(self)
        sol_ust = self.mapToGlobal(self.rect().bottomLeft())
        x = max(ekran.left() + 6, min(sol_ust.x(), ekran.right() - hedef_genislik - 6))
        y = sol_ust.y() + 4
        if y + ic_yukseklik > ekran.bottom() - 8:
            yukari_y = self.mapToGlobal(self.rect().topLeft()).y() - ic_yukseklik - 4
            if yukari_y >= ekran.top() + 8:
                y = yukari_y

        kapsayici.setFixedSize(hedef_genislik, ic_yukseklik)
        kapsayici.move(x, y)

    def hidePopup(self):
        self._acik = False
        super().hidePopup()
        self.update()

    def paintEvent(self, olay):
        super().paintEvent(olay)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        renk = "#93A3AB" if not self.isEnabled() else ("#138D82" if self._acik else "#327F78")
        p.setPen(QPen(QColor(renk), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        x = self.width() - 16.0
        y = self.height() / 2.0
        if self._acik:
            p.drawLine(QPointF(x - 3.6, y + 1.8), QPointF(x, y - 1.8))
            p.drawLine(QPointF(x, y - 1.8), QPointF(x + 3.6, y + 1.8))
        else:
            p.drawLine(QPointF(x - 3.6, y - 1.6), QPointF(x, y + 2.0))
            p.drawLine(QPointF(x, y + 2.0), QPointF(x + 3.6, y - 1.6))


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
        self.seriler = []
        self.bos_araliklar = []
        self.birim = "°"
        self.sifirdan_baslat = False
        self.setMinimumHeight(240)
        self.setMouseTracking(True)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def veri_ayarla(self, noktalar, birim="°", seriler=None, *, sifirdan_baslat=False):
        self.noktalar = list(noktalar)
        self.seriler = list(seriler or [])
        self.bos_araliklar.clear()
        sira = 0
        for gecerli, grup in groupby(self.noktalar, key=lambda nokta: sayi_var(nokta[1])):
            son = sira + sum(1 for _ in grup)
            if not gecerli:
                self.bos_araliklar.append((sira, son - 1))
            sira = son
        if self.noktalar and not self.seriler:
            self.seriler = [{"referans": None, "baseline_id": None,
                             "degerler": [deger for _, deger in self.noktalar]}]
        self.birim = birim
        self.sifirdan_baslat = sifirdan_baslat
        self.update()

    def _alan(self):
        return QRectF(42, 18, max(1, self.width() - 60), max(1, self.height() - 56))

    def paintEvent(self, olay):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setFont(QFont("Segoe UI", 9))
        alan = self._alan()
        degerler = [deger for seri in self.seriler for deger in seri["degerler"] if sayi_var(deger)]
        if not degerler:
            p.setPen(QColor("#748590"))
            p.drawText(self.rect(), Qt.AlignCenter, "Bu tarih için ölçüm kaydı bulunamadı.")
            return
        degerler += [seri["referans"] for seri in self.seriler if sayi_var(seri["referans"])]
        alt = 0 if self.sifirdan_baslat and min(degerler) >= 0 else math.floor(min(degerler) - 2)
        ust = math.ceil(max(degerler) + 2)
        adim_genisligi = alan.width() / max(1, len(self.noktalar) - 1)
        self._bos_araliklari_ciz(p, alan, adim_genisligi)
        for adim in range(5):
            y = alan.top() + adim * alan.height() / 4
            p.setPen(QPen(QColor("#E7EEF0"), 1, Qt.DashLine))
            p.drawLine(QPointF(alan.left(), y), QPointF(alan.right(), y))
            p.setPen(QColor("#83929B"))
            p.drawText(QRectF(0, y - 10, 33, 20), Qt.AlignRight | Qt.AlignVCenter, f"{ust - adim * (ust - alt) / 4:.0f}{self.birim}")
        def y_degeri(deger):
            return alan.bottom() - (deger - alt) / (ust - alt) * alan.height()

        referans_etiketleri = []
        for seri in self.seriler:
            cizgiler, parca = [], []
            for i, deger in enumerate(seri["degerler"]):
                if sayi_var(deger):
                    x = alan.center().x() if len(self.noktalar) == 1 else alan.left() + i * adim_genisligi
                    parca.append(QPointF(x, y_degeri(deger)))
                elif parca:
                    cizgiler.append(parca)
                    parca = []
            if parca:
                cizgiler.append(parca)
            referans = seri["referans"]
            if sayi_var(referans) and cizgiler:
                referans_y = y_degeri(referans)
                for parca in cizgiler:
                    for a, b in zip(parca, parca[1:]):
                        self._farki_boya(p, a, b, referans_y)
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(QColor("#596D92"), 1.65, Qt.DashLine))
                if len(self.seriler) == 1:
                    p.drawLine(QPointF(alan.left(), referans_y), QPointF(alan.right(), referans_y))
                    referans_etiketleri.append((alan.right(), referans_y, f"Referans {referans:.1f}{self.birim}"))
                else:
                    for parca in cizgiler:
                        sol = max(alan.left(), parca[0].x() - 6)
                        sag = min(alan.right(), parca[-1].x() + 6)
                        p.drawLine(QPointF(sol, referans_y), QPointF(sag, referans_y))
                    referans_etiketleri.append((sag, referans_y, f"#{seri['baseline_id']} · {referans:.1f}{self.birim}"))
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor("#159D91"), 2.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            for parca in cizgiler:
                if len(parca) == 1:
                    p.drawEllipse(parca[0], 3, 3)
                else:
                    p.drawPolyline(QPolygonF(parca))
        adim_sayisi = min(5, len(self.noktalar))
        p.setPen(QColor("#83929B"))
        for i in range(adim_sayisi):
            index = round(i * (len(self.noktalar) - 1) / max(1, adim_sayisi - 1))
            x = alan.center().x() if len(self.noktalar) == 1 else alan.left() + index * adim_genisligi
            p.drawText(QRectF(x - 25, alan.bottom() + 12, 50, 20), Qt.AlignCenter, self.noktalar[index][0])
        p.setFont(QFont("Segoe UI", 9, QFont.DemiBold))
        yerlesenler = []
        for x, y, metin in referans_etiketleri:
            genislik = p.fontMetrics().horizontalAdvance(metin) + 14
            kutu = QRectF(min(max(alan.left(), x - genislik), alan.right() - genislik),
                           y - 23 if y - 23 >= alan.top() else y + 4, genislik, 19)
            while any(kutu.intersects(onceki) for onceki in yerlesenler):
                if kutu.x() - genislik - 5 < alan.left():
                    break
                kutu.translate(-genislik - 5, 0)
            p.setPen(QPen(QColor("#D6E0EF"), 1))
            p.setBrush(QColor("#F5F8FD"))
            p.drawRoundedRect(kutu, 5, 5)
            p.setPen(QColor("#394E73"))
            p.drawText(kutu, Qt.AlignCenter, metin)
            yerlesenler.append(kutu)

    def _bos_araliklari_ciz(self, p, alan, adim_genisligi):
        p.save()
        p.setFont(QFont("Segoe UI", 9, QFont.DemiBold))
        metin = "Ölçüm yok"
        etiket_genisligi = p.fontMetrics().horizontalAdvance(metin) + 20
        for ilk, son in self.bos_araliklar:
            sol = max(alan.left(), alan.left() + (ilk - 0.5) * adim_genisligi)
            sag = min(alan.right(), alan.left() + (son + 0.5) * adim_genisligi)
            bant = QRectF(sol, alan.top(), sag - sol, alan.height())
            p.fillRect(bant, QColor("#F2F5F6"))
            if bant.width() >= etiket_genisligi + 16:
                etiket = QRectF(bant.center().x() - etiket_genisligi / 2,
                                 bant.top() + 10, etiket_genisligi, 23)
                p.setBrush(QColor("#E7EDF0"))
                p.setPen(Qt.NoPen)
                p.drawRoundedRect(etiket, 6, 6)
                p.setPen(QColor("#465C67"))
                p.drawText(etiket, Qt.AlignCenter, metin)
        p.restore()

    @staticmethod
    def _farki_boya(p, a, b, y):
        if (a.y() - y) * (b.y() - y) < 0:
            x = a.x() + (b.x() - a.x()) * (y - a.y()) / (b.y() - a.y())
            kesisim = QPointF(x, y)
            araliklar = ((a, kesisim), (kesisim, b))
        else:
            araliklar = ((a, b),)
        p.setPen(Qt.NoPen)
        for ilk, son in araliklar:
            p.setBrush(QColor(222, 151, 82, 46) if (ilk.y() + son.y()) / 2 < y
                       else QColor(36, 146, 154, 42))
            p.drawPolygon(QPolygonF([ilk, son, QPointF(son.x(), y), QPointF(ilk.x(), y)]))

    def mouseMoveEvent(self, olay):
        if self.noktalar and self._alan().contains(QPointF(olay.pos())):
            oran = (olay.x() - self._alan().left()) / self._alan().width()
            sira = max(0, min(len(self.noktalar) - 1, round(oran * (len(self.noktalar) - 1))))
            saat = self.noktalar[sira][0]
            if not sayi_var(self.noktalar[sira][1]):
                for ilk, son in self.bos_araliklar:
                    if ilk <= sira <= son:
                        if ilk != son:
                            saat = f"{self.noktalar[ilk][0]} – {self.noktalar[son][0]}"
                        QToolTip.showText(olay.globalPos(), f"{saat}\nÖlçüm yok", self)
                        return
            satirlar = []
            for seri in self.seriler:
                deger = seri["degerler"][sira]
                if not sayi_var(deger):
                    continue
                metin = f"{deger:.1f}{self.birim}"
                referans = seri["referans"]
                if sayi_var(referans):
                    metin += f" · Referans #{seri['baseline_id']} {referans:.1f}{self.birim} · Fark {deger - referans:+.1f}{self.birim}"
                satirlar.append(metin)
            QToolTip.showText(olay.globalPos(), "\n".join([saat, *(satirlar or ["Ölçüm yok"])]), self)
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
