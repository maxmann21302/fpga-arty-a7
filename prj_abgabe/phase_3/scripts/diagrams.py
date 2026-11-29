"""Technische Grafiken fuer die Phase-III-Dokumentation (Pillow)."""
from pathlib import Path
import math

from PIL import Image, ImageDraw, ImageFont

INK = "#20272B"
RED = "#C92C38"
TEAL = "#007F86"
GRAY = "#56646B"
LIGHT = "#F2F5F6"
MUTED = "#C9D1D5"
MUTED_TEXT = "#A3AEB4"
HOT_FILL = "#FCEDEE"
ORANGE = "#E67700"
ORANGE_FILL = "#FFF4E5"
SEG_ON = "#E8282F"
SEG_OFF_LIGHT = "#F1E4E5"
SEG_OFF_DARK = "#373E43"
PANEL = "#1E2326"
LED_ON = "#2FB344"
LED_OFF = "#E4E8EA"

PATTERNS = ["0111111", "0000110", "1011011", "1001111", "1100110",
            "1101101", "1111101", "0000111", "1111111", "1101111"]
SYMBOLS = {"°": "1100011", "C": "0111001", "-": "1000000"}

STYLE = {
    "hot": dict(outline=RED, fill=HOT_FILL, width=4, title=INK, body=GRAY),
    "on": dict(outline=TEAL, fill=LIGHT, width=3, title=INK, body=GRAY),
    "ext": dict(outline=ORANGE, fill=ORANGE_FILL, width=3, title=INK, body=GRAY),
    "off": dict(outline=MUTED, fill="#FAFBFB", width=2, title=MUTED_TEXT, body=MUTED_TEXT),
}
LINE = {"hot": (RED, 5), "on": (INK, 3), "ext": (ORANGE, 3), "off": (MUTED, 2)}


# --------------------------------------------------------------------------- Grundelemente

def font(size, bold=False, mono=False):
    name = "consola.ttf" if mono else ("calibrib.ttf" if bold else "calibri.ttf")
    path = Path("C:/Windows/Fonts") / name
    return ImageFont.truetype(str(path), size) if path.exists() else ImageFont.load_default(size=size)


def canvas(width, height, title):
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)
    draw.text((40, 26), title, font=font(38, True), fill=INK)
    return image, draw


def text_lines(draw, cx, cy, items, spacing=6):
    heights = [item[1].size + spacing for item in items]
    top = cy - sum(heights) / 2
    for (text, fnt, color), height in zip(items, heights):
        draw.text((cx, top), text, font=fnt, fill=color, anchor="ma")
        top += height


def box(draw, xy, title, body="", status="on", title_size=24, body_size=20, radius=10):
    style = STYLE[status]
    draw.rounded_rectangle(xy, radius=radius, fill=style["fill"], outline=style["outline"], width=style["width"])
    items = [(line, font(title_size, True), style["title"]) for line in title.split("\n")]
    if body:
        items += [(line, font(body_size), style["body"]) for line in body.split("\n")]
    text_lines(draw, (xy[0] + xy[2]) / 2, (xy[1] + xy[3]) / 2, items)


def state(draw, cx, cy, rx, ry, title, body="", status="on", title_size=32, body_size=21):
    style = STYLE[status]
    draw.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=style["fill"], outline=style["outline"], width=style["width"] + 1)
    items = [(title, font(title_size, True), style["title"])]
    items += [(line, font(body_size), style["body"]) for line in body.split("\n") if line]
    text_lines(draw, cx, cy, items)


def diamond(draw, cx, cy, w, h, text, status="on", size=22):
    style = STYLE[status]
    points = [(cx, cy - h / 2), (cx + w / 2, cy), (cx, cy + h / 2), (cx - w / 2, cy)]
    draw.polygon(points, fill=style["fill"], outline=style["outline"], width=style["width"])
    text_lines(draw, cx, cy, [(line, font(size, True), INK) for line in text.split("\n")])


def dashed_line(draw, p0, p1, color, width, dash=12, gap=8):
    length = math.dist(p0, p1)
    if length == 0:
        return
    ux, uy = (p1[0] - p0[0]) / length, (p1[1] - p0[1]) / length
    position = 0
    while position < length:
        end = min(position + dash, length)
        draw.line((p0[0] + ux * position, p0[1] + uy * position, p0[0] + ux * end, p0[1] + uy * end),
                  fill=color, width=width)
        position = end + gap


def arrow(draw, points, status="on", head=True, dashed=False, color=None, width=None):
    line_color, line_width = LINE[status]
    color = color or line_color
    width = width or line_width
    for p0, p1 in zip(points, points[1:]):
        if dashed:
            dashed_line(draw, p0, p1, color, width)
        else:
            draw.line((*p0, *p1), fill=color, width=width)
    for point in points[1:-1]:
        r = width / 2
        draw.ellipse((point[0] - r, point[1] - r, point[0] + r, point[1] + r), fill=color)
    if head:
        (x0, y0), (x1, y1) = points[-2], points[-1]
        angle = math.atan2(y1 - y0, x1 - x0)
        size = 10 + width * 1.5
        left = (x1 - size * math.cos(angle) + size * 0.5 * math.sin(angle),
                y1 - size * math.sin(angle) - size * 0.5 * math.cos(angle))
        right = (x1 - size * math.cos(angle) - size * 0.5 * math.sin(angle),
                 y1 - size * math.sin(angle) + size * 0.5 * math.cos(angle))
        draw.polygon([(x1, y1), left, right], fill=color)


def dot(draw, point, status="on", radius=6):
    color = LINE[status][0]
    draw.ellipse((point[0] - radius, point[1] - radius, point[0] + radius, point[1] + radius), fill=color)


def label(draw, xy, text, size=19, color=GRAY, bold=False, anchor="la"):
    draw.text(xy, text, font=font(size, bold), fill=color, anchor=anchor)


def info_panel(draw, xy, lines, size=23):
    draw.rounded_rectangle(xy, radius=10, fill=LIGHT)
    for index, line in enumerate(lines):
        label(draw, (xy[0] + 24, xy[1] + 14 + index * (size + 19)), line, size, INK if index == 0 else GRAY, index == 0)


def segment_polygons(x, y, w, h=None):
    h = h or 1.8 * w
    t = 0.18 * w
    g = 0.04 * w
    left, right = x + t / 2, x + w - t / 2
    top, mid, bottom = y + t / 2, y + h / 2, y + h - t / 2

    def horizontal(x1, x2, yc):
        return [(x1, yc), (x1 + t / 2, yc - t / 2), (x2 - t / 2, yc - t / 2),
                (x2, yc), (x2 - t / 2, yc + t / 2), (x1 + t / 2, yc + t / 2)]

    def vertical(xc, y1, y2):
        return [(xc, y1), (xc + t / 2, y1 + t / 2), (xc + t / 2, y2 - t / 2),
                (xc, y2), (xc - t / 2, y2 - t / 2), (xc - t / 2, y1 + t / 2)]

    return [
        horizontal(left + g, right - g, top),      # a
        vertical(right, top + g, mid - g),         # b
        vertical(right, mid + g, bottom - g),      # c
        horizontal(left + g, right - g, bottom),   # d
        vertical(left, mid + g, bottom - g),       # e
        vertical(left, top + g, mid - g),          # f
        horizontal(left + g, right - g, mid),      # g
    ]


def draw_digit(draw, x, y, w, pattern, on=SEG_ON, off=SEG_OFF_LIGHT, letters=False, h=None):
    polygons = segment_polygons(x, y, w, h)
    for index, polygon in enumerate(polygons):
        lit = pattern is not None and pattern[6 - index] == "1"
        draw.polygon(polygon, fill=on if lit else off)
        if letters:
            cx = sum(p[0] for p in polygon) / 6
            cy = sum(p[1] for p in polygon) / 6
            draw.text((cx, cy), "abcdefg"[index], font=font(int(w * 0.16), True),
                      fill="white" if lit else GRAY, anchor="mm")


def pattern_of(char):
    return PATTERNS[int(char)] if char.isdigit() else SYMBOLS.get(char)


def mini_display(draw, x, y, text, digit_w=34):
    pad = 12
    width = pad * 3 + digit_w * 2
    height = digit_w * 1.8 + pad * 2
    draw.rounded_rectangle((x, y, x + width, y + height), radius=8, fill=PANEL)
    for index, char in enumerate(text):
        draw_digit(draw, x + pad + index * (digit_w + pad), y + pad, digit_w, pattern_of(char), on="#FF3B3B", off=SEG_OFF_DARK)
    return width, height


def two_digits(value):
    """Anzeige wie im RTL: zweistellig mit fuehrender Null; Text (z. B. "°C") unveraendert."""
    if value is None:
        return "  "
    return value if isinstance(value, str) else f"{value:02d}"


def dual_display(draw, x, y, left, right, digit_w=30, gap=14, captions=None):
    """Beide Pmod SSD nebeneinander: links JC/JD, rechts JA/JB."""
    width, height = mini_display(draw, x, y, two_digits(left), digit_w)
    mini_display(draw, x + width + gap, y, two_digits(right), digit_w)
    if captions:
        label(draw, (x + width / 2, y + height + 6), captions[0], max(14, digit_w // 2), GRAY, True, "ma")
        label(draw, (x + width * 1.5 + gap, y + height + 6), captions[1], max(14, digit_w // 2), GRAY, True, "ma")
    return 2 * width + gap, height


def switch_row(draw, x, y, bits):
    label(draw, (x, y + 4), "Schalter:", 20, GRAY, True)
    for index in range(4):
        sw = 3 - index
        left = x + 100 + index * 62
        on = bits[index] == "1"
        draw.rounded_rectangle((left, y, left + 44, y + 54), radius=6, fill=TEAL if on else "#E4E8EA",
                               outline=TEAL if on else MUTED, width=2)
        knob = y + 4 if on else y + 30
        draw.rounded_rectangle((left + 6, knob, left + 38, knob + 20), radius=4, fill="white")
        label(draw, (left + 22, y + 60), f"SW{sw}", 16, GRAY, True, "ma")


def led(draw, cx, cy, mode, r=18):
    """mode: '1' an, '0' aus, 'x' Sekundenpuls (wechselt), 'b' blinkt 2 Hz."""
    if mode == "1":
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=LED_ON, outline=INK, width=2)
    elif mode == "x":
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=LED_OFF, outline=INK, width=2)
        draw.pieslice((cx - r, cy - r, cx + r, cy + r), 90, 270, fill=LED_ON)
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=INK, width=2)
    elif mode == "b":
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill="#FFD43B", outline=RED, width=3)
        for k in range(8):
            a = k * math.pi / 4
            draw.line((cx + (r + 4) * math.cos(a), cy + (r + 4) * math.sin(a),
                       cx + (r + 11) * math.cos(a), cy + (r + 11) * math.sin(a)), fill=RED, width=2)
    else:
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=LED_OFF, outline=MUTED, width=2)


def led_row(draw, x, y, modes, gap=58, r=16, names=True):
    for index, mode in enumerate(modes):
        cx = x + index * gap
        led(draw, cx, y, mode, r)
        if names:
            label(draw, (cx, y + r + 8), f"LD{7 - index}", 15, GRAY, True, "ma")


def wave_level(draw, x0, y, width_per_unit, levels, high, low, color, width=4):
    points = []
    for index, level in enumerate(levels):
        yy = high if level else low
        xa = x0 + index * width_per_unit
        if points and points[-1][1] != yy:
            points.append((xa, yy))
        elif not points:
            points.append((xa, yy))
        points.append((xa + width_per_unit, yy))
    draw.line(points, fill=color, width=width)


def step_line(draw, changes, x_end, high, low, color, width=4):
    """changes: [(x, level), ...] – Rechtecksignal mit Flanken an den x-Positionen."""
    points = []
    for x, level in changes:
        y = high if level else low
        if points:
            points.append((x, points[-1][1]))
        points.append((x, y))
    points.append((x_end, points[-1][1]))
    draw.line(points, fill=color, width=width)


def pulse_line(draw, x0, x1, low, high, starts, w=10, color=TEAL, width=4):
    points = [(x0, low)]
    for x in starts:
        points += [(x, low), (x, high), (x + w, high), (x + w, low)]
    points.append((x1, low))
    draw.line(points, fill=color, width=width)


def bus(draw, y, segments, size=20, h=50, hot=()):
    """segments: [(x_start, x_end, text), ...] als Bus-Darstellung."""
    for index, (xa, xb, text) in enumerate(segments):
        xa = xa + (8 if index else 0)
        is_hot = text in hot
        draw.polygon([(xa, y + h / 2), (xa + 10, y), (xb - 10, y), (xb, y + h / 2), (xb - 10, y + h), (xa + 10, y + h)],
                     outline=INK, fill="#FFF7E8" if is_hot else "#E9F5F6", width=2)
        label(draw, ((xa + xb) / 2, y + h / 2), text, size, RED if is_hot else INK, True, "mm")


def burst(draw, xa, xb, high, low, period=8, color=RED, width=2):
    x = xa
    while x + period <= xb:
        draw.line([(x, low), (x, high), (x + period / 2, high), (x + period / 2, low), (x + period, low)], fill=color, width=width)
        x += period


def time_axis(draw, x0, x1, y_top, y_bottom, ticks, size=19):
    for x, text in ticks:
        dashed_line(draw, (x, y_top), (x, y_bottom), MUTED, 1, 6, 6)
        label(draw, (x, y_bottom + 8), text, size, GRAY, anchor="ma")


# --------------------------------------------------------------------------- Signalfluss

def signal_flow(path):
    image, draw = canvas(1600, 760, "PHASE 3  |  SIGNALFLUSS DER DIGITALEN UHR MIT WECKER")
    box(draw, (360, 95, 940, 165), "SW0 … SW3  |  BTN0 … BTN3", "Entprellung, Auto-Repeat, Tasten-Routing", "on", 22, 18)
    row = [(40, "100 MHz", "Systemtakt (E3)", "on"), (360, "Zeitbasis", "tick_gen: 1 s", "on"),
           (680, "Uhrwerk", "HH:MM:SS, 24 h\nStellen ohne Übertrag", "hot"),
           (1000, "Anzeige-MUX", "SW2 > SW1 > Temp.\n> SW0 > normal", "on"), (1320, "2 × Pmod SSD", "JC/JD links\nJA/JB rechts", "on")]
    for x, title, body, status in row:
        box(draw, (x, 230, x + 260, 380), title, body, status, 26, 19)
    for x, *_ in row[:-1]:
        arrow(draw, [(x + 260, 305), (x + 320, 305)], "on")
    arrow(draw, [(810, 165), (810, 230)], "on")
    box(draw, (360, 450, 620, 560), "XADC", "Chiptemperatur\n→ temp_sensor (°C)", "on", 26, 19)
    box(draw, (680, 450, 940, 560), "Wecker", "Weckzeit + Automat\nAUS / BEREIT / KLINGELT", "hot", 26, 19)
    box(draw, (1320, 450, 1580, 560), "Piezo + LEDs", "JA1  |  LD4 … LD7", "hot", 26, 19)
    arrow(draw, [(810, 380), (810, 450)], "hot")
    label(draw, (798, 398), "hh:mm, Minutenwechsel", 18, RED, True, "ra")
    arrow(draw, [(940, 130), (972, 130), (972, 480), (940, 480)], "on")
    arrow(draw, [(940, 530), (1320, 530)], "hot")
    label(draw, (1196, 500), "ringing", 18, RED, True)
    arrow(draw, [(810, 560), (810, 605), (1100, 605), (1100, 380)], "on")
    label(draw, (830, 612), "Weckzeit", 18, GRAY, True)
    arrow(draw, [(490, 560), (490, 640), (1180, 640), (1180, 380)], "on")
    label(draw, (505, 647), "temp_c", 18, GRAY, True)
    draw.line((40, 695, 1580, 695), fill=RED, width=4)
    label(draw, (40, 705), "Reset (ck_rst): asynchron anfordern, synchron freigeben → alle Register  |  ein Systemtakt, Zählen nur über 1-Takt-Freigabepulse", 20, GRAY)
    image.save(path)


# --------------------------------------------------------------------------- Architektur

ARCH = {
    None: dict(title="GESAMTARCHITEKTUR  |  phase3_top", bits=None, show=None, leds=None, info=[
        "Eine Taktdomäne (100 MHz). Eingänge werden synchronisiert/entprellt, das Tasten-Routing verteilt die Tastenpulse je nach Betriebsart.",
        "time_core zählt HH:MM:SS, alarm_ctrl vergleicht beim Minutenwechsel mit der Weckzeit, temp_sensor liest den XADC – alle laufen immer.",
        "Der Anzeige-MUX wählt nach Priorität, was die zwei SSD zeigen; buzzer und LED-Logik melden das Klingeln akustisch und optisch.",
    ]),
    "normal": dict(title="NORMALBETRIEB  |  ANZEIGE HH | MM", bits="0000", show=(7, 30), leds="x000", info=[
        "time_core zählt mit tick_gen (DIV = CLK_HZ) jede Sekunde; der Anzeige-MUX zeigt links Stunden, rechts Minuten.",
        "Beide Anzeigepfade: to_bcd2 zerlegt 0 … 99 in Zehner/Einer, ssd_driver multiplexen je SSD mit 1 ms pro Ziffer.",
        "Weckzeit, Temperatur und Wecker-Automat laufen im Hintergrund; eine Taste würde 3 s die Temperatur zeigen.",
    ]),
    "sekunden": dict(title="SW0 = 1  |  ANZEIGE MM | SS", bits="0001", show=(30, 45), leds="x000", info=[
        "Gleicher Datenpfad wie im Normalbetrieb – der Anzeige-MUX wählt nur andere Werte: links Minuten, rechts Sekunden.",
        "Die Uhr läuft unverändert weiter; SW0 beeinflusst weder Zählung noch Wecker.",
        "SW1, SW2 und eine laufende Temperaturanzeige haben Vorrang vor SW0.",
    ]),
    "zeit": dict(title="SW1 = 1  |  UHRZEIT STELLEN", bits="0010", show=(7, 30), leds="0010", info=[
        "set_time = SW1 and not SW2: tick_gen in time_core steht (en = 0, clr = 1), die Sekunden werden 00.",
        "Das Tasten-Routing gibt step(3:0) als t_step an time_core: BTN0/BTN1 Stunden ± 1, BTN2/BTN3 Minuten ± 1, Halten = Auto-Repeat.",
        "Überlauf ohne Übertrag (59 → 00 ändert die Stunde nicht). Nach SW1 = 0 beginnt eine volle erste Sekunde.",
    ]),
    "weckzeit": dict(title="SW2 = 1  |  WECKZEIT STELLEN", bits="0100", show=(6, 45), leds="x100", info=[
        "set_alarm = SW2 hat Vorrang vor SW1; der Anzeige-MUX zeigt die Weckzeit (Reset-Wert 07:00).",
        "Das Tasten-Routing gibt step(3:0) als a_step an alarm_ctrl – gleiche Tasten und Regeln wie beim Uhrzeit-Stellen.",
        "Die Uhr läuft dabei weiter. Liegt der Weckzeitpunkt in dieser Zeit, klingelt der Wecker trotzdem.",
    ]),
    "alarm": dict(title="SW3 = 1  |  WECKER KLINGELT", bits="1000", show=(6, 45), leds="bbbb", info=[
        "alarm_ctrl: BEREIT → KLINGELT, wenn time_core den Minutenwechsel meldet (min_o) und hh:mm gleich der Weckzeit ist.",
        "ringing gibt buzzer frei (1 kHz im 2-Hz-Takt an JA1) und schaltet LD4 … LD7 auf den Piep-Takt.",
        "Jede Taste beendet (quit, ohne zu verstellen), ebenso SW3 = 0 oder automatisch nach 60 s.",
    ]),
    "temp": dict(title="TASTE IM NORMALBETRIEB  |  TEMPERATUR 3 s", bits="0000", show=(42, "°C"), leds="x000", info=[
        "Ohne SW1/SW2 und ohne Klingeln wird ein Tastendruck zu temp_req; der Temperatur-Timer setzt temp_show für 3 s.",
        "temp_sensor liest alle 250 ms das XADC-Temperaturregister über den DRP-Port und rechnet in ganze °C um.",
        "Der Anzeige-MUX zeigt links temp_c, rechts die Symbole ° und C (sym_r = 1 → Codes 10 und 11 im seg7_decoder).",
    ]),
}

BTN_PATH = {"btn", "btn_line", "deb", "press_line", "routing"}
LEFT = {"l_in", "bcd_l", "l_mid", "drv_l"}
RIGHT = {"r_in", "bcd_r", "r_mid", "drv_r"}
ALWAYS = {"clk", "rst", "rst_line", "rst_sync", "sw", "sw_line", "sw_sync", "decoder", "sel"}
ARCH_HOT = {
    None: set(),
    "normal": {"time", "time_out", "mux"} | LEFT | RIGHT,
    "sekunden": {"time", "time_out", "mux"} | LEFT | RIGHT,
    "zeit": BTN_PATH | {"t_step", "set_t", "time", "time_out", "mux"} | LEFT | RIGHT,
    "weckzeit": BTN_PATH | {"a_step", "set_a", "alarm", "alarm_out", "mux"} | LEFT | RIGHT,
    "alarm": BTN_PATH | {"a_step", "set_a", "time", "hm", "alarm", "ringing", "buzzer", "piezo_line", "piezo",
                         "ledlogic", "led_line", "leds"},
    "temp": BTN_PATH | {"temp_req", "timer", "timer_out", "tsens", "tsens_out", "mux"} | LEFT | RIGHT,
}
ARCH_ON = {"alarm": {"time_out", "mux"} | LEFT | RIGHT}


def architecture(path, mode=None):
    info = ARCH[mode]
    image, draw = canvas(1800, 1120, info["title"])

    def st(key):
        if mode is None:
            return "on"
        if key in ARCH_HOT[mode]:
            return "hot"
        return "on" if key in ALWAYS | ARCH_ON.get(mode, set()) else "off"

    def col(key):
        return LINE[st(key)][0]

    if info["bits"]:
        switch_row(draw, 960, 18, info["bits"])
        dual_display(draw, 1340, 14, *info["show"], digit_w=24, gap=10)
        led_row(draw, 1560, 40, info["leds"], gap=52, r=13)

    # Eingaenge und Synchronisation
    box(draw, (40, 110, 210, 180), "CLK100MHZ", "E3, 100 MHz", st("clk"), 22, 18)
    box(draw, (40, 230, 210, 300), "ck_rst", "C2, aktiv Low", st("rst"), 22, 18)
    box(draw, (40, 390, 210, 460), "sw[3:0]", "SW0 … SW3", st("sw"), 22, 18)
    box(draw, (40, 610, 210, 680), "btn[3:0]", "BTN0 … BTN3", st("btn"), 22, 18)
    label(draw, (225, 133), "→ taktet alle Register", 19, GRAY)
    box(draw, (260, 210, 500, 320), "Reset-Sync", "2 FF, async. Anforderung\nsynchrone Freigabe", st("rst_sync"), 23, 18)
    box(draw, (260, 375, 500, 475), "Schalter-Sync", "2 FF → sw_sync[3:0]", st("sw_sync"), 23, 18)
    box(draw, (260, 560, 500, 730), "4 × btn_debounce\n+ btn_repeat", "10 ms → press, level\nAuto-Repeat 0,5 s / 0,2 s", st("deb"), 22, 17)
    arrow(draw, [(210, 265), (260, 265)], st("rst_line"))
    arrow(draw, [(210, 425), (260, 425)], st("sw_line"))
    arrow(draw, [(210, 645), (260, 645)], st("btn_line"))
    label(draw, (262, 327), "rst → alle Register", 17, RED)

    # Steuerung
    box(draw, (560, 365, 800, 485), "Modus-Decoder", "SW2 > SW1 > SW0\nSW3 = scharf", st("decoder"), 23, 18)
    box(draw, (560, 560, 800, 730), "Tasten-Routing", "Klingeln → beenden\nSW2 → Weckzeit\nSW1 → Uhrzeit\nsonst → Temperatur", st("routing"), 23, 17)
    arrow(draw, [(500, 425), (560, 425)], st("sw_line"))
    arrow(draw, [(500, 645), (560, 645)], st("press_line"))
    label(draw, (505, 615), "press, step", 16, col("press_line"), True)
    arrow(draw, [(680, 365), (680, 140), (870, 140)], st("set_t"))
    label(draw, (690, 112), "set_time", 17, col("set_t"), True)
    arrow(draw, [(760, 365), (760, 330), (870, 330)], st("set_a"))
    label(draw, (688, 300), "set_alarm, armed", 17, col("set_a"), True)
    arrow(draw, [(800, 600), (820, 600), (820, 200), (870, 200)], st("t_step"))
    label(draw, (814, 250), "t_step", 16, col("t_step"), True, "ra")
    arrow(draw, [(800, 640), (838, 640), (838, 410), (870, 410)], st("a_step"))
    label(draw, (812, 528), "a_step, quit", 16, col("a_step"), True, "ra")
    arrow(draw, [(800, 700), (856, 700), (856, 535), (870, 535)], st("temp_req"))
    label(draw, (850, 708), "temp_req", 16, col("temp_req"), True)

    # Kerne
    box(draw, (870, 105, 1130, 235), "time_core", "tick_gen 1 s → HH:MM:SS\nset_i: Halt, ss = 00", st("time"), 23, 18)
    box(draw, (870, 300, 1130, 440), "alarm_ctrl", "Weckzeit (Reset 07:00)\nAUS / BEREIT / KLINGELT", st("alarm"), 23, 18)
    box(draw, (870, 490, 1130, 570), "Temperatur-Timer", "temp_show für 3 s", st("timer"), 22, 17)
    box(draw, (870, 610, 1130, 710), "temp_sensor", "XADC + DRP-Automat\nalle 250 ms → °C", st("tsens"), 23, 18)
    arrow(draw, [(1000, 235), (1000, 300)], st("hm"))
    label(draw, (1010, 252), "hh, mm, min_o", 16, col("hm"), True)
    arrow(draw, [(800, 455), (1185, 455)], st("sel"))
    label(draw, (1015, 459), "Auswahl", 16, col("sel"), True)

    # Anzeige-MUX und Anzeigepfade
    box(draw, (1185, 105, 1280, 710), "Anzeige-\nMUX", "", st("mux"), 17)
    for key, y in [("time_out", 170), ("alarm_out", 345), ("timer_out", 530), ("tsens_out", 660)]:
        arrow(draw, [(1130, y), (1185, y)], st(key))
    box(draw, (1320, 110, 1530, 230), "to_bcd2  links", "val_l → bcd_l", st("bcd_l"), 21, 17)
    box(draw, (1320, 330, 1530, 470), "to_bcd2  rechts", "+ Symbole ° C\n(sym_r = 1)", st("bcd_r"), 21, 17)
    box(draw, (1580, 100, 1770, 240), "ssd_driver", "display_l\n→ SSD links JC/JD", st("drv_l"), 22, 17)
    box(draw, (1580, 330, 1770, 470), "ssd_driver", "display_r\n→ SSD rechts JA/JB", st("drv_r"), 22, 17)
    arrow(draw, [(1280, 170), (1320, 170)], st("l_in"))
    arrow(draw, [(1530, 170), (1580, 170)], st("l_mid"))
    arrow(draw, [(1280, 400), (1320, 400)], st("r_in"))
    arrow(draw, [(1530, 400), (1580, 400)], st("r_mid"))

    # Ausgaben Wecker
    box(draw, (1320, 720, 1530, 810), "buzzer", "1 kHz × 2-Hz-Takt", st("buzzer"), 22, 17)
    box(draw, (1580, 720, 1770, 810), "Piezo", "buzzer_o, JA1 (G13)", st("piezo"), 22, 17)
    box(draw, (1320, 840, 1530, 930), "LED-Logik", "Status / Blinken", st("ledlogic"), 22, 17)
    box(draw, (1580, 840, 1770, 930), "LD4 … LD7", "H5, J5, T9, T10", st("leds"), 22, 17)
    arrow(draw, [(1130, 425), (1160, 425), (1160, 765), (1320, 765)], st("ringing"))
    arrow(draw, [(1160, 765), (1160, 885), (1320, 885)], st("ringing"))
    label(draw, (1170, 728), "ringing", 16, col("ringing"), True)
    arrow(draw, [(1530, 765), (1580, 765)], st("piezo_line"))
    arrow(draw, [(1530, 885), (1580, 885)], st("led_line"))
    label(draw, (40, 790), "LED-Logik: LD4 = SW3 (scharf), LD5 = Uhrzeit stellen, LD6 = Weckzeit stellen,", 18, GRAY)
    label(draw, (40, 816), "LD7 = Sekundenpuls (sec_o); beim Klingeln blinken alle im Piep-Takt (beep_o).", 18, GRAY)
    label(draw, (40, 860), "Pfeile: press/step = Tastenpulse, t_step/a_step = Stellpulse, quit = Beenden, ringing = Klingeln.", 18, GRAY)

    info_panel(draw, (40, 960, 1760, 1105), info["info"])
    image.save(path)


# --------------------------------------------------------------------------- Hierarchie

def hierarchy(path):
    image, draw = canvas(1800, 990, "MODULHIERARCHIE, WIEDERVERWENDUNG UND PROZESSE")
    box(draw, (450, 100, 1350, 200), "phase3_top", "CLK100MHZ, ck_rst, sw, btn → led, seg_l, dsel_l, seg_r, dsel_r, buzzer_o", "hot", 30, 19)
    children = [
        ("btn_debounce × 4", "gen_btn: Sync +\nEntprellung + level_o", "ext"),
        ("btn_repeat × 4", "Auto-Repeat\n0,5 s / 0,2 s", "hot"),
        ("time_core", "HH:MM:SS, Stellen\nsec_o, min_o", "hot"),
        ("alarm_ctrl", "Weckzeit +\nWecker-Automat", "hot"),
        ("buzzer", "Ton × Piep-Takt\nbeep_o für LEDs", "hot"),
        ("temp_sensor", "XADC, DRP-\nLeseautomat", "hot"),
        ("ssd_driver × 2", "display_l, display_r\nunverändert", "on"),
        ("clock_pkg", "to_bcd2, max_nat,\n+ SYM_*, xadc_to_celsius", "ext"),
    ]
    xs = [40 + i * 215 for i in range(8)]
    draw.line((900, 200, 900, 245), fill=RED, width=5)
    draw.line((xs[0] + 102, 245, xs[6] + 102, 245), fill=RED, width=5)
    for x, (title, body, status) in zip(xs, children):
        box(draw, (x, 290, x + 205, 410), title, body, status, 21, 16)
        if title != "clock_pkg":
            arrow(draw, [(x + 102, 245), (x + 102, 290)], "hot")
    arrow(draw, [(xs[7], 350), (xs[6] + 205, 350)], "on", dashed=True)
    label(draw, (xs[7] + 102, 420), "use (Package)", 16, GRAY, True, "ma")
    subs = [
        (2, [("tick_gen", "DIV = CLK_HZ", "on")]),
        (3, [("tick_gen", "Klingeldauer 1 s", "on")]),
        (4, [("tick_gen × 2", "Ton, Piep-Takt", "on")]),
        (5, [("tick_gen", "Abfrage 250 ms", "on"), ("XADC", "Primitive (Sim.: Modell)", "off")]),
        (6, [("tick_gen", "1 ms je Ziffer", "on"), ("seg7_decoder", "+ Codes ° und C", "ext")]),
    ]
    for index, items in subs:
        x = xs[index]
        for k, (title, body, status) in enumerate(items):
            top = 480 + k * 110
            box(draw, (x, top, x + 205, top + 90), title, body, status, 20, 15)
            arrow(draw, [(x + 102, 410 if k == 0 else top - 20), (x + 102, top)], "on")
    legend = [("hot", "neu in Phase III"), ("ext", "erweitert (abwärtskompatibel)"),
              ("on", "unverändert aus Phase I/II"), ("off", "Primitive / Sim.-Modell")]
    for k, (status, text) in enumerate(legend):
        y = 500 + k * 40
        style = STYLE[status]
        draw.rounded_rectangle((40, y, 74, y + 26), radius=5, fill=style["fill"], outline=style["outline"], width=3)
        label(draw, (88, y + 2), text, 19, INK)
    procs = [
        ("Reset-Sync", "reset_sync → rst"),
        ("Schalter-Sync", "sw_meta → sw_sync"),
        ("Quittier-Sperre", "quit_lock bis\nalle Tasten los"),
        ("Temperatur-Timer", "temp_show,\ntemp_cnt (3 s)"),
        ("Sekundenpuls", "heartbeat ← not\nbei sec_evt"),
        ("Anzeige-MUX", "val_l, val_r, sym_r\n(Priorität)"),
        ("nebenläufig", "Routing, LEDs,\nbcd_l/r, dig_r0/1"),
    ]
    label(draw, (40, 730), "Prozesse / nebenläufige Anweisungen in phase3_top", 20, TEAL, True)
    draw.line((150, 770, 1630, 770), fill=INK, width=3)
    for index, (title, body) in enumerate(procs):
        left = 40 + index * 246
        arrow(draw, [(left + 112, 770), (left + 112, 800)], "on")
        box(draw, (left, 800, left + 225, 905), title, body, "on", 21, 16)
    label(draw, (40, 930), "Alle Quellen liegen in phase_3/src. tick_gen und ssd_driver sind unverändert aus Phase II; btn_debounce (level_o), seg7_decoder (° und C)", 19, GRAY)
    label(draw, (40, 956), "und clock_pkg (Symbole, Umrechnung) sind rückwärtskompatibel erweitert. Neu: phase3_top, btn_repeat, time_core, alarm_ctrl, buzzer, temp_sensor.", 19, GRAY)
    image.save(path)


# --------------------------------------------------------------------------- 7-Segment (Wiederholung)

def seg_anatomy(path):
    image, draw = canvas(1800, 900, "AUFBAU EINER ZIFFER UND BITZUORDNUNG (BEIDE PMOD SSD)")
    draw_digit(draw, 90, 130, 300, "1111111", letters=True, h=560)
    label(draw, (240, 720), "7 LED-Segmente a … g", 21, GRAY, anchor="ma")
    label(draw, (240, 750), "(Dezimalpunkt nicht angeschlossen)", 19, GRAY, anchor="ma")
    headers = ["Bit", "Seg.", "Pmod", "rechts: Port", "Arty", "Pin", "links: Port", "Arty", "Pin"]
    rows = [
        ("6", "g", "AG", "seg_r[6]", "JB9", "K15", "seg_l[6]", "JD9", "H2"),
        ("5", "f", "AF", "seg_r[5]", "JB8", "J18", "seg_l[5]", "JD8", "D2"),
        ("4", "e", "AE", "seg_r[4]", "JB7", "J17", "seg_l[4]", "JD7", "E2"),
        ("3", "d", "AD", "seg_r[3]", "JA10", "K16", "seg_l[3]", "JC10", "U13"),
        ("2", "c", "AC", "seg_r[2]", "JA9", "A18", "seg_l[2]", "JC9", "T13"),
        ("1", "b", "AB", "seg_r[1]", "JA8", "B18", "seg_l[1]", "JC8", "V14"),
        ("0", "a", "AA", "seg_r[0]", "JA7", "D13", "seg_l[0]", "JC7", "U14"),
        ("–", "Ziffer", "C", "dsel_r", "JB10", "J15", "dsel_l", "JD10", "G2"),
    ]
    x0, y0, widths, row_h = 460, 130, [60, 90, 90, 160, 100, 90, 160, 100, 90], 62
    xs = [x0]
    for width in widths:
        xs.append(xs[-1] + width)
    draw.rectangle((x0, y0, xs[-1], y0 + row_h), fill=TEAL)
    for index, header in enumerate(headers):
        label(draw, ((xs[index] + xs[index + 1]) / 2, y0 + 18), header, 21, "white", True, "ma")
    for r, row in enumerate(rows):
        top = y0 + row_h * (r + 1)
        draw.rectangle((x0, top, xs[-1], top + row_h), fill=LIGHT if r % 2 == 0 else "white", outline="#DDE3E6")
        for index, cell in enumerate(row):
            label(draw, ((xs[index] + xs[index + 1]) / 2, top + 18), cell, 21, RED if index == 1 else INK, index == 1, "ma")
    label(draw, (x0, 720), "VHDL-Vektor seg(6 downto 0) = \"g f e d c b a\"  →  linkes Bit = g, rechtes Bit = a", 23, INK, True)
    label(draw, (x0, 760), "Logisch 1 = Segment leuchtet (aktiv High, gemeinsame Kathode). Beide SSD nutzen dieselbe Bitreihenfolge.", 21, GRAY)
    label(draw, (x0, 794), "Unverändert aus Phase II: rechtes SSD an JA/JB, linkes SSD an JC/JD, jeweils untere Reihe (Pins 7 … 10).", 21, GRAY)
    image.save(path)


def seg_circuit(path):
    image, draw = canvas(1800, 950, "ELEKTRISCHES PRINZIP JE PMOD SSD: GEMEINSAME ANODEN, GETRENNTE KATHODEN")
    names = ["AA (a)", "AB (b)", "AC (c)", "AD (d)", "AE (e)", "AF (f)", "AG (g)"]
    draw.rounded_rectangle((40, 110, 260, 720), radius=10, fill=LIGHT, outline=TEAL, width=3)
    label(draw, (150, 660), "FPGA", 30, INK, True, "ma")
    ys = [150 + i * 75 for i in range(7)]
    for index, y in enumerate(ys):
        label(draw, (245, y - 12), f"seg[{index}]", 20, INK, True, "ra")
    digit_x = {"links": 640, "rechts": 1120}
    bus_x = {name: x + 170 for name, x in digit_x.items()}
    for y, name in zip(ys, names):
        draw.line((260, y, 1420, y), fill=RED, width=4)
        label(draw, (290, y - 30), name, 19, RED, True)
    for name, x in digit_x.items():
        draw.rounded_rectangle((x - 40, 110, x + 230, 720), radius=12, outline=TEAL, width=3)
        label(draw, (x + 95, 728), f"Ziffer {name}", 23, TEAL, True, "ma")
        bus_line = bus_x[name]
        for y in ys:
            dot(draw, (x, y), "on", 6)
            draw.line((x, y, x, y + 30, x + 40, y + 30), fill=INK, width=3)
            draw.polygon([(x + 40, y + 18), (x + 40, y + 42), (x + 76, y + 30)], fill=SEG_ON)
            draw.line((x + 78, y + 16, x + 78, y + 44), fill=INK, width=4)
            draw.line((x + 78, y + 30, bus_line, y + 30), fill=INK, width=3)
            dot(draw, (bus_line, y + 30), "on", 5)
        draw.line((bus_line, ys[0] + 30 - 10, bus_line, 690), fill=INK, width=4)
        for y in ys[1:]:
            draw.rectangle((bus_line - 6, y - 4, bus_line + 6, y + 4), fill="white")
            draw.line((bus_line - 6, y, bus_line + 6, y), fill=RED, width=4)
        draw.line((bus_line, 690, bus_line, 790), fill=INK, width=4)
        label(draw, (bus_line - 12, 650), f"K_{name}", 19, INK, True, "ra")
    for name, x in digit_x.items():
        bus_line = bus_x[name]
        box(draw, (bus_line - 95, 790, bus_line + 95, 870), "Schalter", "C = 1" if name == "links" else "C = 0", "on", 20, 18)
        draw.line((bus_line, 870, bus_line, 900), fill=INK, width=4)
        draw.line((bus_line - 30, 900, bus_line + 30, 900), fill=INK, width=4)
        draw.line((bus_line - 18, 910, bus_line + 18, 910), fill=INK, width=4)
        draw.line((bus_line - 6, 920, bus_line + 6, 920), fill=INK, width=4)
    box(draw, (40, 790, 260, 870), "dsel → C", "dsel_r / dsel_l", "hot", 22, 18)
    arrow(draw, [(260, 830), (bus_x["links"] - 95, 830)], "hot")
    draw.line((bus_x["links"] + 95, 830, bus_x["rechts"] - 95, 830), fill=RED, width=5)
    draw.ellipse((bus_x["rechts"] - 140, 815, bus_x["rechts"] - 110, 845), outline=RED, width=4)
    label(draw, (bus_x["rechts"] - 125, 795), "NOT", 16, RED, True, "ma")
    x = 1440
    label(draw, (x, 130), "Regel", 28, INK, True)
    rules = [
        "Segment leuchtet, wenn",
        "Anode = 1  UND",
        "Kathode der Ziffer",
        "liegt auf GND.",
        "",
        "AA … AG sind für beide",
        "Ziffern eines SSD gemeinsam.",
        "C wählt die Kathode:",
        "→ je SSD immer nur",
        "eine Ziffer gleichzeitig.",
        "",
        "Phase III: unverändert",
        "zwei SSD, 18 Leitungen,",
        "zwei Multiplexer.",
    ]
    for index, line in enumerate(rules):
        label(draw, (x, 180 + index * 34), line, 22, INK if index < 4 else GRAY, index < 4)
    label(draw, (x, 760), "Prinzipdarstellung;", 18, GRAY)
    label(draw, (x, 784), "Detailbeschaltung siehe", 18, GRAY)
    label(draw, (x, 808), "Digilent-Schaltplan.", 18, GRAY)
    image.save(path)


def seg_digits(path):
    image, draw = canvas(1800, 640, "SEGMENTMUSTER DES DECODERS  (gfedcba, 1 = an) – PHASE III MIT ° UND C")
    items = [(str(v), PATTERNS[v], "on") for v in range(10)]
    items += [("10 = °", SYMBOLS["°"], "hot"), ("11 = C", SYMBOLS["C"], "hot"), ("sonst", SYMBOLS["-"], "off")]
    for index, (caption, pattern, status) in enumerate(items):
        x = 40 + index * 134
        draw.rounded_rectangle((x, 110, x + 122, 420), radius=10, fill=PANEL,
                               outline=RED if status == "hot" else PANEL, width=4)
        draw_digit(draw, x + 24, 135, 74, pattern, on="#FF3B3B", off=SEG_OFF_DARK, h=150)
        label(draw, (x + 61, 330), caption, 26 if len(caption) < 3 else 22, "white", True, "ma")
        label(draw, (x + 61, 440), pattern, 20, RED if status == "hot" else INK, True, "ma")
        lit = "".join(letter for i, letter in enumerate("abcdefg") if pattern[6 - i] == "1")
        label(draw, (x + 61, 474), lit, 18, GRAY, anchor="ma")
    label(draw, (40, 540), "Neu in Phase III: Code 10 (\"1010\") = Gradzeichen, Code 11 (\"1011\") = C – für die Temperaturanzeige „42 °C“ auf dem rechten SSD.", 22, INK, True)
    label(draw, (40, 576), "Codes 12 … 15 erzeugen weiter den Mittelstrich; to_bcd2 (0 … 99) liefert nur 0 … 9, die Symbole setzt nur der Symbol-MUX (sym_r).", 21, GRAY)
    image.save(path)


def mux_timing(path):
    image, draw = canvas(1800, 860, "ZEITMULTIPLEX JE SSD AM BEISPIEL „42“  (REFRESH_HZ = 500, DIV = 100.000)")
    x0, unit, slots = 330, 175, 8
    rows = [("tick (tick_gen)", 150), ("sel = dsel", 260), ("seg[6:0]", 370), ("rechte Ziffer (Einer)", 490), ("linke Ziffer (Zehner)", 590)]
    for name, y in rows:
        label(draw, (40, y + 8), name, 23, INK, True)
        draw.line((x0, y + 60, x0 + unit * slots, y + 60), fill="#E3E8EA", width=1)
    for slot in range(slots + 1):
        x = x0 + slot * unit
        dashed_line(draw, (x, 130), (x, 670), MUTED, 1, 6, 6)
        label(draw, (x, 680), f"{slot} ms", 19, GRAY, anchor="ma")
    for slot in range(1, slots + 1):
        x = x0 + slot * unit
        draw.line((x - 1, 205, x - 1, 160, x + 9, 160, x + 9, 205), fill=TEAL, width=4)
    draw.line((x0, 205, x0 + unit * slots, 205), fill=TEAL, width=4)
    wave_level(draw, x0, 0, unit, [slot % 2 for slot in range(slots)], 270, 315, TEAL)
    for slot in range(slots):
        x = x0 + slot * unit
        ones = slot % 2 == 0
        text = "Einer 2: 1011011" if ones else "Zehner 4: 1100110"
        draw.polygon([(x + 6, 400), (x + 18, 375), (x + unit - 18, 375), (x + unit - 6, 400),
                      (x + unit - 18, 425), (x + 18, 425)], outline=INK, fill="#FFF7E8" if ones else "#E9F5F6", width=2)
        label(draw, (x + unit / 2, 388), text, 17, INK, True, "ma")
        if ones:
            draw.rectangle((x + 4, 500, x + unit - 4, 545), fill=SEG_ON)
            label(draw, (x + unit / 2, 510), "„2“ leuchtet", 19, "white", True, "ma")
        else:
            draw.rectangle((x + 4, 600, x + unit - 4, 645), fill=SEG_ON)
            label(draw, (x + unit / 2, 610), "„4“ leuchtet", 19, "white", True, "ma")
    arrow(draw, [(x0, 725), (x0 + unit, 725)], "on", color=RED, width=3)
    arrow(draw, [(x0 + unit, 725), (x0, 725)], "on", color=RED, width=3)
    label(draw, (x0 + unit / 2, 735), "1 Slot = 1 ms", 20, RED, True, "ma")
    arrow(draw, [(x0 + 2 * unit, 725), (x0 + 4 * unit, 725)], "on", color=TEAL, width=3)
    arrow(draw, [(x0 + 4 * unit, 725), (x0 + 2 * unit, 725)], "on", color=TEAL, width=3)
    label(draw, (x0 + 3 * unit, 735), "1 Bild = 2 ms → 500 Hz je Ziffer", 20, TEAL, True, "ma")
    label(draw, (40, 790), "Unverändert aus Phase II: display_l und display_r arbeiten gleich und unabhängig; jede Ziffer ist 50 % der Zeit an, 500 Hz liegen weit", 21, GRAY)
    label(draw, (40, 820), "über der Flimmergrenze. In Phase III sind beide SSD immer an (blank = 0) – Uhrzeit, Weckzeit und Temperatur sind stets zweistellig.", 21, GRAY)
    image.save(path)


def debounce_timing(path):
    image, draw = canvas(1800, 900, "ENTPRELLUNG IN btn_debounce  (DEBOUNCE_CYCLES = 1.000.000 → 10 ms)")
    x0, scale = 330, 45
    rows = [("btn (roh, prellt)", 140), ("sync(1)  (+2 Takte)", 250), ("cnt", 360), ("stable = level_o", 500), ("press_o", 610)]
    for name, y in rows:
        label(draw, (40, y + 10), name, 23, INK, True)
    for ms in range(0, 31, 5):
        x = x0 + ms * scale
        dashed_line(draw, (x, 130), (x, 690), MUTED, 1, 6, 6)
        label(draw, (x, 700), f"{ms} ms", 19, GRAY, anchor="ma")

    def to_x(ms):
        return x0 + ms * scale

    edges = [(0, 0), (2.0, 1), (2.25, 0), (2.5, 1), (2.7, 0), (3.0, 1), (16.0, 0), (16.3, 1), (16.6, 0)]

    def raw(offset, y_high, y_low, color):
        points = []
        level = 0
        for t, new_level in edges:
            x = to_x(t + offset)
            points.append((x, y_high if level else y_low))
            level = new_level
            points.append((x, y_high if level else y_low))
        points.append((to_x(30), y_high if level else y_low))
        draw.line(points, fill=color, width=4)

    raw(0, 150, 195, RED)
    raw(0.08, 260, 305, INK)
    base, top = 470, 370
    ramps = [(2.08, 2.33), (2.58, 2.78), (3.08, 13.08), (16.08, 16.38), (16.68, 26.68)]
    draw.line((to_x(0), base, to_x(30), base), fill="#E3E8EA", width=1)
    for start, end in ramps:
        height = (end - start) / 10 * (base - top)
        draw.line((to_x(start), base, to_x(end), base - height, to_x(end), base), fill=TEAL, width=3)
    dashed_line(draw, (to_x(0), top), (to_x(30), top), TEAL, 1, 8, 6)
    label(draw, (to_x(27.0), top - 30), "N − 1", 18, TEAL, True)
    draw.line((to_x(0), 555, to_x(13.08), 555, to_x(13.08), 510, to_x(26.68), 510, to_x(26.68), 555, to_x(30), 555), fill=ORANGE, width=4)
    label(draw, (to_x(13.4), 520), "level_o: entprellter Pegel → btn_repeat", 19, ORANGE, True)
    draw.line((to_x(0), 665, to_x(13.08), 665, to_x(13.08), 620, to_x(13.25), 620, to_x(13.25), 665, to_x(30), 665), fill=RED, width=4)
    label(draw, (to_x(13.4), 616), "genau 1 Takt (10 ns)", 20, RED, True)
    label(draw, (to_x(26.9), 625), "Loslassen: kein Puls", 19, GRAY)
    arrow(draw, [(to_x(3.08), 760), (to_x(13.08), 760)], "on", color=TEAL, width=3)
    arrow(draw, [(to_x(13.08), 760), (to_x(3.08), 760)], "on", color=TEAL, width=3)
    label(draw, (to_x(8.08), 770), "10 ms ununterbrochen abweichend", 20, TEAL, True, "ma")
    label(draw, (40, 820), "Wie in Phase I/II: Jede Rückkehr zum alten Pegel setzt cnt auf 0; nur 0 → 1 erzeugt press_o. Neu in Phase III: der Ausgang level_o (= stable),", 21, GRAY)
    label(draw, (40, 850), "den btn_repeat für das Auto-Repeat beim Halten braucht. Bestehende Instanzen aus Phase I/II bleiben gültig (Ausgang einfach nicht angeschlossen).", 21, GRAY)
    image.save(path)


# --------------------------------------------------------------------------- Bedienung

def repeat_timing(path):
    image, draw = canvas(1800, 860, "AUTO-REPEAT IN btn_repeat  (Beispiel: BTN2 = Minute +, 1,2 s gehalten)")
    x0, scale = 330, 0.95
    rows = [("btn(2) (gehalten)", 130), ("level_o", 230), ("press_o", 330), ("step_o", 430), ("Minuten (SW1)", 530)]
    for name, y in rows:
        label(draw, (40, y + 10), name, 23, INK, True)

    def to_x(ms):
        return x0 + ms * scale

    ticks = [(to_x(ms), f"{ms} ms") for ms in range(0, 1401, 200)]
    time_axis(draw, x0, to_x(1400), 115, 610, ticks)
    step_line(draw, [(to_x(0), 0), (to_x(40), 1), (to_x(1240), 0)], to_x(1400), 140, 185, RED)
    step_line(draw, [(to_x(0), 0), (to_x(50), 1), (to_x(1250), 0)], to_x(1400), 240, 285, ORANGE)
    pulse_line(draw, to_x(0), to_x(1400), 385, 340, [to_x(50)], 8, RED)
    steps = [50, 550, 750, 950, 1150]
    pulse_line(draw, to_x(0), to_x(1400), 485, 440, [to_x(ms) for ms in steps], 8, TEAL)
    for k, ms in enumerate(steps):
        label(draw, (to_x(ms) + 12, 432), str(k + 1), 18, TEAL, True)
    segments = [(to_x(0), to_x(52), "00")] + [(to_x(steps[k]) + 2, to_x(steps[k + 1]) + 2 if k + 1 < len(steps) else to_x(1400), f"{k + 1:02d}")
                                             for k in range(len(steps))]
    bus(draw, 535, segments, 20, 46, hot={"05"})
    arrow(draw, [(to_x(50), 655), (to_x(550), 655)], "on", color=RED, width=3)
    arrow(draw, [(to_x(550), 655), (to_x(50), 655)], "on", color=RED, width=3)
    label(draw, (to_x(300), 665), "DELAY = CLK_HZ / 2 = 0,5 s", 20, RED, True, "ma")
    arrow(draw, [(to_x(550), 655), (to_x(750), 655)], "on", color=TEAL, width=3)
    arrow(draw, [(to_x(750), 655), (to_x(550), 655)], "on", color=TEAL, width=3)
    label(draw, (to_x(650), 665), "PERIOD = 0,2 s", 20, TEAL, True, "ma")
    label(draw, (40, 720), "Ein kurzer Druck ergibt genau einen Schritt (press_o). Erst wenn level_o länger als 0,5 s ansteht, folgen weitere Schritte alle 0,2 s (5 pro Sekunde).", 21, GRAY)
    label(draw, (40, 752), "59 Minuten lassen sich so in ca. 12 s durchlaufen. Loslassen (level_o = 0) setzt Zähler und Repeat-Flag zurück. Quittieren und Temperatur nutzen nur press_o.", 21, GRAY)
    label(draw, (40, 784), "Testbench: 1,2 s halten → genau 5 Schritte (00 → 05), 0,3 s halten → genau 1 Schritt.", 21, INK, True)
    image.save(path)


def display_modes(path):
    image, draw = canvas(1800, 1360, "ANZEIGE JE SITUATION  (links: SSD an JC/JD  |  rechts: SSD an JA/JB  |  LD7 … LD4)")
    rows = [
        ("0000", "Normalbetrieb: Uhrzeit", 7, 30, ("Stunden", "Minuten"), "Beispiel 07:30 – die Uhr läuft, LD7 wechselt jede Sekunde", "x000", "on"),
        ("0001", "SW0: Sekunden", 30, 45, ("Minuten", "Sekunden"), "Beispiel 07:30:45 → 30 | 45", "x000", "on"),
        ("0010", "SW1: Uhrzeit stellen", 7, 30, ("Stunden", "Minuten"), "Uhr steht, Sekunden = 00; BTN0/1 Stunde ±, BTN2/3 Minute ±", "0010", "hot"),
        ("0100", "SW2: Weckzeit stellen", 6, 45, ("Weck-Std.", "Weck-Min."), "Vorrang vor SW1; die Uhr läuft dabei weiter", "x100", "hot"),
        ("0000", "Taste im Normalbetrieb: Temperatur", 42, "°C", ("Grad", "° C"), "3 s lang Chiptemperatur (XADC), danach wieder die Uhrzeit", "x000", "hot"),
        ("1000", "SW3: Wecker klingelt", 6, 45, ("Stunden", "Minuten"), "Piezo 1 kHz im 2-Hz-Takt, LD4 … LD7 blinken;\nbeenden: Taste, SW3 = 0 oder nach 60 s", "bbbb", "hot"),
    ]
    for index, (bits, name, left, right, captions, note, leds, status) in enumerate(rows):
        y = 105 + index * 202
        hot = status == "hot"
        draw.rounded_rectangle((40, y, 1760, y + 184), radius=12, fill=HOT_FILL if hot else LIGHT,
                               outline=RED if hot else TEAL, width=3)
        switch_row(draw, 64, y + 18, bits)
        label(draw, (420, y + 26), name, 30, RED if hot else INK, True)
        for k, line in enumerate(note.split("\n")):
            label(draw, (420, y + 82 + k * 30), line, 20, GRAY)
        dual_display(draw, 1010, y + 16, left, right, digit_w=40, gap=24, captions=captions)
        led_row(draw, 1440, y + 70, leds, gap=72, r=18)
    label(draw, (40, 1320), "LED-Symbole: grün = an, halb = wechselt mit jeder Sekunde (sec_o), gelb mit Strahlen = blinkt im 2-Hz-Piep-Takt, grau = aus.", 19, GRAY)
    image.save(path)


def wiring(path):
    image, draw = canvas(1800, 1080, "VERDRAHTUNG: ZWEI PMOD SSD (JA … JD, UNTERE REIHE) + PIEZO AN JA1")
    colors = ["#E8282F", "#F08C00", "#2F9E44", "#1971C2", "#495057", "#C2255C"]

    def header(x, y, name, fpga, upper=None):
        label(draw, (x, y - 40), name, 26, INK, True)
        for row, names in enumerate([["1", "2", "3", "4", "GND", "VCC"], ["7", "8", "9", "10", "GND", "VCC"]]):
            for index, text in enumerate(names):
                left, top = x + index * 92, y + row * 66
                active = row == 1
                piezo = upper is not None and row == 0 and index in upper
                fill = colors[index] if active else ("#FFD43B" if piezo else "#F1F3F4")
                draw.rounded_rectangle((left, top, left + 84, top + 58), radius=6, fill=fill,
                                       outline=RED if piezo else (INK if active else MUTED), width=3 if piezo else 2)
                label(draw, (left + 42, top + 6), text, 19, "white" if active else (INK if piezo else MUTED_TEXT), True, "ma")
                if active and index < 4:
                    label(draw, (left + 42, top + 31), fpga[index], 17, "white", False, "ma")
                if piezo:
                    label(draw, (left + 42, top + 31), upper[index], 17, INK, True, "ma")
        return x + 6 * 92

    draw.rounded_rectangle((40, 100, 760, 900), radius=16, outline=TEAL, width=3)
    label(draw, (60, 112), "Arty A7-35T", 30, TEAL, True)
    headers = [
        (190, "Pmod JC  →  SSD links, J1", ["U14", "V14", "T13", "U13"], None),
        (370, "Pmod JD  →  SSD links, J2", ["E2", "D2", "H2", "G2"], None),
        (570, "Pmod JA  →  SSD rechts, J1  +  Piezo (oben)", ["D13", "B18", "A18", "K16"], {0: "G13", 4: "Piezo"}),
        (750, "Pmod JB  →  SSD rechts, J2", ["J17", "J18", "K15", "J15"], None),
    ]
    ends = [(header(110, y, name, pins, upper), y + 66 + 29) for y, name, pins, upper in headers]

    for top, bottom, title, conn_y in [(110, 510, "Pmod SSD links  (seg_l, dsel_l)", [ends[0][1], ends[1][1]]),
                                       (525, 900, "Pmod SSD rechts  (seg_r, dsel_r)", [ends[2][1], ends[3][1]])]:
        draw.rounded_rectangle((1060, top, 1760, bottom), radius=16, outline=RED, width=3)
        label(draw, (1080, top + 10), title, 26, RED, True)
        for cy, name, names in [(conn_y[0], "J1", ["AA", "AB", "AC", "AD", "GND", "VCC"]),
                                (conn_y[1], "J2", ["AE", "AF", "AG", "C", "GND", "VCC"])]:
            label(draw, (1085, cy - 18), name, 24, INK, True)
            for index, text in enumerate(names):
                left = 1130 + index * 92
                draw.rounded_rectangle((left, cy - 29, left + 84, cy + 29), radius=6, fill=colors[index], outline=INK, width=2)
                label(draw, (left + 42, cy - 12), text, 21, "white", True, "ma")
    for end_x, cy in ends:
        draw.line((end_x + 10, cy, 1075, cy), fill=INK, width=14)

    # Piezo-Schaltung
    y = 985
    draw.rounded_rectangle((40, 925, 1760, 1060), radius=12, fill=LIGHT)
    label(draw, (64, 940), "Piezo (passiv)", 24, RED, True)
    box(draw, (300, y - 40, 520, y + 40), "JA1 = G13", "buzzer_o", "hot", 22, 17)
    draw.line((520, y, 600, y), fill=INK, width=4)
    zig = [(600, y)] + [(615 + k * 15, y + (-16 if k % 2 == 0 else 16)) for k in range(8)] + [(735, y)]
    draw.line(zig, fill=INK, width=4)
    label(draw, (667, y - 52), "≈ 100 Ω", 20, INK, True, "ma")
    draw.line((735, y, 820, y), fill=INK, width=4)
    draw.line((820, y - 34, 820, y + 34), fill=INK, width=5)
    draw.rectangle((832, y - 22, 868, y + 22), outline=INK, width=4, fill="#FFD43B")
    draw.line((880, y - 34, 880, y + 34), fill=INK, width=5)
    label(draw, (850, y + 42), "Piezo", 18, INK, True, "ma")
    draw.line((880, y, 960, y), fill=INK, width=4)
    box(draw, (960, y - 40, 1180, y + 40), "JA5 = GND", "Masse", "on", 22, 17)
    label(draw, (1220, 950), "1 kHz Rechteck, im 2-Hz-Takt ein/aus.", 20, GRAY)
    label(draw, (1220, 978), "Passiver Piezo braucht Wechselspannung;", 20, GRAY)
    label(draw, (1220, 1006), "obere JA-Reihe evtl. vom SSD verdeckt", 20, GRAY)
    label(draw, (1220, 1034), "→ dann Jumper-Kabel verwenden.", 20, GRAY)
    label(draw, (60, 905), "SSD: nur untere Reihen (7 … 12). Onboard: SW0 … SW3 = A8, C11, C10, A10  |  BTN0 … BTN3 = D9, C9, B9, B8  |  LD4 … LD7 = H5, J5, T9, T10  |  RESET = C2", 18, GRAY)
    image.save(path)


def mode_table(path):
    image, draw = canvas(1800, 820, "SCHALTERKOMBINATIONEN SW2 SW1 SW0 UND PRIORITÄT")
    combos = [
        ("000", "normal: HH | MM", 7, 30, "on"), ("001", "SW0: MM | SS", 30, 45, "on"),
        ("010", "SW1: Uhrzeit stellen", 7, 30, "hot"), ("011", "SW1 vor SW0: stellen", 7, 30, "hot"),
        ("100", "SW2: Weckzeit", 6, 45, "hot"), ("101", "SW2 vor SW0", 6, 45, "hot"),
        ("110", "SW2 vor SW1, Uhr läuft", 6, 45, "hot"), ("111", "SW2 vor SW1 und SW0", 6, 45, "hot"),
    ]
    for index, (bits, name, left, right, status) in enumerate(combos):
        col, row = index % 4, index // 4
        x, y = 50 + col * 430, 100 + row * 270
        hot = status == "hot"
        draw.rounded_rectangle((x, y, x + 400, y + 245), radius=12, fill=HOT_FILL if hot else LIGHT,
                               outline=RED if hot else TEAL, width=3)
        label(draw, (x + 22, y + 14), " ".join(bits), 40, INK, True)
        label(draw, (x + 22, y + 62), "SW2 SW1 SW0", 16, GRAY, True)
        dual_display(draw, x + 190, y + 18, left, right, digit_w=30, gap=10)
        label(draw, (x + 22, y + 120), name, 24, RED if hot else INK, True)
        if bits[0] == "1":
            text = "Tasten → Weckzeit (a_step)"
        elif bits[1] == "1":
            text = "Tasten → Uhrzeit (t_step), Uhr steht"
        else:
            text = "Taste → 3 s Temperatur"
        label(draw, (x + 22, y + 162), text, 19, GRAY)
        label(draw, (x + 22, y + 192), "LD6 an" if bits[0] == "1" else ("LD5 an" if bits[1] == "1" else "LD7 = Sekundenpuls"), 19, GRAY)
    info_panel(draw, (50, 650, 1750, 800), [
        "Anzeige-Priorität: SW2 (Weckzeit) > SW1 (Uhrzeit stellen) > Temperatur (3 s) > SW0 (MM | SS) > normal (HH | MM).",
        "SW3 ist unabhängig davon: SW3 = 1 macht den Wecker scharf (LD4), SW3 = 0 schaltet ihn aus – auch während er klingelt.",
        "Damit ist jede der 16 Stellungen gültig; es gibt keinen „dunklen“ Zustand wie in Phase I/II.",
    ], 22)
    image.save(path)


def key_routing(path):
    image, draw = canvas(1800, 950, "TASTEN-ROUTING: WAS BEWIRKT EIN TASTENDRUCK?")
    headers = ["Taste", "Stellen (SW1/SW2)", "Klingeln", "normal"]
    rows = [("BTN0", "Stunde + 1", "beenden", "Temperatur"), ("BTN1", "Stunde − 1", "beenden", "Temperatur"),
            ("BTN2", "Minute + 1", "beenden", "Temperatur"), ("BTN3", "Minute − 1", "beenden", "Temperatur")]
    x0, y0, widths, row_h = 40, 110, [110, 220, 140, 160], 58
    xs = [x0]
    for width in widths:
        xs.append(xs[-1] + width)
    draw.rectangle((x0, y0, xs[-1], y0 + row_h), fill=TEAL)
    for index, header in enumerate(headers):
        label(draw, ((xs[index] + xs[index + 1]) / 2, y0 + 16), header, 20, "white", True, "ma")
    for r, row in enumerate(rows):
        top = y0 + row_h * (r + 1)
        draw.rectangle((x0, top, xs[-1], top + row_h), fill=LIGHT if r % 2 == 0 else "white", outline="#DDE3E6")
        for index, cell in enumerate(row):
            label(draw, ((xs[index] + xs[index + 1]) / 2, top + 16), cell, 20, RED if index == 2 else INK, index == 0, "ma")
    notes = [
        ("press", "1 Puls je Druck (btn_debounce)"),
        ("step", "press + Wiederholung beim Halten (btn_repeat)"),
        ("Stellen", "nutzt step → Auto-Repeat"),
        ("Beenden, Temperatur", "nutzen press → nur einmal je Druck"),
        ("quit_lock", "nach dem Beenden bis alle Tasten los:"),
        ("", "eine gehaltene Taste verstellt nichts"),
    ]
    for k, (key, text) in enumerate(notes):
        label(draw, (40, 440 + k * 40), key, 21, TEAL, True)
        label(draw, (260, 440 + k * 40), text, 21, GRAY)

    box(draw, (1000, 100, 1320, 175), "press(i) / step(i)", "entprellt, i = 0 … 3", "on", 23, 18)
    arrow(draw, [(1160, 175), (1160, 210)], "on")
    diamond(draw, 1160, 275, 330, 130, "Klingeln?\n(ringing = 1)", "hot")
    diamond(draw, 1160, 455, 330, 130, "SW2 = 1?", "on")
    diamond(draw, 1160, 635, 330, 130, "SW1 = 1?", "on")
    box(draw, (1420, 235, 1760, 315), "quit → alarm_ctrl", "Wecker aus, quit_lock = 1", "hot", 23, 18)
    box(draw, (1420, 415, 1760, 495), "a_step → alarm_ctrl", "Weckzeit ± (Auto-Repeat)", "on", 23, 18)
    box(draw, (1420, 595, 1760, 675), "t_step → time_core", "Uhrzeit ± (Auto-Repeat)", "on", 23, 18)
    box(draw, (990, 760, 1330, 845), "temp_req (nur press)", "Temperatur 3 s anzeigen", "on", 23, 18)
    for y in (275, 455, 635):
        arrow(draw, [(1325, y), (1420, y)], "hot" if y == 275 else "on")
        label(draw, (1340, y - 30), "ja", 20, RED if y == 275 else INK, True)
    arrow(draw, [(1160, 340), (1160, 390)], "on")
    arrow(draw, [(1160, 520), (1160, 570)], "on")
    arrow(draw, [(1160, 700), (1160, 760)], "on")
    for y in (345, 525, 705):
        label(draw, (1172, y), "nein", 20, INK, True)
    label(draw, (1340, 485), "set_alarm", 17, GRAY)
    label(draw, (1340, 665), "set_time", 17, GRAY)
    label(draw, (40, 880), "Umsetzung: adj_en = not ringing and not quit_lock;  t_step = step bei set_time and adj_en;  a_step = step bei set_alarm and adj_en;", 20, INK)
    label(draw, (40, 910), "temp_req = beliebiges press bei normal (SW1 = SW2 = 0) and not ringing. alarm_ctrl wertet quit nur im Zustand KLINGELT aus.", 20, GRAY)
    image.save(path)


# --------------------------------------------------------------------------- Uhrwerk

def timebase(path):
    image, draw = canvas(1800, 1060, "ZEITBASIS UND TAGESWECHSEL  (tick_sec: DIV = CLK_HZ = 100.000.000)")
    x0, unit = 330, 340
    label(draw, (40, 95), "Ausschnitt 23:59:58 → 00:00:01", 24, TEAL, True)
    ticks = [(x0 + k * unit, "") for k in range(5)]
    time_axis(draw, x0, x0 + 4 * unit, 130, 600, ticks)
    names = [("tick (tick_gen)", 140), ("ss", 215), ("mm", 285), ("hh", 355), ("sec_o", 430), ("min_o", 500), ("LD7 (heartbeat)", 565)]
    for name, y in names:
        label(draw, (40, y + 10), name, 22, INK, True)
    pulse_line(draw, x0, x0 + 4 * unit, 185, 145, [x0 + k * unit for k in (1, 2, 3)], 10, TEAL)
    bus(draw, 215, [(x0 + k * unit, x0 + (k + 1) * unit, v) for k, v in enumerate(["58", "59", "00", "01"])], 21, 48, {"00"})
    bus(draw, 285, [(x0, x0 + 2 * unit, "59"), (x0 + 2 * unit, x0 + 4 * unit, "00 ")], 21, 48, {"00 "})
    bus(draw, 355, [(x0, x0 + 2 * unit, "23"), (x0 + 2 * unit, x0 + 4 * unit, "00  ")], 21, 48, {"00  "})
    pulse_line(draw, x0, x0 + 4 * unit, 475, 435, [x0 + k * unit + 12 for k in (1, 2, 3)], 10, INK)
    pulse_line(draw, x0, x0 + 4 * unit, 545, 505, [x0 + 2 * unit + 12], 10, RED)
    label(draw, (x0 + 2 * unit + 34, 500), "→ alarm_ctrl vergleicht mit der Weckzeit", 19, RED, True)
    step_line(draw, [(x0, 1), (x0 + unit + 24, 0), (x0 + 2 * unit + 24, 1), (x0 + 3 * unit + 24, 0)], x0 + 4 * unit, 570, 610, ORANGE)
    for k, text in enumerate(["23:59:58", "23:59:59", "00:00:00", "00:00:01"]):
        label(draw, (x0 + k * unit + unit / 2, 618), text, 20, RED if text == "00:00:00" else GRAY, True, "ma")

    # Stellen beendet
    y0 = 690
    label(draw, (40, y0), "Nach dem Stellen (SW1 → 0): volle erste Sekunde", 24, TEAL, True)
    xs, scale = 330, 0.5
    ticks = [(xs + (ms + 500) * scale, f"{ms} ms") for ms in range(-500, 2001, 500)]
    end = xs + 2750 * scale
    time_axis(draw, xs, end, y0 + 40, y0 + 280, ticks, 18)
    rows = [("set_time", y0 + 50), ("cnt (tick_gen)", y0 + 120), ("tick", y0 + 190), ("ss", y0 + 230)]
    for name, y in rows:
        label(draw, (40, y + 8), name, 22, INK, True)
    zero = xs + 500 * scale
    step_line(draw, [(xs, 1), (zero, 0)], end, y0 + 55, y0 + 95, RED)
    draw.line((xs, y0 + 170, zero, y0 + 170), fill=TEAL, width=3)
    for k in range(2):
        start = zero + k * 1000 * scale
        draw.line((start, y0 + 170, start + 1000 * scale, y0 + 125, start + 1000 * scale, y0 + 170), fill=TEAL, width=3)
    draw.line((zero + 2000 * scale, y0 + 170, end, y0 + 159), fill=TEAL, width=3)
    pulse_line(draw, xs, end, y0 + 220, y0 + 192, [zero + 1000 * scale, zero + 2000 * scale], 8, TEAL)
    bus(draw, y0 + 228, [(xs, zero + 1000 * scale, "00"), (zero + 1000 * scale, zero + 2000 * scale, "01"),
                        (zero + 2000 * scale, end, "02")], 18, 36)
    label(draw, (zero + 15, y0 + 50), "SW1 = 0: en = 1, clr = 0", 19, GRAY)
    label(draw, (xs + 5, y0 + 132), "Vorteiler steht auf 0", 19, GRAY)
    label(draw, (zero + 15, y0 + 104), "zählt von 0 bis DIV − 1 → erster tick nach genau 1 s", 19, GRAY)
    label(draw, (40, 1020), "Alle Takte sind gemeinsam 100 MHz; tick, sec_o und min_o sind 1-Takt-Pulse (Bild zeitlich gestreckt). sec_o und min_o kommen zusammen mit dem neuen Wert.", 19, GRAY)
    image.save(path)


def clock_cascade(path):
    image, draw = canvas(1800, 900, "UHRWERK time_core: KASKADE SEKUNDE → MINUTE → STUNDE (24 h)")
    box(draw, (40, 160, 230, 260), "tick_sec", "1-Takt-Puls / s\nen = ¬set_i", "on", 24, 18)
    box(draw, (330, 140, 620, 280), "Sekunden s", "0 … 59", "hot", 26, 20)
    box(draw, (780, 140, 1070, 280), "Minuten m", "0 … 59", "hot", 26, 20)
    box(draw, (1230, 140, 1520, 280), "Stunden h", "0 … 23", "hot", 26, 20)
    arrow(draw, [(230, 210), (330, 210)], "on")
    arrow(draw, [(620, 210), (780, 210)], "hot")
    arrow(draw, [(1070, 210), (1230, 210)], "hot")
    label(draw, (632, 168), "s = 59:", 19, RED, True)
    label(draw, (632, 222), "s ← 0, m + 1", 18, RED)
    label(draw, (1082, 168), "m = 59:", 19, RED, True)
    label(draw, (1082, 222), "m ← 0, h + 1", 18, RED)
    label(draw, (1540, 168), "h = 23:", 19, RED, True)
    label(draw, (1540, 196), "h ← 0", 18, RED)
    label(draw, (1540, 222), "(Tageswechsel)", 18, RED)
    arrow(draw, [(475, 280), (475, 345)], "on")
    box(draw, (370, 345, 580, 415), "sec_o", "→ LD7 (heartbeat)", "on", 21, 16)
    arrow(draw, [(925, 280), (925, 345)], "hot")
    box(draw, (790, 345, 1060, 415), "min_o", "→ alarm_ctrl", "hot", 21, 16)
    arrow(draw, [(1375, 280), (1375, 345)], "on")
    box(draw, (1250, 345, 1500, 415), "hh, mm, ss", "→ Anzeige, Vergleich", "on", 21, 16)
    examples = [("07:29:59", "07:30:00", "Minutenübertrag"), ("06:59:59", "07:00:00", "Stundenübertrag – Weckzeit 07:00 → KLINGELT"),
                ("23:59:59", "00:00:00", "Tageswechsel 24 h")]
    label(draw, (40, 470), "Beispiele (+ 1 s)", 24, TEAL, True)
    for k, (before, after, note) in enumerate(examples):
        y = 520 + k * 80
        label(draw, (60, y), before, 40, INK, True)
        label(draw, (290, y + 4), "+ 1 s  →", 30, GRAY, True)
        label(draw, (460, y), after, 40, RED, True)
        label(draw, (720, y + 10), note, 24, GRAY)
    info_panel(draw, (40, 770, 1760, 885), [
        "Lauf: Überlauf mit Übertrag (oben). Stellen (set_i = 1): Überlauf ohne Übertrag – Minute 59 + 1 = 00, die Stunde bleibt.",
        "Alle Grenzen werden vor dem Rechnen geprüft; die Signale sind natural range 0 … 59 bzw. 0 … 23 und verlassen ihren Bereich nie.",
    ], 22)
    image.save(path)


def set_mode(path):
    image, draw = canvas(1800, 980, "UHRZEIT STELLEN (SW1)  –  WECKZEIT (SW2) GENAUSO")
    draw.rounded_rectangle((40, 100, 800, 820), radius=12, fill=LIGHT)
    label(draw, (64, 118), "Bei set_time = 1 in time_core", 26, TEAL, True)
    rules = [
        ("Uhr steht", "tick_gen: en = 0, clr = 1"),
        ("Sekunden", "s ← 00 (ständig)"),
        ("BTN0 / BTN1", "Stunde ± 1, 23 ↔ 00"),
        ("BTN2 / BTN3", "Minute ± 1, 59 ↔ 00"),
        ("", "→ ohne Übertrag in die Stunde"),
        ("Halten", "Auto-Repeat: nach 0,5 s 5 / s"),
        ("SW1 = 0", "Uhr startet mit voller Sekunde"),
        ("Klingeln", "Tasten beenden nur, stellen nicht"),
    ]
    for k, (key, text) in enumerate(rules):
        label(draw, (64, 175 + k * 76), key, 24, INK, True)
        label(draw, (300, 175 + k * 76), text, 24, GRAY)
    examples = [
        ("BTN0  Stunde +", 23, 15, 0, 15, "23 → 00"),
        ("BTN1  Stunde −", 0, 15, 23, 15, "00 → 23"),
        ("BTN2  Minute +", 7, 59, 7, 0, "Stunde bleibt 07"),
        ("BTN3  Minute −", 7, 0, 7, 59, "Stunde bleibt 07"),
        ("BTN2  1,2 s halten", 7, 0, 7, 5, "5 Schritte (Auto-Repeat)"),
    ]
    for k, (action, h0, m0, h1, m1, note) in enumerate(examples):
        y = 110 + k * 142
        label(draw, (850, y + 8), action, 24, INK, True)
        label(draw, (850, y + 44), note, 20, RED if "bleibt" in note else GRAY, "bleibt" in note)
        dual_display(draw, 1150, y, h0, m0, digit_w=26, gap=8)
        arrow(draw, [(1365, y + 38), (1440, y + 38)], "hot")
        dual_display(draw, 1460, y, h1, m1, digit_w=26, gap=8)
    info_panel(draw, (40, 845, 1760, 960), [
        "Warum ohne Übertrag? Wie bei üblichen Digitaluhren: Beim Stellen der Minute soll die Stunde nicht „mitlaufen“.",
        "Die Weckzeit in alarm_ctrl nutzt dieselben Tasten und Regeln (a_step statt t_step) – die Uhr läuft dabei weiter.",
    ], 22)
    image.save(path)


# --------------------------------------------------------------------------- Wecker

def alarm_fsm(path):
    image, draw = canvas(1800, 1000, "WECKER-AUTOMAT IN alarm_ctrl  (3 ZUSTÄNDE)")
    aus, bereit, klingelt = (330, 400), (900, 400), (1470, 400)
    state(draw, *aus, 180, 110, "AUS", "ringing = 0\nSW3 = 0", "on")
    state(draw, *bereit, 180, 110, "BEREIT", "ringing = 0\nwartet auf Weckzeit", "on")
    state(draw, *klingelt, 180, 110, "KLINGELT", "ringing = 1\nPiezo + LEDs", "hot")
    arrow(draw, [(500, 355), (730, 355)], "on")
    label(draw, (615, 318), "SW3 = 1", 24, INK, True, "ma")
    arrow(draw, [(730, 450), (500, 450)], "on")
    label(draw, (615, 462), "SW3 = 0", 24, INK, True, "ma")
    arrow(draw, [(1070, 355), (1300, 355)], "hot")
    label(draw, (1185, 268), "min_o = 1  und", 22, RED, True, "ma")
    label(draw, (1185, 298), "hh:mm = Weckzeit", 22, RED, True, "ma")
    arrow(draw, [(1300, 450), (1070, 450)], "on")
    label(draw, (1185, 462), "Taste (quit)", 22, INK, True, "ma")
    label(draw, (1185, 492), "oder 60 s vorbei", 22, INK, True, "ma")
    arrow(draw, [(1470, 510), (1470, 600), (330, 600), (330, 510)], "on")
    label(draw, (900, 608), "SW3 = 0 (beendet sofort)", 22, INK, True, "ma")
    arrow(draw, [(60, 400), (150, 400)], "on", color=RED)
    label(draw, (40, 360), "Reset", 22, RED, True)
    label(draw, (900, 120), "Weckzeit-Register ah:am (Reset 07:00) – gestellt mit SW2 + Tasten, unabhängig vom Zustand", 22, GRAY, anchor="ma")
    draw.rounded_rectangle((40, 670, 1760, 980), radius=10, fill=LIGHT)
    rules = [
        ("Auslösung nur beim Minutenwechsel (min_o)", "kein Klingeln beim Stellen; nach dem Beenden kein erneutes Auslösen in derselben Minute"),
        ("60-s-Zähler: eigener tick_gen (clr außerhalb KLINGELT)", "läuft frei ab Klingelbeginn – auch wenn die Uhr beim Stellen steht"),
        ("quit = beliebiges press (nur in KLINGELT wirksam)", "phase3_top sperrt zusätzlich das Stellen bis zum Loslassen (quit_lock)"),
        ("SW3 = 0 hat in BEREIT und KLINGELT Vorrang", "Wecker aus = LD4 aus; erneut scharf erst beim nächsten Weckzeitpunkt"),
        ("ringing → buzzer.en und LED-Logik", "Piezo 1 kHz im 2-Hz-Takt, LD4 … LD7 blinken im selben Takt"),
    ]
    for k, (cond, effect) in enumerate(rules):
        label(draw, (64, 690 + k * 56), cond, 22, INK, True)
        label(draw, (820, 690 + k * 56), effect, 22, GRAY)
    image.save(path)


def alarm_timing(path):
    image, draw = canvas(1800, 940, "ALARMABLAUF UM 07:00:00  (Weckzeit 07:00, SW3 = 1)")
    x0, scale = 330, 270

    def tx(s):
        return x0 + (s + 2) * scale

    ticks = [(tx(s), "") for s in range(-2, 4)]
    time_axis(draw, x0, tx(3), 110, 690, ticks)
    names = [("Uhrzeit", 120), ("min_o", 205), ("Zustand", 270), ("beep (2 Hz)", 355), ("buzzer_o (1 kHz)", 440),
             ("LD4 … LD7", 525), ("BTN (press)", 610)]
    for name, y in names:
        label(draw, (40, y + 10), name, 22, INK, True)
    times = ["06:59:58", "06:59:59", "07:00:00", "07:00:01", "07:00:02"]
    bus(draw, 120, [(tx(k - 2), tx(k - 1), t) for k, t in enumerate(times)], 19, 46, {"07:00:00"})
    pulse_line(draw, x0, tx(3), 250, 210, [tx(0) + 4], 10, RED)
    quit_at = 2.3
    bus(draw, 270, [(x0, tx(0), "BEREIT"), (tx(0), tx(quit_at), "KLINGELT"), (tx(quit_at), tx(3), "BEREIT ")], 20, 46, {"KLINGELT"})
    changes = [(x0, 0)]
    t = 0.0
    while t < quit_at:
        changes.append((tx(t), 1))
        changes.append((tx(min(t + 0.25, quit_at)), 0))
        t += 0.5
    step_line(draw, changes, tx(3), 360, 400, TEAL)
    draw.line((x0, 485, tx(3), 485), fill=RED, width=2)
    t = 0.0
    while t < quit_at:
        burst(draw, tx(t) + 2, tx(min(t + 0.25, quit_at)), 445, 485, 7, RED, 2)
        t += 0.5
    step_line(draw, [(x0, 0)] + changes[1:], tx(3), 530, 570, ORANGE)
    pulse_line(draw, x0, tx(3), 655, 615, [tx(quit_at)], 10, RED)
    label(draw, (tx(quit_at) + 18, 612), "Taste → beenden", 20, RED, True)
    for k, text in enumerate(times + ["07:00:03"]):
        label(draw, (tx(k - 2), 700), f"{k - 2:+d} s" if k != 2 else "0 s", 18, GRAY, anchor="ma")
    info_panel(draw, (40, 750, 1760, 925), [
        "time_core meldet beim Übergang auf 07:00:00 min_o; alarm_ctrl vergleicht hh:mm mit der Weckzeit und wechselt nach KLINGELT.",
        "buzzer startet beide Teiler neu: Piep-Takt beginnt mit 250 ms Ton, dann 250 ms Pause; LD4 … LD7 blinken genau im Piep-Takt (beep_o).",
        "Ohne Taste endet das Klingeln nach RING_SEC = 60 s automatisch; SW3 = 0 beendet sofort. Darstellung: Ton (1 kHz) nur angedeutet.",
    ], 22)
    image.save(path)


def buzzer_signal(path):
    image, draw = canvas(1800, 1000, "TONERZEUGUNG IN buzzer: 1 kHz × 2-Hz-PIEPTAKT → PASSIVER PIEZO")
    x0, x1 = 330, 1690
    label(draw, (40, 95), "Ausschnitt 1 s nach Klingelbeginn", 24, TEAL, True)
    s = (x1 - x0)
    ticks = [(x0 + k * s / 4, f"{k * 250} ms") for k in range(5)]
    time_axis(draw, x0, x1, 130, 330, ticks)
    label(draw, (40, 150), "beep", 22, INK, True)
    step_line(draw, [(x0, 1), (x0 + s / 4, 0), (x0 + s / 2, 1), (x0 + 3 * s / 4, 0)], x1, 150, 190, TEAL)
    label(draw, (40, 245), "buzzer_o", 22, INK, True)
    burst(draw, x0, x0 + s / 4, 240, 290, 9, RED, 2)
    burst(draw, x0 + s / 2, x0 + 3 * s / 4, 240, 290, 9, RED, 2)
    draw.line((x0 + s / 4, 290, x0 + s / 2, 290), fill=RED, width=2)
    draw.line((x0 + 3 * s / 4, 290, x1, 290), fill=RED, width=2)

    y0 = 400
    label(draw, (40, y0), "Zoom: erste 5 ms", 24, TEAL, True)
    ticks = [(x0 + k * s / 5, f"{k} ms") for k in range(6)]
    time_axis(draw, x0, x1, y0 + 35, y0 + 300, ticks)
    rows = [("tone (1 kHz)", y0 + 50), ("beep", y0 + 140), ("buzz = tone and beep", y0 + 230)]
    for name, y in rows:
        label(draw, (40, y + 8), name, 22, INK, True)
    half = s / 10
    tone = [(x0, 0)] + [(x0 + (k + 1) * half, (k + 1) % 2) for k in range(9)]
    step_line(draw, tone, x1, y0 + 55, y0 + 95, INK)
    step_line(draw, [(x0, 1)], x1, y0 + 145, y0 + 185, TEAL)
    step_line(draw, [(x, lv) for x, lv in tone], x1, y0 + 235, y0 + 275, RED)
    label(draw, (x0 + half / 2, y0 + 100), "500 µs", 17, GRAY, True, "ma")

    draw.rounded_rectangle((40, 760, 1760, 985), radius=10, fill=LIGHT)
    lines = [
        ("TONE_DIV = CLK_HZ / (2 · TONE_HZ) = 50.000", "Ton-Teiler: tone wechselt alle 0,5 ms → 1 kHz"),
        ("BEEP_DIV = CLK_HZ / (2 · BEEP_HZ) = 25.000.000", "Piep-Teiler: beep wechselt alle 250 ms → 2 Hz"),
        ("idle = ¬en → clr beider Teiler, beep ← 1", "Klingelbeginn: sofort ein voller 250-ms-Ton"),
        ("buzz ← tone and beep (registriert)", "glitchfreies Ausgangssignal an G13 (JA1)"),
    ]
    for k, (a, b) in enumerate(lines):
        label(draw, (64, 780 + k * 50), a, 22, INK, True)
        label(draw, (900, 780 + k * 50), b, 22, GRAY)
    image.save(path)


def led_status(path):
    image, draw = canvas(1800, 880, "LED-ANZEIGE LD4 … LD7  (led[0] … led[3])")
    headers = ["Situation", "LD7", "LD6", "LD5", "LD4", "Bedeutung"]
    rows = [
        ("Normalbetrieb", "x000", "LD7 wechselt mit jeder gezählten Sekunde (sec_o)"),
        ("SW3 = 1 (scharf)", "x001", "LD4 = Wecker scharf"),
        ("SW1 = 1 (Uhrzeit stellen)", "0010", "LD5 an; Uhr steht → LD7 bleibt stehen"),
        ("SW2 = 1 (Weckzeit stellen)", "x100", "LD6 an; Uhr läuft weiter"),
        ("Wecker klingelt", "bbbb", "alle vier blinken im Piep-Takt (2 Hz, beep_o)"),
        ("nach Reset", "0000", "alles aus, Uhr 00:00:00, Weckzeit 07:00"),
    ]
    x0, y0, widths, row_h = 40, 110, [380, 110, 110, 110, 110, 900], 100
    xs = [x0]
    for width in widths:
        xs.append(xs[-1] + width)
    draw.rectangle((x0, y0, xs[-1], y0 + 60), fill=TEAL)
    for index, header in enumerate(headers):
        label(draw, ((xs[index] + xs[index + 1]) / 2, y0 + 16), header, 22, "white", True, "ma")
    for r, (name, modes, meaning) in enumerate(rows):
        top = y0 + 60 + r * row_h
        draw.rectangle((x0, top, xs[-1], top + row_h), fill=LIGHT if r % 2 == 0 else "white", outline="#DDE3E6")
        label(draw, (x0 + 20, top + 36), name, 23, RED if modes == "bbbb" else INK, True)
        for k, mode in enumerate(modes):
            led(draw, (xs[k + 1] + xs[k + 2]) / 2, top + row_h / 2, mode, 22)
        label(draw, (xs[5] + 20, top + 36), meaning, 22, GRAY)
    label(draw, (40, 790), "led <= led_blink when ringing = '1' else led_status;   led_status = heartbeat & set_alarm & set_time & armed", 22, INK, True)
    label(draw, (40, 830), "Symbole: grün = an, halb = Sekundenpuls, gelb mit Strahlen = blinkt 2 Hz, grau = aus. Pins: LD4 H5, LD5 J5, LD6 T9, LD7 T10.", 20, GRAY)
    image.save(path)


# --------------------------------------------------------------------------- Temperatur

def temperature(path):
    image, draw = canvas(1800, 1000, "OPTION TEMPERATUR: XADC → DRP → °C → ANZEIGE")
    box(draw, (40, 110, 320, 240), "XADC", "Temperatursensor\n12-Bit-ADC, Kanal 0", "on", 26, 19)
    box(draw, (420, 110, 760, 240), "temp_sensor", "DRP-Leseautomat\nalle 250 ms Reg. 0x00", "hot", 26, 19)
    box(draw, (860, 110, 1290, 240), "xadc_to_celsius", "(code · 504 + 1434) / 4096 − 273\nbegrenzt auf 0 … 99", "hot", 26, 19)
    arrow(draw, [(320, 175), (420, 175)], "on")
    label(draw, (330, 140), "DO[15:4]", 18, GRAY, True)
    arrow(draw, [(760, 175), (860, 175)], "hot")
    label(draw, (770, 140), "code", 18, RED, True)
    arrow(draw, [(1290, 175), (1380, 175)], "hot")
    label(draw, (1296, 140), "temp_c", 18, RED, True)
    dual_display(draw, 1400, 120, 42, "°C", digit_w=40, gap=20, captions=("temp_c", "SYM_DEG, SYM_C"))

    gx0, gy0, gx1, gy1 = 160, 330, 900, 820
    draw.line((gx0, gy1, gx1, gy1), fill=INK, width=3)
    draw.line((gx0, gy0, gx0, gy1), fill=INK, width=3)

    def gx(t):
        return gx0 + t / 100 * (gx1 - gx0)

    def gy(code):
        return gy1 - (code - 2200) / 900 * (gy1 - gy0)

    for t in range(0, 101, 20):
        draw.line((gx(t), gy1, gx(t), gy1 + 8), fill=INK, width=2)
        label(draw, (gx(t), gy1 + 14), f"{t}", 18, GRAY, anchor="ma")
    for code in range(2200, 3101, 200):
        draw.line((gx0 - 8, gy(code), gx0, gy(code)), fill=INK, width=2)
        label(draw, (gx0 - 14, gy(code) - 10), f"{code}", 18, GRAY, anchor="ra")
    label(draw, ((gx0 + gx1) / 2, gy1 + 44), "Temperatur in °C", 20, INK, True, "ma")
    label(draw, (gx0 - 120, gy0 - 40), "ADC-Code (12 Bit)", 20, INK, True)
    code_at = lambda t: (t + 273.15) * 4096 / 503.975
    draw.line((gx(0), gy(code_at(0)), gx(100), gy(code_at(100))), fill=TEAL, width=4)
    for t, code, text in [(25, 2423, "2423 → 25 °C"), (42, 2561, "2561 → 42 °C (Modell)")]:
        draw.ellipse((gx(t) - 8, gy(code) - 8, gx(t) + 8, gy(code) + 8), fill=RED)
        label(draw, (gx(t) + 16, gy(code) + 6), text, 19, RED, True)

    headers = ["code", "exakt (UG480)", "Ergebnis"]
    rows = [("0", "− 273,15 °C", "0 (begrenzt)"), ("2223", "0,37 °C", "0"), ("2423", "24,98 °C", "25"),
            ("2561", "41,95 °C", "42"), ("4095", "230,7 °C", "99 (begrenzt)")]
    x0, y0, widths, row_h = 1000, 330, [150, 260, 240], 56
    xs = [x0]
    for width in widths:
        xs.append(xs[-1] + width)
    draw.rectangle((x0, y0, xs[-1], y0 + row_h), fill=TEAL)
    for index, header in enumerate(headers):
        label(draw, ((xs[index] + xs[index + 1]) / 2, y0 + 15), header, 21, "white", True, "ma")
    for r, row in enumerate(rows):
        top = y0 + row_h * (r + 1)
        draw.rectangle((x0, top, xs[-1], top + row_h), fill=LIGHT if r % 2 == 0 else "white", outline="#DDE3E6")
        for index, cell in enumerate(row):
            label(draw, ((xs[index] + xs[index + 1]) / 2, top + 15), cell, 21, RED if index == 2 else INK, index == 2, "ma")
    label(draw, (1000, 690), "T = code · 503,975 / 4096 − 273,15  (UG480)", 22, INK, True)
    label(draw, (1000, 724), "504 statt 503,975: Fehler < 0,03 K;", 20, GRAY)
    label(draw, (1000, 752), "1434 = (0,5 − 0,15) · 4096: Rundung + 0,15 K", 20, GRAY)
    label(draw, (1000, 780), "Testbench prüft alle Zeilen der Tabelle.", 20, GRAY)
    info_panel(draw, (40, 880, 1760, 985), [
        "Gemessen wird die Chiptemperatur des FPGA – typisch 10 … 20 K über der Raumtemperatur (Ausblick: Pmod TMP3 für Raumtemperatur).",
        "In GHDL ersetzt sim/xadc_model.vhd das Primitive und liefert Code 2561; Vivado bindet für die Synthese das echte XADC.",
    ], 21)
    image.save(path)


def drp_fsm(path):
    image, draw = canvas(1800, 940, "DRP-LESEAUTOMAT IN temp_sensor")
    idle, read, wait = (330, 290), (900, 290), (1470, 290)
    state(draw, *idle, 170, 100, "IDLE", "DEN = 0", "on")
    state(draw, *read, 170, 100, "READ", "DEN = 1 (1 Takt)", "hot")
    state(draw, *wait, 170, 100, "WAIT", "auf DRDY warten", "on")
    arrow(draw, [(500, 290), (730, 290)], "hot")
    label(draw, (615, 250), "poll (alle 250 ms)", 22, RED, True, "ma")
    arrow(draw, [(1070, 290), (1300, 290)], "on")
    label(draw, (1185, 250), "immer", 22, INK, True, "ma")
    arrow(draw, [(1470, 390), (1470, 460), (330, 460), (330, 390)], "on")
    label(draw, (900, 468), "DRDY = 1:  temp ← xadc_to_celsius(DO[15:4])", 22, INK, True, "ma")
    draw.arc((1560, 160, 1700, 260), 200, 160, fill=TEAL, width=4)
    label(draw, (1640, 140), "DRDY = 0", 20, TEAL, True, "ma")
    arrow(draw, [(60, 290), (160, 290)], "on", color=RED)
    label(draw, (40, 250), "Reset", 22, RED, True)

    x0, unit = 330, 125
    y0 = 560
    ticks = [(x0 + k * unit, str(k)) for k in range(11)]
    time_axis(draw, x0, x0 + 10 * unit, y0 - 10, y0 + 300, ticks, 17)
    label(draw, (x0 + 10 * unit + 20, y0 + 308), "Takte", 17, GRAY)
    rows = [("poll", y0), ("state", y0 + 60), ("DEN", y0 + 130), ("DRDY", y0 + 190), ("temp_c", y0 + 250)]
    for name, y in rows:
        label(draw, (40, y + 8), name, 22, INK, True)
    pulse_line(draw, x0, x0 + 10 * unit, y0 + 40, y0 + 5, [x0 + unit], unit, RED)
    bus(draw, y0 + 60, [(x0, x0 + 2 * unit, "IDLE"), (x0 + 2 * unit, x0 + 3 * unit, "READ"),
                       (x0 + 3 * unit, x0 + 7 * unit, "WAIT"), (x0 + 7 * unit, x0 + 10 * unit, "IDLE ")], 19, 44, {"READ"})
    pulse_line(draw, x0, x0 + 10 * unit, y0 + 170, y0 + 135, [x0 + 2 * unit], unit, RED)
    pulse_line(draw, x0, x0 + 10 * unit, y0 + 230, y0 + 195, [x0 + 6 * unit], unit, TEAL)
    bus(draw, y0 + 250, [(x0, x0 + 7 * unit, "alt"), (x0 + 7 * unit, x0 + 10 * unit, "42")], 19, 44, {"42"})
    label(draw, (40, 885), "DADDR = 0x00 (Temperatur), DWE = 0, DI = 0. Das XADC liefert DRDY wenige DCLK-Takte nach DEN (im Modell nach 3 Takten).", 20, GRAY)
    label(draw, (40, 912), "Konfiguration: INIT_40 = 0000 (Kanal 0), INIT_41 = 31AF (Einzelkanal, Kalibrierung), INIT_42 = 0400 (ADCCLK = 100 MHz / 4).", 20, GRAY)
    image.save(path)


# --------------------------------------------------------------------------- Anzeigepfad

def display_path(path):
    image, draw = canvas(1800, 900, "ANZEIGEPFAD: PRIORITÄTS-MUX, to_bcd2, SYMBOL-MUX  (Beispiel: Temperatur 42 °C)")
    prio = [("1  SW2", "al_h | al_m", "off"), ("2  SW1 and not SW2", "hh | mm", "off"), ("3  temp_show", "temp_c | ° C", "hot"),
            ("4  SW0", "mm | ss", "off"), ("5  sonst", "hh | mm", "off")]
    for k, (cond, values, status) in enumerate(prio):
        y = 110 + k * 120
        box(draw, (40, y, 470, y + 100), cond, values, status, 24, 20)
        arrow(draw, [(470, y + 50), (560, y + 50)], status)
    box(draw, (560, 110, 680, 690), "MUX\nif /\nelsif", "", "hot", 22)
    box(draw, (780, 150, 1020, 260), "to_bcd2", "42 → 4 | 2", "hot", 24, 19)
    box(draw, (780, 420, 1020, 530), "to_bcd2", "0 → 0 | 0 (ungenutzt)", "off", 24, 17)
    box(draw, (1080, 420, 1340, 530), "Symbol-MUX", "sym_r = 1 →\n10 (°) | 11 (C)", "hot", 23, 17)
    box(draw, (1400, 150, 1600, 260), "ssd_driver", "display_l", "hot", 23, 18)
    box(draw, (1400, 420, 1600, 530), "ssd_driver", "display_r", "hot", 23, 18)
    arrow(draw, [(680, 205), (780, 205)], "hot")
    label(draw, (690, 172), "val_l", 18, RED, True)
    arrow(draw, [(680, 475), (780, 475)], "on")
    label(draw, (690, 442), "val_r", 18, INK, True)
    arrow(draw, [(1020, 205), (1400, 205)], "hot")
    arrow(draw, [(1020, 475), (1080, 475)], "off")
    arrow(draw, [(1340, 475), (1400, 475)], "hot")
    arrow(draw, [(680, 620), (1210, 620), (1210, 530)], "hot")
    label(draw, (700, 588), "sym_r", 18, RED, True)
    mini_display(draw, 1630, 150, "42", 30)
    mini_display(draw, 1630, 420, "°C", 30)
    label(draw, (1690, 280), "JC/JD", 18, GRAY, True, "ma")
    label(draw, (1690, 550), "JA/JB", 18, GRAY, True, "ma")
    info_panel(draw, (40, 730, 1760, 885), [
        "Der MUX ist ein Prozess mit if / elsif: oberste zutreffende Zeile gewinnt; Default sym_r = 0 vermeidet Latches.",
        "Ohne Temperatur ist sym_r = 0, der Symbol-MUX reicht bcd_r.tens / bcd_r.ones durch – wie in Phase II.",
        "seg7_decoder: Code 10 = ° (a, b, f, g), Code 11 = C (a, d, e, f). to_bcd2 liefert nie Werte > 9.",
    ], 22)
    image.save(path)


# --------------------------------------------------------------------------- Test

def test_timeline(path):
    image, draw = canvas(1800, 1010, "ABLAUF DER SELBSTPRÜFENDEN TESTBENCH  (1 s = 1000 Takte, ca. 497 simulierte s)")
    steps = [
        ("Umrechnung XADC → °C", "P3-16", 0, 0),
        ("Reset: 00:00, Weckzeit 07:00, LEDs", "P3-01/02/17", 0, 0.1),
        ("Sekundentakt 61 s, 59 → 00 + Übertrag", "P3-03/04", 0.1, 61.5),
        ("Uhrzeit stellen: Halt, Wrap ohne Übertrag", "P3-06", 61.5, 65),
        ("volle 1. Sekunde, 23:59:59 → 00:00:00", "P3-07/05", 65, 126),
        ("Auto-Repeat: 5 Schritte / 1 Schritt", "P3-08", 126, 129),
        ("Alarm 07:00:00: Ton, Piep, LEDs", "P3-10/11/12", 129, 190),
        ("Beenden per Taste, ohne Verstellen", "P3-13", 190, 195),
        ("SW2 vor SW1, Uhr läuft weiter", "P3-09", 195, 198),
        ("Alarm 07:01, Auto-Aus nach 60 s", "P3-14", 198, 311),
        ("Klingeln in SW2, Taste gehalten", "P3-13", 311, 371),
        ("Alarm 07:04, SW3 = 0 beendet", "P3-14", 371, 433),
        ("nicht scharf: 07:05 ohne Alarm", "P3-10", 433, 495),
        ("Temperatur 42 °C für 3 s", "P3-15", 495, 499),
        ("Reset im Betrieb", "P3-18", 497, 497.4),
    ]
    bx0, bx1 = 760, 1740

    def bx(s):
        return bx0 + s / 500 * (bx1 - bx0)

    for s in range(0, 501, 100):
        dashed_line(draw, (bx(s), 100), (bx(s), 100 + len(steps) * 50), MUTED, 1, 6, 6)
        label(draw, (bx(s), 108 + len(steps) * 50), f"{s} s", 18, GRAY, anchor="ma")
    for k, (name, ids, start, end) in enumerate(steps):
        y = 105 + k * 50
        if k % 2 == 0:
            draw.rectangle((40, y - 6, bx1, y + 38), fill=LIGHT)
        label(draw, (50, y + 4), name, 21, INK, True)
        label(draw, (600, y + 4), ids, 19, TEAL, True)
        xa, xb = bx(start), max(bx(end), bx(start) + 8)
        draw.rounded_rectangle((xa, y + 2, xb, y + 30), radius=5, fill=RED if "Alarm" in name or "Klingeln" in name else TEAL)
    info_panel(draw, (40, 910, 1760, 995), [
        "Black-Box-Test: nur Ports (seg/dsel beider SSD, led, buzzer_o). Zeiten gerundet; GHDL 6.0.0 meldet PASS bei 4.974.290 ns (ca. 4 s Rechenzeit).",
    ], 21)
    image.save(path)


def generate_all(directory):
    directory.mkdir(parents=True, exist_ok=True)
    signal_flow(directory / "signalfluss.png")
    architecture(directory / "architektur.png")
    for mode in ["normal", "sekunden", "zeit", "weckzeit", "alarm", "temp"]:
        architecture(directory / f"modus_{mode}.png", mode)
    hierarchy(directory / "hierarchie.png")
    seg_anatomy(directory / "segment_aufbau.png")
    seg_circuit(directory / "segment_elektrisch.png")
    seg_digits(directory / "segment_muster.png")
    mux_timing(directory / "multiplex_timing.png")
    debounce_timing(directory / "entprell_timing.png")
    repeat_timing(directory / "autorepeat_timing.png")
    display_modes(directory / "anzeige_modi.png")
    wiring(directory / "verdrahtung.png")
    mode_table(directory / "schalter_tabelle.png")
    key_routing(directory / "tasten_routing.png")
    timebase(directory / "zeitbasis.png")
    clock_cascade(directory / "uhr_kaskade.png")
    set_mode(directory / "stellen.png")
    alarm_fsm(directory / "wecker_automat.png")
    alarm_timing(directory / "alarm_ablauf.png")
    buzzer_signal(directory / "buzzer_signal.png")
    led_status(directory / "led_status.png")
    temperature(directory / "temperatur.png")
    drp_fsm(directory / "drp_automat.png")
    display_path(directory / "anzeigepfad.png")
    test_timeline(directory / "testablauf.png")


if __name__ == "__main__":
    generate_all(Path(__file__).resolve().parents[1] / "doc" / "img")
