"""Erzeugt Bericht (DOCX/MD), Grafiken und Praesentation (PPTX) fuer Phase III.

Aufruf aus beliebigem Ordner:  python phase_3/scripts/create_docs.py
PDF anschliessend aus der DOCX-Datei mit Word exportieren (siehe README).
"""
from pathlib import Path
import math
import textwrap

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt as DocPt, RGBColor as DocColor
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt

import diagrams

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "doc"
IMG = DOC / "img"
INK, RED, TEAL, GRAY, LIGHT = "20272B", "C92C38", "007F86", "56646B", "F2F5F6"
TITLE = "Phase III – Digitale Uhr mit Wecker"
GROUP = "Gruppe: Marc (Endziffern Matrikelnummer 91) und Maxi (93)"
SIM_TIME = "4.974.290 ns"
PASS_TEXT = ("PASS: phase 3 clock 1 s, 59->00 carry, 23:59:59->00:00:00, set time (halt, s=00, wrap w/o carry, full 1st s), "
             "auto-repeat, SW2 priority + clock running, alarm 07:00:00 (tone, 2 Hz beep, LEDs), quit by button "
             "(held button no adjust), auto-off 60 s, SW3 off, not armed, temperature 42 C for 3 s, XADC conversion, reset")
SPEAKER_SWITCH = 21   # Folien 1 … 21 Marc, ab 22 Maxi (je 20 min)


def source(rel):
    return (ROOT / rel).read_text(encoding="utf-8").splitlines()


def excerpt(rel, start, end, nth=1):
    lines = source(rel)
    first = next(i for i, line in enumerate(lines) if start in line)
    hits = [i for i in range(first, len(lines)) if end in lines[i]]
    return textwrap.dedent("\n".join(lines[first:hits[nth - 1] + 1]))


def P(text):
    return ("p", text)


def H(text):
    return ("h2", text)


def F(name, caption, width=17):
    return ("img", name, caption, width)


def T(headers, rows):
    return ("table", headers, rows)


def C(code):
    return ("code", code)


def L(items):
    return ("list", items)


PINS = [
    ("CLK100MHZ", "E3", "Board-Oszillator", "100 MHz, Periode 10 ns"),
    ("ck_rst", "C2", "RESET-Taster (rot)", "aktiv Low: 00:00:00, Weckzeit 07:00"),
    ("sw[0]", "A8", "SW0", "Sekundenanzeige MM | SS"),
    ("sw[1]", "C11", "SW1", "Uhrzeit stellen"),
    ("sw[2]", "C10", "SW2", "Weckzeit stellen (Vorrang vor SW1)"),
    ("sw[3]", "A10", "SW3", "Wecker scharf"),
    ("btn[0]", "D9", "BTN0", "Stunde +"),
    ("btn[1]", "C9", "BTN1", "Stunde −"),
    ("btn[2]", "B9", "BTN2", "Minute +"),
    ("btn[3]", "B8", "BTN3", "Minute −"),
    ("led[0 … 3]", "H5, J5, T9, T10", "LD4 … LD7", "Status, Blinken beim Klingeln"),
    ("buzzer_o", "G13", "JA1 → Piezo, Masse an JA5", "1 kHz im 2-Hz-Takt"),
    ("seg_r[0 … 3]", "D13, B18, A18, K16", "JA7 … JA10 → SSD rechts AA … AD", "Segmente a … d"),
    ("seg_r[4 … 6]", "J17, J18, K15", "JB7 … JB9 → SSD rechts AE … AG", "Segmente e … g"),
    ("dsel_r", "J15", "JB10 → SSD rechts C", "Ziffernauswahl rechts"),
    ("seg_l[0 … 3]", "U14, V14, T13, U13", "JC7 … JC10 → SSD links AA … AD", "Segmente a … d"),
    ("seg_l[4 … 6]", "E2, D2, H2", "JD7 … JD9 → SSD links AE … AG", "Segmente e … g"),
    ("dsel_l", "G2", "JD10 → SSD links C", "Ziffernauswahl links"),
]

SOURCES = [
    "Aufgabenstellung: Laborfolien „Labor-Aufgabe: Digitale Uhr/Wecker“ (Folie 208) und „Roadmap“ (Folie 209), phase_3/task/.",
    "Digilent Arty A7 Reference Manual: https://digilent.com/reference/programmable-logic/arty-a7/reference-manual",
    "Digilent Pmod SSD Reference Manual: https://digilent.com/reference/pmod/pmodssd/reference-manual",
    "Digilent Master-XDC: https://github.com/Digilent/digilent-xdc/blob/master/Arty-A7-35-Master.xdc",
    "AMD/Xilinx UG480, 7 Series FPGAs and Zynq-7000 SoC XADC Dual 12-Bit 1 MSPS Analog-to-Digital Converter User Guide: https://docs.amd.com/v/u/en-US/ug480_7Series_XADC",
    "GHDL-Dokumentation: https://ghdl.github.io/ghdl/",
    "Lokale Referenz: phase_1 und phase_2 (Module, Testmethodik, Verdrahtung), prj_final (erste Weckerversion, jetzt phase_3/alt/).",
]


def code_snippets():
    return dict(
        sync=excerpt("src/phase3_top.vhd", "process (CLK100MHZ, ck_rst)", "normal    <= not sw_sync(1)"),
        btn=excerpt("src/phase3_top.vhd", "gen_btn : for i in 0 to 3 generate", "end generate;"),
        route=excerpt("src/phase3_top.vhd", "Die quittierende Taste", "temp_req <= any_press"),
        temp_show=excerpt("src/phase3_top.vhd", "if rst = '1' or normal = '0' or ringing = '1' then", "end if;", 2),
        led=excerpt("src/phase3_top.vhd", "led_status <= heartbeat", "led        <= led_blink"),
        mux=excerpt("src/phase3_top.vhd", "process (set_alarm, set_time, temp_show", "dig_r0 <= SYM_C"),
        repeat=excerpt("src/btn_repeat.vhd", "if rst = '1' or level_i = '0' then", "end if;"),
        tick=excerpt("src/time_core.vhd", "run <= not set_i;", "clr => set_i, tick => tick);"),
        set=excerpt("src/time_core.vhd", "elsif set_i = '1' then", "end if;", 6),
        run=excerpt("src/time_core.vhd", "elsif tick = '1' then", "end if;", 3),
        fsm=excerpt("src/alarm_ctrl.vhd", "case state is", "end case;"),
        ring=excerpt("src/alarm_ctrl.vhd", "ring_clr <= '0' when", "clr => ring_clr, tick => ring_tick);"),
        buzz=excerpt("src/buzzer.vhd", "if rst = '1' or en = '0' then", "end if;", 3),
        xadc=excerpt("src/temp_sensor.vhd", "Einzelkanal-Modus", ");"),
        drp=excerpt("src/temp_sensor.vhd", "case state is", "end case;"),
        conv=excerpt("src/clock_pkg.vhd", "UG480: T = code", "end function;"),
        seg=excerpt("src/seg7_decoder.vhd", "with digit select", '"1000000" when others;'),
        xdc=excerpt("constraints/arty_a7_35_ssd.xdc", "## LD4 scharf", "[get_ports buzzer_o]"),
        tb=excerpt("sim/tb_phase3_top.vhd", "-- LD7 wechselt mit jeder", "end procedure;", 3),
        tb_alarm=excerpt("sim/tb_phase3_top.vhd", "-- P3-10 / P3-11 / P3-12", "LEDs not on in next beep"),
    )


def sections():
    c = code_snippets()
    return [
        ("Einleitung, Ziel und Anforderungen", [
            P("Phase III schließt das Labor „7-Segment-Anzeige“ ab. Laut Aufgabenstellung (Folie 208) ist eine digitale Uhr mit Wecker zu bauen. Die Uhr gibt Stunden und Minuten auf 7-Segment-Anzeigen aus, ein Schalter schaltet auf die Sekunden um, Stunden und Minuten werden mit Tastern +/− gestellt. Der Wecker besitzt eine eigene, ebenfalls mit +/− einstellbare Weckzeit und meldet das Wecken optisch über LEDs und akustisch. Als Option ist eine Temperaturanzeige vorgesehen. Die Roadmap (Folie 209) gliedert die Arbeit in Entwurf (Blockdiagramm, Automaten), Implementierung (modularer VHDL-Aufbau), Test (Testbench und FPGA-Board) und Ergebnis (Präsentation, Abgabe)."),
            P("Unsere Umsetzung baut direkt auf Phase I und II auf: Zwei Pmod SSD an JA/JB und JC/JD bilden eine vierstellige Anzeige, die generischen Module tick_gen, ssd_driver, seg7_decoder, btn_debounce und das Package clock_pkg werden weiterverwendet. Anders als in Phase I/II, wo die Logik im Top-Level stand, ist Phase III entsprechend der Roadmap strukturell aufgebaut: Uhrwerk (time_core), Weckzeit mit Wecker-Automat (alarm_ctrl), Tonerzeugung (buzzer), Auto-Repeat (btn_repeat) und Temperaturmessung über den XADC des FPGAs (temp_sensor) sind eigene Entities, phase3_top verbindet sie. Die Option Temperatur ist umgesetzt."),
            P("Der Bericht beschreibt den implementierten Stand exakt. Die RTL-Simulation mit GHDL 6.0.0 ist bestanden; alle synthetisierbaren Quellen wurden zusätzlich mit GHDL im Modus VHDL-93 analysiert und synthetisiert. Vivado-Build mit Timing-Analyse und der Boardtest sind offen und als Prüfliste in Kapitel 15 aufgeführt."),
            T(["ID", "Anforderung", "Umsetzung", "Nachweis"], [
                ("P3-01", "Start nach Reset: 00:00:00", "time_core: rst", "TB „reset HH|MM“"),
                ("P3-02", "Weckzeit nach Reset: 07:00", "alarm_ctrl: rst", "TB „reset alarm time“"),
                ("P3-03", "Ausgabe HH | MM, SW0: MM | SS", "Anzeige-MUX", "TB: Sekunde 1 … 61"),
                ("P3-04", "Sekundentakt, 59 → 00 mit Übertrag", "tick_gen 1 s, Kaskade", "TB „SW0 second 60“"),
                ("P3-05", "24 h: 23:59:59 → 00:00:00", "Kaskade Stunden", "TB „24 h wrap“"),
                ("P3-06", "SW1: Uhrzeit stellen ±, Uhr steht", "set_i, Überlauf ohne Übertrag", "TB: 7 Tastendrücke"),
                ("P3-07", "Nach dem Stellen: s = 00, volle 1. Sekunde", "clr am Sekundenteiler", "TB „first second“"),
                ("P3-08", "Halten = Auto-Repeat", "btn_repeat 0,5 s / 0,2 s", "TB: 5 Schritte / 1 Schritt"),
                ("P3-09", "SW2: Weckzeit ±, Vorrang, Uhr läuft", "set_alarm, Tasten-Routing", "TB „SW2 priority“"),
                ("P3-10", "Wecken zur Weckzeit, nur bei SW3 = 1", "Automat BEREIT → KLINGELT", "TB: 07:00:00, 07:05"),
                ("P3-11", "Signal akustisch", "buzzer: 1 kHz im 2-Hz-Takt", "TB: Tonflanken, Pause"),
                ("P3-12", "Signal optisch (LEDs)", "LD4 … LD7 im Piep-Takt", "TB: led = 1111 / 0000"),
                ("P3-13", "Beenden per Taste, ohne Verstellen", "quit, quit_lock", "TB „quit“, „held“"),
                ("P3-14", "Auto-Aus nach 60 s, SW3 = 0 beendet", "ring_cnt, armed_i", "TB „auto-off“, „SW3 off“"),
                ("P3-15", "Option: Temperatur (3 s per Taste)", "temp_sensor, Symbole ° C", "TB „temperature 42 C“"),
                ("P3-16", "Umrechnung XADC-Code → °C", "xadc_to_celsius", "TB: 4 Codes"),
                ("P3-17", "Status-LEDs", "led_status", "TB: je Schalter"),
                ("P3-18", "Reset per Taster", "rst → alle Register", "TB „reset during operation“"),
            ]),
        ]),
        ("Hardware: Arty A7-35T, zwei Pmod SSD, Piezo und LEDs", [
            P("Zielplattform ist wie in Phase I und II das Arty A7-35T mit dem FPGA xc7a35ticsg324-1L und einem 100-MHz-Oszillator an Pin E3. Verwendet werden die Schiebeschalter SW0 … SW3, die Taster BTN0 … BTN3 (gedrückt = 1), der rote RESET-Taster ck_rst (gedrückt = 0) und neu die vier grünen LEDs LD4 … LD7. Alle Signale nutzen LVCMOS33."),
            P("Die Anzeige besteht unverändert aus zwei Digilent Pmod SSD: Das linke Modul an JC/JD zeigt Stunden (bzw. Minuten), das rechte an JA/JB Minuten (bzw. Sekunden). Beide stecken in der UNTEREN Reihe (Pins 7 … 12); J1 an JA bzw. JC, J2 an JB bzw. JD."),
            P("Für die akustische Ausgabe wird ein passiver Piezo-Schallwandler zwischen JA1 (FPGA-Pin G13, obere Reihe) und JA5 (GND) angeschlossen. Ein passiver Piezo braucht eine Wechselspannung; das FPGA erzeugt dafür ein 1-kHz-Rechteck. JA ist ein „Standard“-Pmod mit 200-Ω-Schutzwiderständen; ein zusätzlicher Vorwiderstand von ca. 100 Ω ist optional. Verdeckt das Pmod SSD die obere Reihe von JA, wird der Piezo über Jumper-Kabel angeschlossen."),
            P("Für die Option Temperatur ist keine zusätzliche Hardware nötig: Der XADC ist ein im FPGA integrierter 12-Bit-Analog-Digital-Wandler mit eingebautem Temperatursensor. Gemessen wird damit die Chiptemperatur, die im Betrieb typisch 10 … 20 K über der Raumtemperatur liegt."),
            F("verdrahtung.png", "Verdrahtung: zwei Pmod SSD (untere Reihe), Piezo an JA1/JA5, LEDs LD4 … LD7"),
            T(["Port", "FPGA-Pin", "Verbindung", "Bedeutung"], PINS),
        ]),
        ("Theorie: 7-Segment-Anzeige, Piezo und XADC", [
            P("Die Grundlagen der 7-Segment-Ansteuerung wurden in den Berichten zu Phase I und II behandelt und gelten unverändert. Dieses Kapitel fasst sie zusammen und ergänzt die Theorie der beiden neuen Ausgaben bzw. Eingaben: Piezo und XADC."),
            H("3.1 Segmente und gemeinsame Kathode"),
            P("Eine Ziffer besteht aus sieben LED-Segmenten a … g. Im VHDL-Vektor seg(6 downto 0) steht Bit 6 für g und Bit 0 für a („gfedcba“); logisch 1 schaltet ein Segment ein (aktiv High). Innerhalb eines Pmod SSD sind die Anoden gleichnamiger Segmente beider Ziffern verbunden, der Pin C wählt die leitende Kathode. Je SSD leuchtet daher immer nur eine Ziffer."),
            F("segment_aufbau.png", "Segmentbezeichnung und Zuordnung Bit → Pmod-Pin → FPGA-Pin für beide SSD", 15),
            H("3.2 Zeitmultiplex"),
            P("Jeder ssd_driver schaltet mit einem tick_gen (DIV = CLK_HZ / (2 · REFRESH_HZ) = 100.000) jede Millisekunde zwischen Einer- und Zehnerstelle um. Jede Ziffer wird mit 500 Hz angesteuert – weit über der Flimmergrenze. Zwei unabhängige Treiber bedienen die beiden SSD."),
            F("multiplex_timing.png", "Zeitmultiplex eines SSD am Beispiel 42", 15),
            H("3.3 Neue Symbole ° und C"),
            P("Für die Temperaturanzeige wird der seg7_decoder um zwei Codes oberhalb von 9 erweitert: Code 10 erzeugt das Gradzeichen (Segmente a, b, f, g), Code 11 ein C (a, d, e, f). Die Codes 12 … 15 liefern wie bisher den Mittelstrich. Im Package stehen dafür die Konstanten SYM_DEG und SYM_C."),
            F("segment_muster.png", "Segmentmuster der Ziffern 0 … 9 und der neuen Symbole ° und C", 15),
            H("3.4 Passiver Piezo"),
            P("Ein Piezo-Schallwandler enthält eine Keramikscheibe, die sich beim Anlegen einer Spannung verformt. Eine Rechteckspannung lässt sie im Takt schwingen und erzeugt einen Ton dieser Frequenz. Ein passiver Piezo hat keinen eigenen Oszillator – Tonhöhe und Rhythmus bestimmt allein das FPGA. 1 kHz liegt im gut hörbaren Bereich und ist mit einem tick_gen exakt aus 100 MHz ableitbar (Halbperiode 50.000 Takte). Das Ein- und Ausschalten im 2-Hz-Takt ergibt das typische Wecker-Piepen."),
            H("3.5 XADC-Temperatursensor"),
            P("Der XADC der 7-Series-FPGAs (UG480) wandelt unter anderem den internen Temperatursensor (Kanal 0). Das Ergebnis steht als 12-Bit-Code in den Bits 15 … 4 des Statusregisters 0x00. Die Temperatur ergibt sich zu T = Code · 503,975 / 4096 − 273,15 °C. Gelesen wird über den Dynamic Reconfiguration Port (DRP): Die Logik legt die Adresse an DADDR, setzt DEN für einen Takt und erhält einige Takte später DRDY = 1 zusammen mit den Daten an DO."),
        ]),
        ("Bedienkonzept", [
            P("In Phase I und II wählten die Schalter one-hot eine Betriebsart. Bei der Uhr hat jeder Schalter dagegen eine eigene Funktion; mehrere Schalter dürfen gleichzeitig oben sein. Konflikte löst eine feste Priorität: Weckzeit stellen (SW2) vor Uhrzeit stellen (SW1) vor Sekundenanzeige (SW0). SW3 schaltet den Wecker unabhängig davon scharf."),
            T(["Situation", "SSD links", "SSD rechts", "Taster"], [
                ("Normalbetrieb (keine Schalter)", "Stunden", "Minuten", "Taste → 3 s Temperatur"),
                ("SW0: Sekunden", "Minuten", "Sekunden", "Taste → 3 s Temperatur"),
                ("SW1: Uhrzeit stellen", "Stunden", "Minuten", "BTN0/1 Stunde ±, BTN2/3 Minute ±"),
                ("SW2: Weckzeit stellen", "Weck-Stunde", "Weck-Minute", "wie SW1, wirkt auf die Weckzeit"),
                ("Temperatur (3 s)", "Grad (00 … 99)", "° C", "–"),
                ("Klingeln (SW3 = 1)", "je nach Schaltern", "je nach Schaltern", "jede Taste beendet"),
            ]),
            F("anzeige_modi.png", "Anzeige beider SSD und LEDs je Situation", 15),
            F("schalter_tabelle.png", "Alle 16 Schalterstellungen mit Anzeige und Tastenwirkung", 16),
            P("Entwurfsentscheidungen, die über die Aufgabenstellung hinausgehen und deshalb explizit festgelegt wurden:"),
            L([
                "Reset über den roten RESET-Taster: Uhr 00:00:00, Weckzeit 07:00, Wecker-Automat AUS (bei SW3 = 1 im nächsten Takt BEREIT).",
                "Stellen ohne Übertrag: Minute 59 → 00 ändert die Stunde nicht, Stunde 23 → 00 und 00 → 23 laufen im Kreis. So ist jede Stelle unabhängig einstellbar – wie bei handelsüblichen Digitaluhren.",
                "Während SW1 steht die Uhr, die Sekunden sind 00. Nach dem Zurückschalten beginnt eine volle erste Sekunde – die Uhr lässt sich sekundengenau mit einer Referenz synchronisieren.",
                "Auto-Repeat: Gehaltene Taste wiederholt nach 0,5 s fünfmal pro Sekunde; 59 Minuten sind in ca. 12 s eingestellt.",
                "Das Wecken löst beim Minutenwechsel auf die Weckzeit aus (hh:mm:00). Stellt man die Uhrzeit auf die Weckzeit, klingelt es nicht.",
                "Beenden: jede Taste, SW3 = 0 oder automatisch nach 60 s. Die beendende Taste verstellt nichts – auch nicht, wenn sie gehalten wird.",
                "Temperatur nur im Normalbetrieb (SW1 = SW2 = 0) und nicht beim Klingeln; Anzeige 3 s, danach wieder die Uhrzeit.",
                "Führende Nullen werden angezeigt (07 | 05).",
            ]),
        ]),
        ("Gesamtarchitektur", [
            P("Das Design besitzt genau eine Taktdomäne: Alle Register werden mit CLK100MHZ getaktet. Langsame Vorgänge – Sekunde, Multiplex, Entprellung, Auto-Repeat, Ton, Piep-Takt, XADC-Abfrage – entstehen ausschließlich über Zähler und 1-Takt-Freigabepulse. Es gibt keinen abgeleiteten Takt, damit keine Taktdomänenübergänge und eine einfache Timing-Analyse."),
            F("signalfluss.png", "Signalfluss Phase III"),
            P("Der Datenfluss: Reset und Schalter werden synchronisiert, die vier Taster entprellt und um Auto-Repeat ergänzt. Der Modus-Decoder bildet aus den Schaltern set_time, set_alarm, show_sec, armed und normal. Das Tasten-Routing verteilt die Tastenpulse je nach Situation an time_core, alarm_ctrl, den Temperatur-Timer oder nutzt sie zum Beenden. time_core zählt HH:MM:SS, alarm_ctrl vergleicht beim Minutenwechsel mit der Weckzeit, temp_sensor liest zyklisch den XADC – alle Blöcke laufen immer. Der Anzeige-MUX wählt nach Priorität, was die beiden SSD zeigen; buzzer und LED-Logik melden das Klingeln."),
            F("architektur.png", "Gesamtblockschaltbild von phase3_top"),
            F("hierarchie.png", "Modulhierarchie: neue, erweiterte und unverändert übernommene Module", 16),
            T(["Signal", "Typ / Bereich", "Bedeutung"], [
                ("rst", "std_logic", "synchron freigegebener Reset"),
                ("sw_sync", "std_logic_vector(3 downto 0)", "synchronisierte Schalter"),
                ("press / level / step", "std_logic_vector(3 downto 0)", "Druckpuls / entprellter Pegel / Schritt mit Auto-Repeat"),
                ("show_sec, set_time, set_alarm, armed, normal", "std_logic", "Modus-Decoder (SW2 vor SW1)"),
                ("t_step, a_step", "std_logic_vector(3 downto 0)", "Stellpulse an time_core bzw. alarm_ctrl"),
                ("quit_lock", "std_logic", "sperrt das Stellen bis zum Loslassen der beendenden Taste"),
                ("temp_req, temp_show", "std_logic", "Temperatur anfordern / anzeigen (3 s)"),
                ("hh, mm, ss", "natural 0 … 23 / 0 … 59", "Uhrzeit"),
                ("sec_evt, min_evt", "std_logic", "Puls mit dem neuen Sekunden- bzw. Minutenwert"),
                ("al_h, al_m", "natural 0 … 23 / 0 … 59", "Weckzeit"),
                ("ringing", "std_logic", "Wecker-Automat im Zustand KLINGELT"),
                ("buzz, beep", "std_logic", "Piezo-Signal / Piep-Takt für die LEDs"),
                ("temp_c", "natural 0 … 99", "Chiptemperatur in °C"),
                ("val_l, val_r, sym_r", "natural 0 … 99, std_logic", "Anzeigewerte, rechts Symbole ° C"),
            ]),
        ]),
        ("Eingangsstufe: Synchronisation, Entprellung, Auto-Repeat, Tasten-Routing", [
            H("6.1 Reset, Schalter und Modus-Decoder"),
            P("Reset- und Schaltersynchronisation sind aus Phase I/II übernommen: ck_rst (aktiv Low) setzt die Kette reset_sync asynchron, die Freigabe erfolgt synchron nach zwei Takten. Die Schalter durchlaufen zwei Flipflops. Der Modus-Decoder besteht aus fünf nebenläufigen Zuweisungen; set_time ist nur aktiv, wenn SW2 unten ist."),
            C(c["sync"]),
            H("6.2 Entprellung"),
            P("Jeder Taster läuft durch eine Instanz von btn_debounce aus Phase I: zwei Flipflops zur Synchronisation, dann muss der Pegel 10 ms stabil sein. Jeder akzeptierte Druck liefert genau einen 1-Takt-Puls press. Für Phase III ist der Ausgang level_o hinzugekommen, der den entprellten Pegel ausgibt – Phase I und II sind davon nicht betroffen."),
            F("entprell_timing.png", "Zeitverlauf der Entprellung (aus Phase I)", 15),
            C(c["btn"]),
            H("6.3 Auto-Repeat (btn_repeat)"),
            P("btn_repeat erzeugt aus press und level die Stellschritte step: Der Druck selbst ergibt sofort einen Schritt. Bleibt die Taste gedrückt, folgt nach DELAY_CYCLES (0,5 s) ein Schritt und danach alle PERIOD_CYCLES (0,2 s) ein weiterer. Beim Loslassen (level = 0) wird der Zähler gelöscht. Beide Zeiten werden in phase3_top aus CLK_HZ berechnet und skalieren in der Simulation mit."),
            F("autorepeat_timing.png", "Auto-Repeat: sofort, nach 0,5 s, dann alle 0,2 s", 16),
            C(c["repeat"]),
            H("6.4 Tasten-Routing"),
            P("Dieselben vier Taster haben je nach Situation eine andere Bedeutung. Klingelt der Wecker, beendet jeder Druck nur das Klingeln. quit_lock sperrt danach das Stellen, bis alle Tasten losgelassen sind – sonst würde der Auto-Repeat einer gehaltenen Taste die Zeit verstellen. Ohne Klingeln gehen die Schritte bei SW2 an die Weckzeit, bei SW1 an die Uhrzeit; im Normalbetrieb fordert jeder Druck die Temperaturanzeige an."),
            F("tasten_routing.png", "Tasten-Routing: Klingeln → beenden, SW2 → Weckzeit, SW1 → Uhrzeit, sonst Temperatur", 16),
            C(c["route"]),
        ]),
        ("Uhrwerk time_core", [
            P("time_core enthält die Uhrzeit als drei Register h (0 … 23), m (0 … 59) und s (0 … 59) – binär, nicht BCD. Zerlegt in Ziffern wird erst im Anzeigepfad. Ein eigener tick_gen mit DIV = CLK_HZ liefert den Sekundenpuls. Neben der Zeit gibt das Modul zwei Ereignisse aus: sec_o mit jedem neuen Sekundenwert (für LD7) und min_o mit jedem neuen Minutenwert (für den Wecker)."),
            F("modus_normal.png", "Aktiver Datenpfad im Normalbetrieb: HH | MM (mit SW0 analog MM | SS)", 14),
            H("7.1 Sekundentakt und Übertragskaskade"),
            P("Bei jedem Sekundenpuls wird s erhöht; bei 59 folgt 0 und der Übertrag in m, bei 59 Minuten der Übertrag in h, nach 23 wieder 0. Alle Grenzen werden vor der Rechnung geprüft, kein Register verlässt seinen Bereich. Wichtig für den Wecker: min_evt wird in derselben Taktflanke gesetzt, in der die neue Minute in m übernommen wird – der Puls erscheint also einen Takt nach dem Sekundenpuls, zusammen mit dem neuen Wert. alarm_ctrl vergleicht damit immer die neue Uhrzeit."),
            F("uhr_kaskade.png", "Übertragskaskade Sekunden → Minuten → Stunden", 16),
            C(c["run"]),
            F("zeitbasis.png", "Zeitbasis am Tageswechsel 23:59:59 → 00:00:00", 16),
            T(["Größe", "Formel", "Wert (Board)", "Wert (Simulation)"], [
                ("Systemtakt", "CLK_HZ", "100 MHz", "1 kHz (skaliert)"),
                ("Sekundenpuls", "DIV = CLK_HZ", "100.000.000 Takte", "1.000 Takte"),
                ("Multiplex-Slot", "CLK_HZ / (2 · REFRESH_HZ)", "1 ms", "5 Takte"),
                ("Entprellung", "DEBOUNCE_CYCLES", "10 ms", "4 Takte"),
                ("Auto-Repeat", "CLK_HZ / 2, CLK_HZ / 5", "0,5 s / 0,2 s", "500 / 200 Takte"),
                ("Piezo-Ton", "CLK_HZ / (2 · TONE_HZ)", "1 kHz", "100 Hz (TONE_HZ = 100)"),
                ("Piep-Takt", "CLK_HZ / (2 · BEEP_HZ)", "2 Hz: 250 ms an / aus", "250 Takte"),
                ("XADC-Abfrage", "CLK_HZ / 4", "alle 250 ms", "250 Takte"),
                ("Temperaturanzeige", "TEMP_SEC · CLK_HZ", "3 s", "3.000 Takte"),
                ("Klingeldauer", "RING_SEC", "60 s", "60.000 Takte"),
            ]),
            H("7.2 Uhrzeit stellen"),
            P("Mit SW1 = 1 (und SW2 = 0) ist set_i aktiv. Der Sekundenteiler wird über en = 0 angehalten und über clr = 1 gelöscht, s wird 0. Die Stellpulse inc_h/dec_h und inc_m/dec_m verändern Stunden und Minuten jeweils im Kreis, ohne Übertrag in die andere Stelle. Nach dem Zurückschalten beginnt der Teiler bei 0 – die erste Sekunde ist vollständig."),
            F("modus_zeit.png", "Aktiver Datenpfad beim Stellen der Uhrzeit (SW1)", 14),
            F("stellen.png", "Stellen: Stunden und Minuten laufen getrennt im Kreis", 16),
            C(c["set"]),
            C(c["tick"]),
            T(["Uhrzeit vorher", "Taste", "Uhrzeit nachher"], [
                ("00:01", "BTN1 (Stunde −)", "23:01"),
                ("23:00", "BTN3 (Minute −)", "23:59 – Stunde bleibt"),
                ("23:59", "BTN2 (Minute +)", "23:00 – Stunde bleibt"),
                ("23:59", "BTN0 (Stunde +)", "00:59"),
                ("00:00", "BTN2 1,2 s gehalten", "00:05 (Auto-Repeat)"),
            ]),
        ]),
        ("Weckzeit und Wecker-Automat alarm_ctrl", [
            P("alarm_ctrl enthält zwei Teile: das Weckzeit-Register ah:am und den Wecker-Automaten. Das Register wird mit SW2 und denselben vier Tasten gestellt wie die Uhrzeit – mit identischer Logik (Kreis ohne Übertrag). Nach Reset steht die Weckzeit auf 07:00. Die Uhr läuft beim Stellen der Weckzeit weiter."),
            F("modus_weckzeit.png", "Aktiver Datenpfad beim Stellen der Weckzeit (SW2)", 14),
            H("8.1 Automat mit drei Zuständen"),
            P("Der Automat ist ein Moore-Automat mit den Zuständen AUS, BEREIT und KLINGELT; der Ausgang ringing ist genau im Zustand KLINGELT 1. Ausgelöst wird in BEREIT, wenn time_core den Minutenwechsel meldet (min_i = 1) und die neue Uhrzeit hh:mm gleich der Weckzeit ist. SW3 = 0 hat in BEREIT und KLINGELT Vorrang und führt nach AUS."),
            F("wecker_automat.png", "Zustandsdiagramm des Wecker-Automaten"),
            T(["Zustand", "ringing", "Übergang", "Bedingung"], [
                ("AUS", "0", "→ BEREIT", "armed_i = 1 (SW3)"),
                ("BEREIT", "0", "→ AUS", "armed_i = 0"),
                ("BEREIT", "0", "→ KLINGELT", "min_i = 1 und hh = ah und mm = am"),
                ("KLINGELT", "1", "→ AUS", "armed_i = 0"),
                ("KLINGELT", "1", "→ BEREIT", "quit_i = 1 (beliebige Taste)"),
                ("KLINGELT", "1", "→ BEREIT", "RING_SEC = 60 Sekunden vergangen"),
            ]),
            C(c["fsm"]),
            H("8.2 Ablauf beim Wecken"),
            P("Beispiel Weckzeit 07:00: Bei 06:59:59 kommt der nächste Sekundenpuls, time_core schaltet auf 07:00:00 und setzt min_evt. Im folgenden Takt wechselt der Automat nach KLINGELT. Der Piezo piept sofort, LD4 … LD7 blinken im selben Takt. Ein Tastendruck führt zurück nach BEREIT; die nächste Auslösung ist erst wieder beim nächsten Erreichen der Weckzeit, also nach 24 h."),
            F("alarm_ablauf.png", "Zeitverlauf: Auslösung, Piepen, LEDs und Beenden per Taste"),
            H("8.3 Begründung der Entwurfsentscheidungen"),
            L([
                "Auslösung beim Minutenwechsel statt bei „Uhrzeit = Weckzeit“: Nach dem Beenden ist die Uhrzeit noch eine Minute lang gleich der Weckzeit – ein Pegelvergleich würde sofort wieder auslösen. Mit dem Ereignis min_i braucht der Automat keinen zusätzlichen Zustand „stumm geschaltet“.",
                "Beim Stellen der Uhrzeit steht die Uhr, es entsteht kein min_i – also kein Klingeln, wenn man die Uhrzeit auf die Weckzeit stellt.",
                "Die 60 s zählt ein eigener tick_gen, der außerhalb von KLINGELT gelöscht ist. Er läuft unabhängig vom Uhrwerk – auch wenn dieses beim Stellen angehalten ist – und beginnt mit dem Klingeln bei 0.",
                "quit_i ist ein beliebiger Druckpuls. Die Sperre gegen Verstellen durch eine gehaltene Taste (quit_lock) liegt im Tasten-Routing von phase3_top.",
            ]),
            C(c["ring"]),
        ]),
        ("Signalausgabe: Piezo und LEDs", [
            P("Solange ringing = 1 ist, erzeugt das Modul buzzer das akustische Signal, und die LED-Logik schaltet alle vier LEDs auf den Piep-Takt. So ist das Wecken auch ohne Ton sichtbar."),
            F("modus_alarm.png", "Aktiver Datenpfad beim Klingeln", 14),
            H("9.1 Tonerzeugung (buzzer)"),
            P("buzzer enthält zwei tick_gen: u_tone mit DIV = CLK_HZ / (2 · TONE_HZ) = 50.000 schaltet das Signal tone alle 0,5 ms um (1 kHz), u_beep mit DIV = CLK_HZ / (2 · BEEP_HZ) = 25.000.000 schaltet beep alle 250 ms um (2 Hz). Der Piezo erhält buzz = tone and beep, also 250 ms Ton und 250 ms Pause. Beide Teiler sind gelöscht, solange en = 0 ist; dadurch beginnt jedes Klingeln sofort mit einem vollständigen Piep. buzz ist registriert, der Ausgang damit störimpulsfrei."),
            F("buzzer_signal.png", "Tonerzeugung: 1-kHz-Rechteck, im 2-Hz-Takt ein- und ausgeschaltet", 16),
            C(c["buzz"]),
            H("9.2 LEDs"),
            P("Im Normalfall zeigen die LEDs den Status: LD4 = Wecker scharf (SW3), LD5 = Uhrzeit stellen, LD6 = Weckzeit stellen, LD7 wechselt mit jeder gezählten Sekunde (heartbeat). Steht die Uhr beim Stellen, bleibt LD7 stehen – ein sichtbarer Hinweis. Beim Klingeln blinken alle vier mit beep_o, also synchron zum Piepen."),
            C(c["led"]),
            T(["LED", "Port", "Normal", "Klingeln"], [
                ("LD4", "led[0], H5", "SW3: Wecker scharf", "blinkt 2 Hz"),
                ("LD5", "led[1], J5", "Uhrzeit stellen (SW1, nicht SW2)", "blinkt 2 Hz"),
                ("LD6", "led[2], T9", "Weckzeit stellen (SW2)", "blinkt 2 Hz"),
                ("LD7", "led[3], T10", "wechselt jede Sekunde", "blinkt 2 Hz"),
            ]),
        ]),
        ("Option: Temperaturanzeige mit dem XADC", [
            P("Die Option der Aufgabenstellung ist mit dem XADC des FPGAs umgesetzt. Im Normalbetrieb zeigt ein Druck auf eine beliebige Taste drei Sekunden lang die Chiptemperatur: links die Gradzahl, rechts „°C“. Danach erscheint wieder die Uhrzeit."),
            F("modus_temp.png", "Aktiver Datenpfad bei der Temperaturanzeige", 14),
            F("temperatur.png", "Temperaturmessung: XADC → DRP-Leseautomat → Umrechnung → Anzeige", 16),
            H("10.1 XADC-Konfiguration"),
            P("temp_sensor instanziiert das XADC-Primitive über eine Komponentendeklaration. Die Konfigurationsregister werden über Generics vorbelegt: INIT_40 = 0000h wählt Kanal 0 (Temperatursensor), INIT_41 = 31AFh den Einzelkanal-Modus (SEQ = 0011) mit abgeschalteten Alarmen, INIT_42 = 0400h teilt den 100-MHz-DCLK durch 4 auf 25 MHz ADCCLK (zulässig bis 26 MHz). Der XADC wandelt danach dauerhaft und legt jedes Ergebnis in Register 0x00 ab. Vivado bindet die Komponente an das UNISIM-Primitive; in der Simulation bindet sie an das Modell sim/xadc_model.vhd."),
            C(c["xadc"]),
            H("10.2 DRP-Leseautomat"),
            P("Ein tick_gen erzeugt alle 250 ms einen Puls poll. Der Automat wechselt dann von IDLE nach READ und legt für genau einen Takt DEN = 1 bei DADDR = 00h an. In WAIT wartet er auf DRDY, übernimmt die Bits 15 … 4 von DO, rechnet sie um und kehrt nach IDLE zurück. Geschrieben wird nie (DWE = 0)."),
            F("drp_automat.png", "DRP-Leseautomat in temp_sensor", 16),
            C(c["drp"]),
            H("10.3 Umrechnung in ganze Grad"),
            P("Die Funktion xadc_to_celsius in clock_pkg rechnet die Formel aus UG480 ganzzahlig: 503,975 wird durch 504 angenähert (Fehler < 0,01 %), der Summand 1434 = (0,5 − 0,15) · 4096 sorgt für Rundung und berücksichtigt den Nachkommaanteil von 273,15. Die Division durch 4096 ist ein Schieben um 12 Bit, die Multiplikation mit der Konstanten 504 setzt die Synthese in Addierer um. Das Ergebnis wird auf 0 … 99 begrenzt, damit es auf das linke SSD passt."),
            C(c["conv"]),
            T(["XADC-Code", "exakt (°C)", "xadc_to_celsius"], [
                ("0", "−273,15", "0 (begrenzt)"),
                ("2423", "24,98", "25"),
                ("2561", "41,96", "42 (Wert des Simulationsmodells)"),
                ("2600", "46,75", "47"),
                ("4095", "230,7", "99 (begrenzt)"),
            ]),
            H("10.4 Anzeige für drei Sekunden"),
            P("Der Temperatur-Timer in phase3_top setzt temp_show bei temp_req und löscht es nach TEMP_SEC · CLK_HZ Takten. Ein Schalter auf SW1 oder SW2 oder ein beginnendes Klingeln brechen die Anzeige sofort ab. Ein weiterer Tastendruck während der Anzeige startet die drei Sekunden neu."),
            C(c["temp_show"]),
        ]),
        ("Anzeigepfad und Anzeige-Priorität", [
            P("Der Anzeige-MUX ist ein kombinatorischer Prozess mit einer if-elsif-Kette, die die Priorität direkt abbildet. Ergebnis sind zwei Werte 0 … 99 und das Flag sym_r. to_bcd2 zerlegt die Werte in Ziffern; ist sym_r = 1, werden rechts statt der Ziffern die Codes SYM_DEG und SYM_C an den ssd_driver gelegt. Da eine Uhr immer etwas anzeigt, wird der blank-Eingang des ssd_driver in Phase III nicht mehr benötigt."),
            F("anzeigepfad.png", "Anzeigepfad beider SSD mit Symbolumschaltung", 16),
            T(["Priorität", "Bedingung", "SSD links", "SSD rechts"], [
                ("1", "set_alarm (SW2)", "al_h", "al_m"),
                ("2", "set_time (SW1)", "hh", "mm"),
                ("3", "temp_show", "temp_c", "° C (sym_r = 1)"),
                ("4", "show_sec (SW0)", "mm", "ss"),
                ("5", "sonst", "hh", "mm"),
            ]),
            C(c["mux"]),
            P("Die Erweiterung des seg7_decoder um die beiden Symbole ist rein kombinatorisch und ändert das Verhalten für 0 … 9 nicht:"),
            C(c["seg"]),
        ]),
        ("Modulhierarchie, Wiederverwendung und Dateien", [
            P("Alle Quellen liegen lokal in phase_3/src; das Projekt ist eigenständig. Die erste Weckerversion aus prj_final, die bisher in phase_3 lag, ist unverändert nach phase_3/alt verschoben. Die Roadmap fordert einen modularen VHDL-Aufbau – deshalb sind die Funktionen der Uhr anders als in Phase I/II eigene Entities mit klaren Schnittstellen."),
            T(["Datei", "Inhalt", "Status"], [
                ("src/phase3_top.vhd", "Top-Level: Sync, Modus-Decoder, Tasten-Routing, Temperatur-Timer, LEDs, Anzeige-MUX", "neu"),
                ("src/time_core.vhd", "Uhrwerk HH:MM:SS, Stellen, sec_o/min_o", "neu"),
                ("src/alarm_ctrl.vhd", "Weckzeit-Register, Wecker-Automat, 60-s-Zähler", "neu"),
                ("src/buzzer.vhd", "1-kHz-Ton im 2-Hz-Takt, beep_o", "neu"),
                ("src/btn_repeat.vhd", "Auto-Repeat (4 Instanzen)", "neu"),
                ("src/temp_sensor.vhd", "XADC + DRP-Leseautomat", "neu"),
                ("src/btn_debounce.vhd", "Entprellung (4 Instanzen)", "erweitert um level_o"),
                ("src/seg7_decoder.vhd", "BCD → gfedcba", "erweitert um ° und C"),
                ("src/clock_pkg.vhd", "bcd2_t, to_bcd2, max_nat", "erweitert um SYM_DEG, SYM_C, xadc_to_celsius"),
                ("src/tick_gen.vhd", "generischer Pulsgeber (8 Instanzen)", "unverändert"),
                ("src/ssd_driver.vhd", "Multiplex zweier Ziffern (2 Instanzen)", "unverändert"),
                ("sim/tb_phase3_top.vhd", "selbstprüfende Testbench", "neu"),
                ("sim/xadc_model.vhd", "Verhaltensmodell des XADC-DRP", "neu"),
                ("constraints/arty_a7_35_ssd.xdc", "Pins, IO-Standard, Takt", "erweitert um led, buzzer_o"),
                ("scripts/run_sim.ps1, create_project.tcl", "GHDL-Simulation, Vivado-Projekt", "angepasst"),
            ]),
            P("tick_gen ist das am häufigsten verwendete Modul: Sekundenteiler im Uhrwerk, 60-s-Zähler im Wecker, Ton- und Piep-Teiler im buzzer, Abfragetakt im temp_sensor und je ein Multiplex-Teiler in den beiden ssd_driver – acht Instanzen mit unterschiedlichen Generics, aber identischem Code."),
            P("Die Generics CLK_HZ, DEBOUNCE_CYCLES, REFRESH_HZ, TONE_HZ, RING_SEC und TEMP_SEC trennen Logik und Zeitkonstanten. Alle Teiler werden aus CLK_HZ berechnet; die Testbench verkleinert CLK_HZ und prüft dieselbe Logik in kurzer Simulationszeit."),
            P("Der synthetisierbare Code verwendet ausschließlich VHDL-93-Sprachmittel (bedingte Zuweisungen nur nebenläufig, keine Ausdrücke in Port-Maps, Defaultwerte für alle Register). Analyse und Synthese aller Quellen mit GHDL im Modus --std=93c liefen fehlerfrei; bei der Synthese diente das XADC-Modell als Platzhalter für das Primitive. Das Vivado-Projekt wird als VHDL-2008 angelegt, weil die Testbench std.env.finish verwendet."),
        ]),
        ("Pin-Constraints und Vivado-Ablauf", [
            P("constraints/arty_a7_35_ssd.xdc ordnet alle 31 Ports zu, setzt LVCMOS33 und beschreibt den 100-MHz-Takt (create_clock, Periode 10 ns). Gegenüber Phase II sind die vier LEDs und der Piezo-Ausgang hinzugekommen; Schalter, Taster und beide SSD sind unverändert. Der XADC braucht keine Pin-Constraints – er ist intern."),
            C(c["xdc"]),
            P("Projektanlage: Im Ordner phase_3 „vivado -mode gui -source scripts/create_project.tcl“ ausführen oder im Vivado-Tcl-Terminal „source scripts/create_project.tcl“. Das Skript erkennt die Phase am Ordnernamen, legt das Projekt unter vivado/ an und setzt phase3_top bzw. tb_phase3_top als Top-Level. sim/xadc_model.vhd liegt nur im Simulations-Fileset; in der Synthese wird die Komponente XADC an das echte Primitive gebunden. Danach: Behavioral Simulation, Synthesis, Implementation, Report Timing Summary / DRC, Generate Bitstream, Hardware Manager."),
            P("Hinweis zur Behavioral Simulation in Vivado: Die Testbench simuliert rund 500 beschleunigte Sekunden (≈ 5 Mio. Takte). In xsim dauert das länger als in GHDL, ist aber in wenigen Minuten erledigt."),
            T(["Prüfpunkt", "Akzeptanzkriterium"], [
                ("Top-Level", "phase3_top / tb_phase3_top"),
                ("Part", "xc7a35ticsg324-1L"),
                ("Ports", "alle 31 Ports zugeordnet, keine unconstrained-IO-Warnung"),
                ("XADC", "Primitive XADC in der Netzliste (Utilization: 1 XADC)"),
                ("Timing", "10-ns-Takt, WNS und WHS ≥ 0"),
                ("Bitstream", "erzeugt und auf das Board geladen"),
            ]),
        ]),
        ("Simulation und Testergebnisse", [
            P("tb_phase3_top ist selbstprüfend und betrachtet das Design als Black Box: Assertions prüfen nur die externen Ausgänge – Segmente und Ziffernauswahl beider SSD, die LEDs und buzzer_o. Die Prozedur read_ssd beobachtet beide SSD über 12 Takte, dekodiert jedes Muster zurück in eine Ziffer bzw. die Symbole ° und C und verlangt, dass jeder Zeitschlitz gesehen wird und stabil ist. Interne Signale werden nicht gelesen; die Sekundenphase bestimmt die Testbench über LD7."),
            P("Simulationsparameter: CLK_HZ = 1000 (1 s = 1.000 Takte), DEBOUNCE_CYCLES = 4, REFRESH_HZ = 100, TONE_HZ = 100 (Ton = 10 Takte Periode). Daraus folgen Auto-Repeat 500/200 Takte, Piep-Takt 250 Takte, Klingeldauer 60.000 Takte und Temperaturanzeige 3.000 Takte. Das XADC-Modell liefert bei jedem DRP-Lesezugriff nach drei Takten den Code 2561 (= 42 °C). Die Testbench läuft damit über rund 500 simulierte Sekunden – einschließlich Tageswechsel und vier Weckvorgängen – in ca. 4 s Rechenzeit."),
            F("testablauf.png", "Ablauf der Testbench über die simulierte Zeit"),
            C(c["tb"]),
            P("Der Abschnitt zum ersten Wecken prüft Zeitpunkt, Ton, Pause und LEDs:"),
            C(c["tb_alarm"]),
            T(["ID", "Stimulus", "Erwartung"], [
                ("P3-16", "xadc_to_celsius(2423 / 2561 / 0 / 4095)", "25 / 42 / 0 / 99"),
                ("P3-01/02/17", "Reset, sw = 0000 / 0100", "00 | 00, 07 | 00, LEDs 0000 / LD6"),
                ("P3-03/04", "SW0, Sekunde 1 … 61", "MM | SS = 00 | 01 … 01 | 01"),
                ("P3-06", "SW1 + SW0; BTN1, BTN3, BTN3, BTN2, BTN3, BTN0, BTN1", "23|01, 23|00, 23|59, 23|00, 23|59, 00|59, 23|59"),
                ("P3-06", "3 s in SW1 warten", "23 | 59, LD7 unverändert"),
                ("P3-07", "SW1 → 0, SW0", "59 | 00, nächster Sekundenpuls nach 1.000 Takten"),
                ("P3-05", "60 s laufen lassen", "59 | 59 → 00 | 00, HH | MM = 00 | 00"),
                ("P3-08", "BTN2 / BTN3 1,2 s gehalten, BTN0 0,3 s", "+5, −5, +1"),
                ("P3-10/11/12", "Uhr 06:59, SW3 = 1", "Klingeln nach genau 60 s, Ton, Pause stumm, LEDs 1111 / 0000"),
                ("P3-13", "BTN0 beim Klingeln", "stumm, Anzeige 07 | 00, LD4"),
                ("P3-09", "SW1 + SW2, BTN2", "Weckzeit 07 | 01, Uhr läuft weiter"),
                ("P3-14", "Wecken 07:01 ohne Eingriff", "nach 59 s Ton, nach 60 s stumm"),
                ("P3-13", "Klingeln in SW2, BTN2 1,2 s gehalten", "stumm, Weckzeit bleibt 07 | 03, nächster Druck → 07 | 04"),
                ("P3-14", "Wecken 07:04, SW3 = 0, wieder SW3 = 1", "stumm, LD4 aus, kein erneutes Klingeln"),
                ("P3-10", "Weckzeit 07:05, SW3 = 0", "62 s stumm, Uhr 07 | 05"),
                ("P3-15", "BTN1 im Normalbetrieb", "42 | °C für 3 s, dann 07 | 05"),
                ("P3-18", "Reset bei SW3 = 1", "00 | 00, Weckzeit 07 | 00, Piezo aus"),
            ]),
            P(f"Ergebnis mit GHDL 6.0.0: „{PASS_TEXT}“ nach {SIM_TIME} Simulationszeit, ohne Assertion-Fehler. Das Protokoll liegt in sim/testergebnis.txt. Aufruf aus dem Ordner phase_3: ./scripts/run_sim.ps1 -Ghdl <Pfad zu ghdl.exe> [-Wave]."),
            P("Gegenprobe der Testbench: In einer Kopie des Designs wurde im Wecker-Automaten die Bedingung min_i = 1 entfernt, sodass der Automat auf „Uhrzeit = Weckzeit“ reagiert. Die Testbench bricht dann ab („after quit: buzzer active“) – genau der Fehler, den die Auslösung beim Minutenwechsel verhindert. Die Tests erkennen also tatsächlich Fehlverhalten."),
            P("Grenzen der Simulation: Die Zeitkonstanten sind verkleinert; geprüft wird die Logik, nicht die Ganggenauigkeit des Oszillators. Das echte XADC-Primitive, die Lautstärke des Piezos, Prellen realer Taster und die Steckerorientierung lassen sich nur am Board prüfen."),
        ]),
        ("Boardabnahme, Fazit und Quellen", [
            P("Die logischen Anforderungen sind in der RTL-Simulation nachgewiesen. Offen sind Synthese, Implementation und Timing-Analyse in Vivado sowie der Boardtest. Die folgende Prüfliste ist ein Abnahmeplan; Datum, Vivado-Version und Beobachtungen werden beim Test eingetragen."),
            L([
                "[ ] Verdrahtung bei ausgeschalteter Versorgung geprüft (SSD untere Reihe; Piezo JA1/JA5, ggf. per Jumper-Kabel)",
                "[ ] Nach RESET: 00 | 00, LD7 wechselt jede Sekunde; SW0: Sekunden zählen (über 60 s mit Handy-Uhr vergleichen)",
                "[ ] SW1: Uhr steht, LD5 an; BTN0 … BTN3 stellen im Kreis ohne Übertrag; Halten = Auto-Repeat",
                "[ ] SW1 zurück: Uhr startet mit Sekunde 00 und voller erster Sekunde",
                "[ ] SW2: Weckzeit 07 | 00, LD6 an; Stellen; SW1 + SW2 zeigt die Weckzeit",
                "[ ] Weckzeit = aktuelle Zeit + 1 min, SW3: bei hh:mm:00 Piepton 2 Hz, LD4 … LD7 blinken",
                "[ ] Taste beendet, ohne zu verstellen; ohne Eingriff Ende nach 60 s; SW3 = 0 beendet sofort",
                "[ ] Normalbetrieb, Taste: 3 s Temperatur „tt °C“ (plausibel 30 … 60 °C), danach Uhrzeit",
                "[ ] Ziffern links/rechts nicht vertauscht; kein Flackern oder Ghosting; Piezo deutlich hörbar",
                "[ ] Timing-Bericht ohne Verletzungen; Utilization zeigt 1 XADC",
            ]),
            P("Fazit: Phase III erfüllt die Aufgabenstellung vollständig: Ausgabe von Stunden und Minuten, Sekunden per Schalter, Stellen von Uhrzeit und Weckzeit mit Tastern +/−, Wecksignal optisch über vier LEDs und akustisch über einen Piezo – und die Option Temperaturanzeige über den XADC. Entsprechend der Roadmap ist der Entwurf mit Blockschaltbild und Automaten dokumentiert und modular implementiert. Aus Phase I und II wurden fünf Module übernommen, drei davon abwärtskompatibel erweitert; sechs Entities sind neu. Die selbstprüfende Testbench deckt alle 18 Anforderungen ab."),
            P("Ausblick: Schlummerfunktion (Snooze) als vierter Zustand des Automaten, 12-h-Anzeige, Raumtemperatur statt Chiptemperatur mit einem Pmod TMP3 (I²C), Synchronisation über ein DCF77-Funkuhrmodul, Helligkeitsregelung der SSD per PWM."),
            *[P(s) for s in SOURCES],
        ]),
    ]


# --------------------------------------------------------------------------- DOCX

def shade(cell, color):
    properties = cell._tc.get_or_add_tcPr()
    fill = OxmlElement("w:shd")
    fill.set(qn("w:val"), "clear")
    fill.set(qn("w:color"), "auto")
    fill.set(qn("w:fill"), color)
    properties.append(fill)


def make_docx(path, content):
    doc = Document()
    setup = doc.sections[0]
    setup.page_height, setup.page_width = Cm(29.7), Cm(21)
    setup.top_margin = setup.bottom_margin = Cm(1.8)
    setup.left_margin = setup.right_margin = Cm(2)
    normal = doc.styles["Normal"]
    normal.font.name, normal.font.size = "Calibri", DocPt(10.5)
    normal.paragraph_format.space_after = DocPt(6)
    normal.paragraph_format.line_spacing = 1.1
    for name in ["Title", "Heading 1", "Heading 2"]:
        doc.styles[name].font.color.rgb = DocColor.from_string(RED if name != "Heading 2" else TEAL)
    setup.header.paragraphs[0].text = f"DIGITALE SCHALTUNGSTECHNIK  |  {TITLE}"
    setup.header.paragraphs[0].style = doc.styles["Caption"]
    footer = setup.footer.paragraphs[0]
    footer.text = "Arty A7-35T / 2 × Pmod SSD / Piezo  |  RTL-Simulation bestanden; Vivado-Build und Boardtest offen  |  Seite "
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    footer._p.append(field)

    doc.add_heading(TITLE, 0)
    doc.add_paragraph(f"Laborbericht Digitale Schaltungstechnik  |  {GROUP}", "Subtitle")
    doc.add_paragraph("Inhalt", "Heading 2")
    for index, (title, _) in enumerate(content, 1):
        doc.add_paragraph(f"{index:02d}  {title}")
    doc.add_picture(str(IMG / "architektur.png"), width=Cm(17))
    caption = doc.add_paragraph("Gesamtblockschaltbild (Details in Kapitel 05)", "Caption")
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER

    figure = 0
    for index, (title, blocks) in enumerate(content, 1):
        if index == 1:
            doc.add_page_break()
        doc.add_heading(f"{index:02d}  {title}", 1)
        for block in blocks:
            kind = block[0]
            if kind == "p":
                paragraph = doc.add_paragraph(block[1])
                if block[1].startswith(("Digilent", "GHDL-", "AMD/", "Aufgabenstellung:", "Lokale Referenz:")):
                    for run in paragraph.runs:
                        run.font.size = DocPt(8.5)
            elif kind == "h2":
                doc.add_heading(block[1], 2)
            elif kind == "list":
                for item in block[1]:
                    doc.add_paragraph(item, "List Bullet")
            elif kind == "img":
                figure += 1
                doc.add_picture(str(IMG / block[1]), width=Cm(block[3]))
                doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
                caption = doc.add_paragraph(f"Abbildung {figure}: {block[2]}", "Caption")
                caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
            elif kind == "table":
                headers, rows = block[1], block[2]
                table = doc.add_table(rows=1, cols=len(headers))
                table.style = "Table Grid"
                for cell, text in zip(table.rows[0].cells, headers):
                    cell.text = text
                    shade(cell, TEAL)
                    for run in cell.paragraphs[0].runs:
                        run.font.bold = True
                        run.font.color.rgb = DocColor.from_string("FFFFFF")
                for r, row in enumerate(rows):
                    cells = table.add_row().cells
                    for cell, text in zip(cells, row):
                        cell.text = text
                        if r % 2 == 0:
                            shade(cell, LIGHT)
                for row in table.rows:
                    for cell in row.cells:
                        for paragraph in cell.paragraphs:
                            paragraph.paragraph_format.space_after = DocPt(1)
                            for run in paragraph.runs:
                                run.font.size = DocPt(9)
                doc.add_paragraph()
            elif kind == "code":
                paragraph = doc.add_paragraph()
                paragraph.paragraph_format.space_after = DocPt(8)
                paragraph.paragraph_format.line_spacing = 1.0
                properties = paragraph._p.get_or_add_pPr()
                fill = OxmlElement("w:shd")
                fill.set(qn("w:val"), "clear")
                fill.set(qn("w:fill"), LIGHT)
                properties.append(fill)
                run = paragraph.add_run(block[1])
                run.font.name, run.font.size = "Consolas", DocPt(8.5)
    doc.save(path)


def make_markdown(path, content):
    lines = [f"# {TITLE}", "", f"Laborbericht Digitale Schaltungstechnik | {GROUP}", "",
             "Status: RTL-Simulation (GHDL 6.0.0) bestanden; Vivado-Build und physischer Boardtest offen.", "",
             "![Gesamtblockschaltbild](img/architektur.png)", ""]
    figure = 0
    for index, (title, blocks) in enumerate(content, 1):
        lines += [f"## {index:02d} {title}", ""]
        for block in blocks:
            kind = block[0]
            if kind == "p":
                lines += [block[1], ""]
            elif kind == "h2":
                lines += [f"### {block[1]}", ""]
            elif kind == "list":
                lines += [f"- {item}" for item in block[1]] + [""]
            elif kind == "img":
                figure += 1
                lines += [f"![{block[2]}](img/{block[1]})", "", f"*Abbildung {figure}: {block[2]}*", ""]
            elif kind == "table":
                headers, rows = block[1], block[2]
                lines += ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
                lines += ["| " + " | ".join(cell.replace("|", "\\|") for cell in row) + " |" for row in rows] + [""]
            elif kind == "code":
                lines += ["```vhdl", block[1], "```", ""]
    path.write_text("\n".join(lines), encoding="utf-8")


# --------------------------------------------------------------------------- PPTX

def S(title, minutes, notes, bullets=(), image=None, layout=None, code=None, subtitle=None):
    layout = layout or ("image" if image and not bullets else "split" if image else "code" if code else "text")
    return dict(title=title, minutes=minutes, notes=notes, bullets=list(bullets), image=image,
                layout=layout, code=code, subtitle=subtitle)


def slides():
    c = code_snippets()
    return [
        S("Digitale Uhr mit Wecker", 1.0,
          "Begrüßung, Vorstellung von Marc und Maxi. Thema: Phase III, der Abschluss des Labors – eine digitale Uhr mit Wecker auf dem Arty A7-35T mit zwei 7-Segment-Anzeigen. "
          "Wir haben alle Punkte der Aufgabe umgesetzt, inklusive der Option Temperaturanzeige. Den ersten Teil – Aufgabe, Hardware, Architektur, Eingänge und Uhrwerk – stellt Marc vor, den zweiten Teil – Wecker, Signalausgabe, Temperatur und Test – Maxi. Insgesamt etwa 40 Minuten, danach Fragen.",
          ["Labor Digitale Schaltungstechnik – Phase III", "Arty A7-35T + 2 × Pmod SSD + Piezo", "Marc (91) & Maxi (93)"], "signalfluss.png", layout="title"),
        S("Agenda", 0.5,
          "Wir folgen der Roadmap aus der Aufgabenstellung: erst Aufgabe und Bedienkonzept, dann der Entwurf mit Blockschaltbild und Automaten, dann die Implementierung der einzelnen Module und zum Schluss Test in Simulation und am Board.",
          ["1  Aufgabe, Hardware, Bedienkonzept", "2  Entwurf: Blockschaltbild, Hierarchie", "3  Eingänge und Uhrwerk (Marc)",
           "4  Wecker-Automat, Piezo, LEDs (Maxi)", "5  Option Temperatur mit dem XADC", "6  Test, Ergebnis, Fazit"]),
        S("Aufgabenstellung Phase III", 1.0,
          "Laut Folie 208: Die Uhr gibt Stunden und Minuten auf 7-Segment-Anzeigen aus, ein Schalter schaltet auf Sekunden um, gestellt wird mit Tastern plus und minus. "
          "Der Wecker hat eine eigene Weckzeit, ebenfalls mit plus und minus einstellbar, und gibt das Signal optisch über LEDs und akustisch aus. Als Option eine Temperaturanzeige – die haben wir auch umgesetzt.",
          ["Uhr: Stunden, Minuten auf 7-Segment", "Schalter: Ausgabe Sekunden", "Uhrzeit stellen mit Tastern +/−",
           "Wecker: Weckzeit +/−, Signal optisch (LEDs) + akustisch", "Option: Anzeige Temperatur"]),
        S("Roadmap und unser Vorgehen", 0.5,
          "Folie 209 gibt die Roadmap vor: Entwurf mit Blockdiagramm und Automaten, Implementierung als modularer VHDL-Aufbau, Test mit Testbench und am Board, Ergebnis als Präsentation. "
          "Genau so ist auch dieser Vortrag gegliedert. Neu gegenüber Phase I und II ist vor allem der strukturelle Aufbau: Jede Funktion ist eine eigene Entity.",
          ["Entwurf: Blockdiagramm + Automaten", "Implementierung: modularer VHDL-Aufbau", "Test: selbstprüfende Testbench + Board",
           "Ergebnis: 2 × ca. 20 min Präsentation, Bericht"]),
        S("Unser Funktionsumfang", 1.0,
          "Hier alle Situationen auf einen Blick. Normal zeigt das linke SSD die Stunden, das rechte die Minuten. Mit SW0 Minuten und Sekunden. SW1 stellt die Uhrzeit – die Uhr steht, LD5 leuchtet. SW2 zeigt und stellt die Weckzeit, LD6 leuchtet. "
          "Eine Taste im Normalbetrieb zeigt drei Sekunden die Temperatur mit Gradzeichen und C. Ist SW3 oben und die Weckzeit erreicht, piept der Piezo und alle vier LEDs blinken.",
          image="anzeige_modi.png", subtitle="Uhr | Sekunden | Stellen | Weckzeit | Temperatur | Klingeln"),
        S("Hardware", 1.0,
          "Das Board ist dasselbe wie bisher. Die beiden Pmod SSD aus Phase II bleiben an JA/JB und JC/JD. Neu sind die vier LEDs LD4 bis LD7 und ein passiver Piezo an JA Pin 1 mit Masse an Pin 5. "
          "Für die Temperatur brauchen wir keine Zusatzhardware: Der XADC ist ein im FPGA eingebauter Analog-Digital-Wandler mit Temperatursensor. Er misst allerdings die Chiptemperatur, nicht die Raumtemperatur.",
          ["Arty A7-35T, 100 MHz, SW0 … SW3, BTN0 … BTN3, RESET", "2 × Pmod SSD: JC/JD links, JA/JB rechts", "LD4 … LD7: Status und Wecksignal",
           "Passiver Piezo an JA1 (G13), GND JA5", "XADC im FPGA: Chiptemperatur, keine Zusatzhardware"]),
        S("Verdrahtung", 1.0,
          "Beide SSD stecken wie in Phase II in der unteren Reihe. Der Piezo kommt an die obere Reihe von JA: Pin 1 ist das Signal, Pin 5 Masse. JA hat bereits 200-Ohm-Schutzwiderstände. "
          "Falls das SSD-Modul die obere Reihe verdeckt, schließen wir den Piezo über Jumper-Kabel an.",
          image="verdrahtung.png", subtitle="SSD untere Reihe, Piezo JA1/JA5, LEDs auf dem Board"),
        S("Wiederholung: 7-Segment und Multiplex", 0.5,
          "Kurz zur Erinnerung aus Phase I: Je SSD leuchtet immer nur eine Ziffer, weil die Anoden gemeinsam sind. Der ssd_driver schaltet jede Millisekunde um, jede Ziffer wird mit 500 Hz angesteuert. "
          "Zwei solche Treiber laufen parallel. Das ist alles unverändert übernommen.",
          image="multiplex_timing.png", subtitle="1 ms je Ziffer, 500 Hz – zwei Treiber parallel (unverändert)"),
        S("Bedienkonzept: Schalter", 1.0,
          "Anders als in Phase I und II sind die Schalter nicht mehr one-hot. Jeder Schalter hat eine Funktion, und mehrere dürfen gleichzeitig oben sein. Konflikte löst eine Priorität: SW2 vor SW1 vor SW0. "
          "SW3 macht den Wecker scharf, unabhängig von den anderen. In der Tabelle sieht man alle 16 Stellungen – es gibt keine ungültige Stellung mehr.",
          image="schalter_tabelle.png", subtitle="Priorität SW2 > SW1 > SW0, SW3 unabhängig – alle 16 Stellungen gültig"),
        S("Status-LEDs", 0.5,
          "Die LEDs zeigen den Zustand: LD4 Wecker scharf, LD5 Uhrzeit stellen, LD6 Weckzeit stellen, LD7 wechselt mit jeder Sekunde. Beim Klingeln blinken alle vier im Takt des Piepens.",
          image="led_status.png", subtitle="LD4 scharf | LD5 Zeit stellen | LD6 Weckzeit | LD7 Sekunde"),
        S("Signalfluss", 0.5,
          "Der grobe Signalfluss: Takt und Reset, Schalter und Taster laufen durch die Eingangsstufe. Das Uhrwerk zählt die Zeit, der Wecker vergleicht sie mit der Weckzeit, der XADC liefert die Temperatur. "
          "Am Ende stehen Anzeige-MUX und zwei SSD, der Piezo und die LEDs. Es gibt nur eine Taktdomäne mit 100 MHz.",
          image="signalfluss.png", subtitle="Eingänge → Uhrwerk / Wecker / XADC → Anzeige, Piezo, LEDs"),
        S("Gesamtarchitektur – Blockschaltbild", 2.0,
          "Das Blockschaltbild ist der erste Punkt der Roadmap. Links die Eingangsstufe: Reset-Sync, Schalter-Sync und vier Mal Entprellung plus Auto-Repeat. Der Modus-Decoder bildet aus den Schaltern die Steuersignale. "
          "Das Tasten-Routing verteilt die Tastenpulse: beim Klingeln zum Beenden, bei SW2 an den Wecker, bei SW1 an das Uhrwerk, sonst an den Temperatur-Timer. "
          "In der Mitte die eigentlichen Module time_core, alarm_ctrl und temp_sensor – sie laufen immer. Rechts der Anzeige-MUX mit zwei Anzeigepfaden, unten buzzer und LED-Logik.",
          image="architektur.png", subtitle="Eingangsstufe → Routing → time_core / alarm_ctrl / temp_sensor → MUX, Piezo, LEDs"),
        S("Modulhierarchie und Wiederverwendung", 1.0,
          "Die Roadmap fordert einen modularen Aufbau. Neu sind sechs Entities: das Top-Level, time_core, alarm_ctrl, buzzer, btn_repeat und temp_sensor. "
          "Drei Module haben wir abwärtskompatibel erweitert: btn_debounce um den Pegelausgang, seg7_decoder um Grad und C, clock_pkg um die Umrechnung. tick_gen und ssd_driver sind unverändert – tick_gen allein steckt achtmal im Design.",
          image="hierarchie.png", subtitle="6 neue, 3 erweiterte, 2 unveränderte Module – tick_gen 8 ×"),
        S("Eingangsstufe: Reset, Schalter, Modus", 1.0,
          "Reset und Schalter-Synchronisation sind aus Phase II übernommen. Neu ist der Modus-Decoder: fünf nebenläufige Zuweisungen. set_time ist nur aktiv, wenn SW2 unten ist – so entsteht die Priorität. normal heißt: weder SW1 noch SW2.",
          ["Reset: asynchron an, synchron frei", "Schalter: 2-FF-Synchronisierer", "set_time = SW1 and not SW2", "normal = weder SW1 noch SW2"], code=c["sync"]),
        S("Auto-Repeat", 1.0,
          "Zum Stellen von 59 Minuten will niemand 59 Mal drücken. btn_repeat erzeugt deshalb Schritte: einen sofort beim Druck, nach einer halben Sekunde Halten einen weiteren und danach fünf pro Sekunde. "
          "Dafür braucht es den entprellten Pegel – deshalb der neue Ausgang level_o an btn_debounce. 59 Minuten sind so in etwa 12 Sekunden eingestellt.",
          image="autorepeat_timing.png", subtitle="sofort – nach 0,5 s – dann alle 0,2 s"),
        S("Tasten-Routing", 1.5,
          "Die vier Tasten haben je nach Situation eine andere Bedeutung. Höchste Priorität hat das Klingeln: Dann beendet jede Taste nur. Wichtig ist quit_lock – hält man die Taste nach dem Beenden fest, würde sonst der Auto-Repeat die Zeit verstellen. "
          "Ohne Klingeln gehen die Schritte bei SW2 an die Weckzeit, bei SW1 an die Uhrzeit. Im Normalbetrieb startet ein Druck die Temperaturanzeige.",
          image="tasten_routing.png", subtitle="Klingeln → beenden | SW2 → Weckzeit | SW1 → Uhrzeit | sonst → Temperatur"),
        S("Normalbetrieb: Datenpfad", 0.5,
          "Im Normalbetrieb ist rot der aktive Pfad: Sekundenteiler, Uhrwerk, Anzeige-MUX, links Stunden, rechts Minuten. LD7 wechselt jede Sekunde. Der Wecker vergleicht im Hintergrund.",
          image="modus_normal.png", subtitle="time_core → MUX → HH | MM"),
        S("Uhrwerk: Übertragskaskade", 1.5,
          "time_core speichert die Zeit binär in drei Registern. Jeder Sekundenpuls erhöht die Sekunden; bei 59 kommt 0 und der Übertrag in die Minuten, bei 59 Minuten in die Stunden, nach 23 wieder 0. "
          "Wichtig für den Wecker: min_o kommt zusammen mit dem neuen Minutenwert, also einen Takt nach dem Sekundenpuls. So vergleicht der Wecker immer die neue Uhrzeit.",
          image="uhr_kaskade.png", subtitle="s 59 → 00 ⇒ m + 1, m 59 → 00 ⇒ h + 1, h 23 → 00"),
        S("Tageswechsel 23:59:59 → 00:00:00", 0.5,
          "Der kritische Fall: Alle drei Stufen laufen gleichzeitig über. Die Testbench prüft genau diesen Übergang, indem sie die Uhr auf 23:59 stellt und eine Minute laufen lässt.",
          image="zeitbasis.png", subtitle="drei Überläufe in einer Taktflanke"),
        S("Uhrzeit stellen", 1.5,
          "Mit SW1 steht die Uhr, die Sekunden sind 00. Plus und minus laufen für Stunden und Minuten getrennt im Kreis – 59 plus 1 ergibt 00, die Stunde bleibt. So erreicht man jede Stelle direkt. "
          "Beim Zurückschalten beginnt der Sekundenteiler bei null: Die erste Sekunde ist voll lang. Man kann die Uhr also sekundengenau mit einer Referenz starten.",
          image="stellen.png", subtitle="Uhr steht, s = 00 – Stunden und Minuten im Kreis ohne Übertrag"),
        S("Uhrwerk im Code: Stellen", 1.0,
          "Der Stellzweig von time_core: Solange set_i aktiv ist, werden die Sekunden auf null gehalten, und jeder Stellpuls verändert Stunden oder Minuten im Kreis. "
          "Alle Grenzen werden vor der Rechnung geprüft, die Register verlassen nie ihren Bereich. Der Sekundenteiler wird über en angehalten und über clr gelöscht – das ist die volle erste Sekunde nach dem Stellen. "
          "Damit übergebe ich an Maxi.",
          ["set_i: Uhr steht, s = 0", "inc/dec im Kreis, ohne Übertrag", "Grenzprüfung vor Rechnung", "Teiler: en = 0, clr = 1"], code=c["set"]),
        S("Weckzeit stellen", 1.0,
          "Ab hier übernimmt Maxi. Mit SW2 zeigt das Display die Weckzeit, nach Reset 07:00. Gestellt wird mit denselben Tasten und derselben Logik wie die Uhrzeit. "
          "SW2 hat Vorrang vor SW1. Und anders als beim Uhrzeit-Stellen läuft die Uhr dabei weiter.",
          image="modus_weckzeit.png", subtitle="SW2: Weckzeit (Reset 07:00) – Vorrang vor SW1, Uhr läuft weiter"),
        S("Wecker-Automat", 2.0,
          "Der zweite Punkt der Roadmap sind die Automaten. Der Wecker-Automat hat drei Zustände. AUS: SW3 unten. BEREIT: SW3 oben, er wartet. KLINGELT: Piezo und LEDs aktiv. "
          "Ausgelöst wird beim Minutenwechsel, wenn die neue Uhrzeit der Weckzeit entspricht. Zurück nach BEREIT geht es per Taste oder nach 60 Sekunden; SW3 aus führt immer nach AUS. "
          "Warum beim Minutenwechsel? Nach dem Beenden ist die Uhrzeit noch eine Minute lang gleich der Weckzeit. Ein einfacher Vergleich würde sofort wieder klingeln. So brauchen wir keinen Extra-Zustand.",
          image="wecker_automat.png", subtitle="AUS – BEREIT – KLINGELT, Auslösung nur beim Minutenwechsel"),
        S("Ablauf beim Wecken", 1.5,
          "Hier der zeitliche Ablauf bei Weckzeit 07:00. Mit dem Sekundenpuls um 06:59:59 springt die Uhr auf 07:00:00 und meldet den Minutenwechsel. Einen Takt später ist der Automat in KLINGELT. "
          "Der Piezo piept sofort mit einem vollen Piep, die LEDs blinken im selben Takt. Ein Tastendruck beendet – die Zeit bleibt unverändert.",
          image="alarm_ablauf.png", subtitle="min_o → KLINGELT → Piepen + Blinken → Taste → BEREIT"),
        S("Wecker-Automat im Code", 1.0,
          "Im Code ist das eine case-Anweisung mit drei Zweigen. Die Reihenfolge der if-Abfragen bildet die Prioritäten ab: SW3 aus vor Taste vor Zeitablauf. "
          "Die 60 Sekunden zählt ein eigener tick_gen, der nur in KLINGELT läuft – unabhängig vom Uhrwerk, das beim Stellen ja steht.",
          ["Moore-Automat, 3 Zustände", "ringing = 1 nur in KLINGELT", "Priorität: SW3 aus > Taste > 60 s", "eigener 1-s-Takt für die 60 s"], code=c["fsm"]),
        S("Akustisch: Piezo", 1.0,
          "Der passive Piezo braucht ein Wechselsignal. Ein tick_gen erzeugt das 1-kHz-Rechteck, ein zweiter den 2-Hz-Piep-Takt. Das Produkt ergibt 250 Millisekunden Ton, 250 Millisekunden Pause. "
          "Beide Teiler werden beim Klingelbeginn gelöscht, damit der erste Piep sofort und in voller Länge kommt.",
          image="buzzer_signal.png", subtitle="buzz = tone (1 kHz) and beep (2 Hz)"),
        S("Optisch: LEDs beim Klingeln", 1.0,
          "Beim Klingeln ist der rote Pfad aktiv: Automat, buzzer, Piezo und LED-Logik. Alle vier LEDs blinken mit dem Piep-Takt – das Wecken ist also auch ohne Ton sichtbar. Die Anzeige zeigt weiter die Uhrzeit.",
          image="modus_alarm.png", subtitle="ringing → buzzer + LD4 … LD7 im 2-Hz-Takt"),
        S("Option Temperatur: XADC", 2.0,
          "Für die Option nutzen wir den XADC, einen 12-Bit-Wandler im FPGA mit Temperatursensor. Wir konfigurieren ihn über Generics auf Einzelkanal-Betrieb mit Kanal 0, dann wandelt er dauernd. "
          "Alle 250 ms lesen wir das Ergebnis, rechnen es in Grad um und zeigen es auf Tastendruck drei Sekunden lang an: links die Zahl, rechts Grad und C – dafür haben wir den Decoder um zwei Symbole erweitert. "
          "Achtung: Gemessen wird die Chiptemperatur, typisch 10 bis 20 Grad über Raumtemperatur.",
          image="temperatur.png", subtitle="XADC → DRP-Lesen → T = Code · 504 / 4096 − 273 → „42 °C“"),
        S("DRP-Leseautomat", 1.0,
          "Der dritte Automat liest den XADC über den DRP-Port. Im Ruhezustand wartet er auf den 250-ms-Puls, dann legt er einen Takt lang DEN an, wartet auf DRDY und übernimmt die Daten. "
          "In der Simulation ersetzt ein kleines Verhaltensmodell den XADC: Es antwortet nach drei Takten mit dem Code für 42 Grad.",
          image="drp_automat.png", subtitle="IDLE → READ (DEN) → WAIT (DRDY) → IDLE"),
        S("Anzeige-MUX und Priorität", 1.0,
          "Der Anzeige-MUX ist eine if-elsif-Kette, die genau die Priorität abbildet: Weckzeit, Uhrzeit stellen, Temperatur, Sekunden, sonst Stunden und Minuten. "
          "Für die Temperatur setzt er sym_r; dann bekommt das rechte SSD statt Ziffern die Codes für Grad und C.",
          ["1 SW2: Weckzeit", "2 SW1: Uhrzeit", "3 Temperatur 3 s", "4 SW0: MM | SS", "5 sonst HH | MM"], code=c["mux"]),
        S("Neue Symbole ° und C", 0.5,
          "Der seg7_decoder bekommt zwei neue Codes: 10 ist das Gradzeichen aus den Segmenten a, b, f und g, 11 ein C aus a, d, e und f. Die Ziffern 0 bis 9 bleiben unverändert.",
          image="segment_muster.png", subtitle="Code 10 = ° (a, b, f, g) | Code 11 = C (a, d, e, f)"),
        S("Pin-Constraints und Vivado", 1.0,
          "Die XDC-Datei hat jetzt 31 Ports: dazu kommen die vier LEDs und der Piezo-Ausgang. Der XADC braucht keine Pins. "
          "Das Tcl-Skript legt das Projekt reproduzierbar an. In der Synthese bindet Vivado die Komponente XADC an das echte Primitive, das Simulationsmodell liegt nur im Simulations-Fileset.",
          ["31 Ports, LVCMOS33, create_clock 10 ns", "led[0..3]: H5, J5, T9, T10", "buzzer_o: G13 (JA1)",
           "XADC intern – keine Pins", "scripts/create_project.tcl → vivado/"]),
        S("Testbench-Strategie", 1.0,
          "Die Testbench ist selbstprüfend und schaut nur auf die Ausgänge: beide SSD, die LEDs und den Piezo. Die Zeit ist skaliert, eine Sekunde sind 1000 Takte. "
          "Die Sekundenphase liest sie an LD7 ab – next_second wartet auf den Wechsel und dann eine halbe Sekunde. wait_ring wartet auf den ersten Piep, buzz_edges zählt Tonflanken.",
          ["Black-Box: SSD, LEDs, Piezo", "1 s = 1000 Takte", "Sekundenphase über LD7", "Piezo: Flanken zählen"], code=c["tb"]),
        S("Testablauf", 1.5,
          "Der Ablauf über rund 500 simulierte Sekunden: Umrechnung, Reset, Sekundentakt, Stellen, Tageswechsel, Auto-Repeat, dann viermal Wecken mit unterschiedlichem Ende: per Taste, nach 60 Sekunden, in SW2 mit gehaltener Taste und mit SW3 aus. "
          "Dazu nicht scharf, Temperatur und Reset. Alle 18 Anforderungen sind abgedeckt.",
          image="testablauf.png", subtitle="18 Anforderungen in ca. 500 simulierten Sekunden"),
        S("Simulationsergebnis", 1.0,
          f"GHDL 6.0.0 meldet PASS nach {SIM_TIME} simulierter Zeit, die Rechenzeit liegt bei etwa vier Sekunden. "
          "Als Gegenprobe haben wir im Automaten die Minutenwechsel-Bedingung entfernt – die Testbench meldet dann sofort, dass der Piezo nach dem Beenden weiterklingelt. "
          "Außerdem haben wir alle synthetisierbaren Quellen mit GHDL im VHDL-93-Modus analysiert und synthetisiert.",
          ["GHDL 6.0.0: PASS, keine Assertion-Fehler", "alle 18 Anforderungen P3-01 … P3-18", "inkl. 23:59:59 → 00:00:00, 4 Weckvorgänge",
           "Gegenprobe: Fehler im Automaten erkannt", "VHDL-93-Analyse + Synthese mit GHDL fehlerfrei"]),
        S("Boardtest und Live-Demo", 2.5,
          "Live-Demo am Board: Reset – 00:00, LD7 blinkt. SW0 zeigt Sekunden. SW1: Uhrzeit stellen, Auto-Repeat zeigen. SW2: Weckzeit auf eine Minute nach der aktuellen Zeit stellen. "
          "SW3 hoch – bei Sekunde 00 piept es und die LEDs blinken. Taste drücken – Ruhe. Dann im Normalbetrieb eine Taste: drei Sekunden Temperatur.",
          ["RESET → 00 | 00, LD7 blinkt", "SW0: Sekunden – SW1: Stellen, Auto-Repeat", "SW2: Weckzeit = jetzt + 1 min, SW3 hoch",
           "Wecken: Piepen + LEDs, Taste beendet", "Taste im Normalbetrieb → „tt °C“"]),
        S("Fazit und Ausblick", 1.0,
          "Zusammenfassung: Alle Punkte der Aufgabe sind umgesetzt, inklusive Option Temperatur. Der Entwurf ist mit Blockschaltbild und drei Automaten dokumentiert und modular implementiert, die Module aus Phase I und II wurden weiterverwendet. "
          "Offen sind Vivado-Timing und das Boardprotokoll. Ausblick: Schlummerfunktion als vierter Zustand, 12-Stunden-Anzeige, Raumtemperatur mit einem Pmod TMP3. Vielen Dank!",
          ["Aufgabe vollständig + Option Temperatur", "Blockschaltbild + 3 Automaten, modularer Aufbau", "6 neue, 3 erweiterte, 2 unveränderte Module",
           "Offen: Vivado-Timing, Boardprotokoll", "Ausblick: Snooze, 12 h, Pmod TMP3"]),
        S("Fragen?", 0.0,
          "Fragerunde. Mögliche Fragen: Warum Auslösung beim Minutenwechsel? Warum steht die Uhr beim Stellen? Warum kein Übertrag beim Stellen? Wie genau ist die Temperatur? "
          "Was passiert, wenn man während des Klingelns stellt? Warum binär statt BCD gespeichert? Wie wird das XADC-Primitive ohne UNISIM-Bibliothek eingebunden?",
          ["Vielen Dank!", "Marc & Maxi"], "anzeige_modi.png", layout="title"),
    ]


def add_text(slide, left, top, width, height, lines, size=24, color=INK, bold=False, font_name="Calibri", bullets=False, spacing=10):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    frame = box.text_frame
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = Inches(0.05)
    for index, line in enumerate(lines):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.text = ("•  " + line) if bullets else line
        paragraph.font.name = font_name
        paragraph.font.size = Pt(size)
        paragraph.font.bold = bold
        paragraph.font.color.rgb = RGBColor.from_string(color)
        paragraph.space_after = Pt(spacing)
    return box


def fit_picture(slide, name, left, top, max_w, max_h):
    with Image.open(IMG / name) as image:
        ratio = image.width / image.height
    width, height = max_w, max_w / ratio
    if height > max_h:
        height, width = max_h, max_h * ratio
    slide.shapes.add_picture(str(IMG / name), Inches(left + (max_w - width) / 2), Inches(top), Inches(width), Inches(height))


def code_size(code_lines):
    longest = max(map(len, code_lines))
    if len(code_lines) <= 22 and longest <= 72:
        return 13
    if len(code_lines) <= 27 and longest <= 88:
        return 11
    return 9.5


def make_pptx(path, data):
    presentation = Presentation()
    presentation.slide_width, presentation.slide_height = Inches(13.333), Inches(7.5)
    total = sum(item["minutes"] for item in data)
    assert math.isclose(total, 40), total
    for index, item in enumerate(data, 1):
        slide = presentation.slides.add_slide(presentation.slide_layouts[6])
        stripe = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.14), Inches(7.5))
        stripe.fill.solid()
        stripe.fill.fore_color.rgb = RGBColor.from_string(RED)
        stripe.line.fill.background()
        layout = item["layout"]
        if layout == "title":
            add_text(slide, 0.7, 0.9, 12, 1.2, [item["title"]], 40, RED, True)
            add_text(slide, 0.75, 2.05, 12, 1.6, item["bullets"], 24, INK, spacing=6)
            fit_picture(slide, item["image"], 0.7, 3.55, 12.0, 3.5)
        else:
            add_text(slide, 0.6, 0.22, 11.5, 0.4, ["DIGITALE SCHALTUNGSTECHNIK  |  PHASE III"], 12, TEAL, True)
            add_text(slide, 0.6, 0.5, 12.2, 0.8, [item["title"]], 32, INK, True)
            if layout == "image":
                if item["subtitle"]:
                    add_text(slide, 0.62, 1.2, 12.2, 0.4, [item["subtitle"]], 18, GRAY)
                fit_picture(slide, item["image"], 0.6, 1.7, 12.2, 5.25)
            elif layout == "split":
                add_text(slide, 0.6, 1.55, 4.3, 5.2, item["bullets"], 21, bullets=True)
                fit_picture(slide, item["image"], 5.0, 1.55, 8.0, 5.3)
            elif layout == "code":
                add_text(slide, 0.6, 1.55, 4.3, 5.2, item["bullets"], 21, bullets=True)
                code_lines = item["code"].splitlines()
                shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(5.0), Inches(1.45), Inches(7.95), Inches(5.5))
                shape.fill.solid()
                shape.fill.fore_color.rgb = RGBColor.from_string(LIGHT)
                shape.line.fill.background()
                add_text(slide, 5.15, 1.55, 7.7, 5.3, code_lines, code_size(code_lines), INK, font_name="Consolas", spacing=0)
            else:
                add_text(slide, 0.6, 1.6, 12.0, 5.2, item["bullets"], 26, bullets=True, spacing=14)
        add_text(slide, 0.6, 7.05, 10.8, 0.3, ["Arty A7-35T + 2 × Pmod SSD + Piezo  |  Marc & Maxi"], 10, GRAY)
        add_text(slide, 12.2, 7.0, 0.8, 0.35, [f"{index:02d}"], 14, RED, True)
        minutes = item["minutes"]
        speaker = "Marc" if index <= SPEAKER_SWITCH else "Maxi"
        timing = (f"Zeitbudget: {minutes:g} min (gesamt 40 min + Fragerunde) | Sprecher: {speaker}." if minutes
                  else "Fragerunde (außerhalb der 40 min) | Marc und Maxi.")
        slide.notes_slide.notes_text_frame.text = f"{timing}\n\n{item['notes']}"
    presentation.save(path)


def main():
    diagrams.generate_all(IMG)
    content = sections()
    make_docx(DOC / "bericht_phase_3.docx", content)
    make_markdown(DOC / "bericht_phase_3.md", content)
    data = slides()
    make_pptx(DOC / "praesentation_phase_3.pptx", data)
    marc = sum(s["minutes"] for s in data[:SPEAKER_SWITCH])
    print(f"{len(content)} Kapitel, {len(list(IMG.glob('*.png')))} Grafiken, {len(data)} Folien "
          f"({sum(s['minutes'] for s in data):g} min, Marc {marc:g} / Maxi {40 - marc:g}) erzeugt")


if __name__ == "__main__":
    main()
