import io
import os
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Table, TableStyle


def _register_cyrillic_font():
    font_regular = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    font_bold = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

    if os.path.exists(font_regular):
        pdfmetrics.registerFont(TTFont('DejaVuSans', font_regular))
        pdfmetrics.registerFont(TTFont('DejaVuSans-Bold', font_bold if os.path.exists(font_bold) else font_regular))
        return 'DejaVuSans', 'DejaVuSans-Bold'
    return 'Helvetica', 'Helvetica-Bold'


def generate_order_pdf(order):
    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    font_reg, font_bold = _register_cyrillic_font()

    # --- Шапка, логотип и реквизиты компании ---
    p.setFillColor(colors.HexColor('#dc3545'))
    p.roundRect(20 * mm, height - 32 * mm, 12 * mm, 12 * mm, 2 * mm, fill=1, stroke=0)
    p.setFillColor(colors.white)
    p.setFont(font_bold, 16)
    p.drawString(23.5 * mm, height - 28.5 * mm, 'F')

    p.setFillColor(colors.HexColor('#212529'))
    p.setFont(font_bold, 18)
    p.drawString(35 * mm, height - 26 * mm, 'FAHRENHEIT')
    p.setFont(font_reg, 9)
    p.setFillColor(colors.HexColor('#6c757d'))
    p.drawString(35 * mm, height - 31 * mm, 'Інтернет-магазин електроніки та комплектуючих')

    # Реквизиты справа
    p.setFillColor(colors.HexColor('#212529'))
    p.setFont(font_bold, 9)
    p.drawRightString(width - 20 * mm, height - 23 * mm, 'ТОВ «ФАРЕНГЕЙТ ТЕХ»')
    p.setFont(font_reg, 8.5)
    p.drawRightString(width - 20 * mm, height - 27.5 * mm, 'ЄДРПОУ: 44819203 | ІПН: 448192026591')
    p.drawRightString(width - 20 * mm, height - 32 * mm, 'IBAN: UA213052990000026001050284910 (АТ КБ «ПриватБанк»)')
    p.drawRightString(width - 20 * mm, height - 36.5 * mm, 'м. Одеса, вул. Дерибасівська, 14 | +38 (048) 700-44-11')

    p.setStrokeColor(colors.HexColor('#dee2e6'))
    p.line(20 * mm, height - 41 * mm, width - 20 * mm, height - 41 * mm)

    # --- Заголовок счёта и данные покупателя ---
    p.setFillColor(colors.HexColor('#212529'))
    p.setFont(font_bold, 14)
    p.drawString(20 * mm, height - 51 * mm, f'РАХУНОК-ФАКТУРА № {order.id}')

    p.setFont(font_reg, 10)
    p.drawString(20 * mm, height - 57 * mm, f"Дата оформлення: {order.created_at.strftime('%d.%m.%Y %H:%M')}")
    status_text = 'Оплачено' if order.paid else 'Очікує оплати'
    p.drawString(20 * mm, height - 62.5 * mm, f'Статус оплати: {status_text}')

    p.setFont(font_bold, 10)
    p.drawString(20 * mm, height - 72 * mm, 'Отримувач:')
    p.setFont(font_reg, 10)
    p.drawString(20 * mm, height - 77.5 * mm, f'{order.first_name} {order.last_name} ({order.email})')
    p.drawString(20 * mm, height - 83 * mm, f'Адреса доставки: {order.postal_code}, м. {order.city}, {order.address}')

    # --- Таблица товаров ---
    data = [['№', 'Найменування товару', 'К-сть', 'Ціна (₴)', 'Сума (₴)']]
    for idx, item in enumerate(order.items.all(), start=1):
        data.append([
            str(idx),
            item.product.name[:45],
            f'{item.quantity} шт.',
            f'{item.price:.2f}',
            f'{item.get_cost():.2f}',
        ])

    data.append(['', '', '', 'Сума без знижки:', f'{order.get_total_cost_before_discount():.2f} ₴'])
    if order.discount:
        coupon_label = f' ({order.coupon.code})' if order.coupon else ''
        data.append(['', '', '', f'Знижка {order.discount}%{coupon_label}:', f'-{order.get_discount():.2f} ₴'])
    data.append(['', '', '', 'РАЗОМ ДО СПЛАТИ:', f'{order.get_total_cost():.2f} ₴'])

    table = Table(data, colWidths=[12 * mm, 88 * mm, 20 * mm, 25 * mm, 25 * mm])
    style = TableStyle([
        ('FONTNAME', (0, 0), (-1, 0), font_bold),
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#212529')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('FONTNAME', (0, 1), (-1, -2), font_reg),
        ('FONTNAME', (3, -1), (-1, -1), font_bold),
        ('TEXTCOLOR', (4, -1), (4, -1), colors.HexColor('#dc3545')),
        ('ALIGN', (0, 0), (0, -1), 'CENTER'),
        ('ALIGN', (2, 0), (-1, -1), 'RIGHT'),
        ('GRID', (0, 0), (-1, len(order.items.all())), 0.5, colors.HexColor('#dee2e6')),
        ('LINEABOVE', (3, -1), (-1, -1), 1, colors.HexColor('#212529')),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ])
    table.setStyle(style)

    w, h = table.wrapOn(p, width - 40 * mm, height)
    table.drawOn(p, 20 * mm, height - 93 * mm - h)

    # --- Подпись внизу ---
    p.setFont(font_reg, 8.5)
    p.setFillColor(colors.HexColor('#6c757d'))
    p.drawString(20 * mm, 22 * mm, 'Дякуємо за покупку в магазині Fahrenheit! Документ сформовано автоматично.')

    p.showPage()
    p.save()
    buffer.seek(0)
    return buffer