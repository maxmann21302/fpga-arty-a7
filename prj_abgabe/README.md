# Abgabe: 7-Segment-Anzeige, Sekundenzaehler und Wecker

Zielhardware: **Digilent Arty A7-35T**, FPGA `xc7a35ticsg324-1L`,
100-MHz-Systemtakt und externes Digilent Pmod SSD.
Jede Phase ist ein eigenstaendiger Projektordner.
Das bestehende Projekt `prj_final` wurde nicht veraendert.

## Phase 1: Anzeige mit Betriebsarten

[phase_1](phase_1) setzt die Aufgaben aus image3/image4 um. Die Schalter
SW0 ... SW3 waehlen die Betriebsart (genau ein Schalter oben):

| Schalter | Anzeige | Taster |
| --- | --- | --- |
| SW0 | Zaehler 0 ... 99, Start 0 | BTN0 +1, BTN1 -1, BTN2 +10, BTN3 -10; nie < 0, > 99 -> 0 |
| SW1 | 91 (Matrikelnummer Mark) | - |
| SW2 | 93 (Matrikelnummer Maxi) | - |
| SW3 | Binaereingabe 0 ... 15 (dezimal angezeigt) | BTNi invertiert Bit i |
| keiner / mehrere | dunkel | - |

- Taster sind entprellt (10 ms); ein Druck ist genau ein Schritt, Halten wiederholt nicht.
- Zaehler und Binaerwert bleiben beim Moduswechsel erhalten; **ck_rst** setzt beide auf 0.

Unterlagen (erzeugt mit `python phase_1/scripts/create_docs.py`):

- [Bericht als PDF, 25 Seiten](phase_1/doc/bericht_phase_1.pdf)
- [Bearbeitbarer Bericht als DOCX](phase_1/doc/bericht_phase_1.docx)
- [Bericht als Markdown](phase_1/doc/bericht_phase_1.md)
- [PowerPoint: 32 Folien mit Sprechernotizen, ca. 40 Minuten](phase_1/doc/praesentation_phase_1.pptx)
- Blockschaltbilder je Betriebsart, Segment-/Multiplex-/Entprell-Grafiken: [phase_1/doc/img](phase_1/doc/img)

## Phase 2: Sekundenzaehler, 4-stelliger Zaehler und Stoppuhr

[phase_2](phase_2) setzt die Aufgabe aus image5 um (Zaehler im Sekundentakt
0 ... 99, Reset per Taster) und erweitert sie mit einem **zweiten Pmod SSD an JC/JD**:

| Schalter | SSD links (JC/JD) | SSD rechts (JA/JB) | Taster |
| --- | --- | --- | --- |
| SW0 | dunkel | Sekunden 00 ... 99 (Pflicht), 99 -> 00 | - |
| SW1 | Tausender/Hunderter | Zehner/Einer: Sekunden 0000 ... 9999 | - |
| SW2 | Stoppuhr Sekunden 00 ... 99 | Hundertstel 00 ... 99 | BTN0 Start, BTN1 Stopp, BTN2 Nullen (nur im Stopp) |
| keiner / mehrere / SW3 | dunkel | dunkel | - |

- Alle Zaehler und eine laufende Stoppuhr laufen beim Moduswechsel im Hintergrund weiter.
- 99.99 -> 00.00, die Stoppuhr laeuft weiter. Fuehrende Nullen werden angezeigt.
- **ck_rst** setzt alles zurueck und haelt die Stoppuhr an.

Unterlagen (erzeugt mit `python phase_2/scripts/create_docs.py`):

- [Bericht als PDF, 25 Seiten](phase_2/doc/bericht_phase_2.pdf)
- [Bearbeitbarer Bericht als DOCX](phase_2/doc/bericht_phase_2.docx)
- [Bericht als Markdown](phase_2/doc/bericht_phase_2.md)
- [PowerPoint: 35 Folien mit Sprechernotizen, ca. 40 Minuten](phase_2/doc/praesentation_phase_2.pptx)
- Blockschaltbilder je Betriebsart, Zeitbasis, Kaskade, Stoppuhr, Verdrahtung: [phase_2/doc/img](phase_2/doc/img)

## Phase 3: Digitale Uhr mit Wecker

[phase_3](phase_3) setzt die Aufgabe aus Folie 208/209 um (Uhr, Wecker,
Signal optisch + akustisch, Option Temperatur) und baut auf den Modulen aus
Phase 1/2 auf. Struktureller Aufbau: `phase3_top` mit `time_core` (Uhrwerk),
`alarm_ctrl` (Weckzeit + Automat AUS/BEREIT/KLINGELT), `buzzer`, `btn_repeat`
und `temp_sensor` (XADC-Chiptemperatur).

| Situation | SSD links (JC/JD) | SSD rechts (JA/JB) | Taster |
| --- | --- | --- | --- |
| normal | Stunden | Minuten | Taste -> 3 s Temperatur |
| SW0 | Minuten | Sekunden | Taste -> 3 s Temperatur |
| SW1: Uhrzeit stellen (Uhr steht, s = 00) | Stunden | Minuten | BTN0 Std+, BTN1 Std-, BTN2 Min+, BTN3 Min- |
| SW2: Weckzeit stellen (Vorrang vor SW1) | Weck-Std | Weck-Min | wie SW1 |
| Temperatur (3 s) | Grad | ° C | - |
| Klingeln (SW3 = 1) | je nach Schaltern | je nach Schaltern | jede Taste beendet |

- Stellen ohne Uebertrag, Halten = Auto-Repeat (0,5 s, dann 5/s).
- Wecken beim Minutenwechsel auf die Weckzeit (Reset: 07:00), nur bei SW3 = 1:
  Piezo 1 kHz im 2-Hz-Takt, LD4 ... LD7 blinken. Ende per Taste, SW3 = 0 oder nach 60 s.
- LED-Status: LD4 scharf, LD5 Uhrzeit stellen, LD6 Weckzeit stellen, LD7 Sekundenpuls.
- Die fruehere Kopie von prj_final liegt unveraendert in [phase_3/alt](phase_3/alt).

Unterlagen (erzeugt mit `python phase_3/scripts/create_docs.py`):

- [Bericht als PDF, 28 Seiten](phase_3/doc/bericht_phase_3.pdf)
- [Bearbeitbarer Bericht als DOCX](phase_3/doc/bericht_phase_3.docx)
- [Bericht als Markdown](phase_3/doc/bericht_phase_3.md)
- [PowerPoint: 38 Folien mit Sprechernotizen, 40 Minuten (Marc 20 / Maxi 20)](phase_3/doc/praesentation_phase_3.pptx)
- Blockschaltbild, Datenpfade je Situation, Automaten, Zeitverlaeufe, Verdrahtung: [phase_3/doc/img](phase_3/doc/img)

## Verdrahtung

Phase 1 braucht ein Pmod SSD, Phase 2 und 3 zwei. Wie im Weckerprojekt werden die
Pmod-Ports **jeweils in der unteren Reihe, Pins 7 bis 10**, verwendet: JA/JB fuer
das rechte SSD, JC/JD fuer das linke SSD (Phase 2 und 3). Nicht mit
den oberen Pins 1 bis 4 verwechseln. Versorgung ausschalten, bevor umgesteckt wird;
3,3-V-Versorgung und gemeinsame Masse entsprechend Pmod-Dokumentation anschliessen.
Phase 3 zusaetzlich: passiver Piezo an **JA1 (G13)** gegen **JA5 (GND)**, optional
ca. 100 Ohm in Reihe (ggf. per Jumper-Kabel, falls das SSD die obere Reihe verdeckt);
LEDs LD4 ... LD7 (H5, J5, T9, T10) auf dem Board.

| Signal | FPGA-Pin | Verbindung |
| --- | --- | --- |
| CLK100MHZ | E3 | Board-Oszillator |
| ck_rst | C2 | Reset, aktiv Low |
| sw[0..3] | A8, C11, C10, A10 | SW0 ... SW3 |
| btn[0..3] | D9, C9, B9, B8 | BTN0 ... BTN3 |
| seg_r[0], Segment a | D13 | JA7 -> SSD AA |
| seg_r[1], Segment b | B18 | JA8 -> SSD AB |
| seg_r[2], Segment c | A18 | JA9 -> SSD AC |
| seg_r[3], Segment d | K16 | JA10 -> SSD AD |
| seg_r[4], Segment e | J17 | JB7 -> SSD AE |
| seg_r[5], Segment f | J18 | JB8 -> SSD AF |
| seg_r[6], Segment g | K15 | JB9 -> SSD AG |
| dsel_r | J15 | JB10 -> SSD C |
| seg_l[0..3], Segment a..d (Phase 2) | U14, V14, T13, U13 | JC7 ... JC10 -> SSD links AA ... AD |
| seg_l[4..6], Segment e..g (Phase 2) | E2, D2, H2 | JD7 ... JD9 -> SSD links AE ... AG |
| dsel_l (Phase 2) | G2 | JD10 -> SSD links C |

Segmente sind aktiv High, Bitreihenfolge `gfedcba`.
Die Zuordnung `dsel_r=0` fuer die rechte Stelle entspricht dem vorhandenen
Wecker-Anzeigetreiber und ist beim Boardtest zu kontrollieren.

## Vivado-Projekt erstellen

Im gewuenschten Phasenordner, zum Beispiel `phase_1`:

```powershell
vivado -mode gui -source scripts/create_project.tcl
```

Alternativ aus diesem Ordner im Vivado-Tcl-Terminal:

```tcl
source scripts/create_project.tcl
```

Das Projekt entsteht jeweils unter `vivado/`. Alle Phasen nutzen VHDL-2008.
Top-Level: `phase1_top` / `phase2_top` / `phase3_top`, Simulation:
`tb_phase1_top` / `tb_phase2_top` / `tb_phase3_top`. Danach Behavioral
Simulation, Synthesis, Implementation, Timing/DRC und Generate Bitstream
ausfuehren. In Phase 3 ersetzt `sim/xadc_model.vhd` das XADC-Primitive nur in
der Simulation; die Synthese bindet das echte Primitive.

## Automatisierte Simulation

Voraussetzung: GHDL mit VHDL-2008-Unterstuetzung. Aus dem jeweiligen Phasenordner:

```powershell
./scripts/run_sim.ps1 -Ghdl ghdl
```

Liegt GHDL nicht im PATH, bei `-Ghdl` den vollstaendigen Pfad zu `ghdl.exe`
angeben. Das Skript legt die Arbeitsbibliothek (und in Phase 1 die Wellenform)
unter `sim/build/` ab. In Phase 2 wird die Wellenform nur mit `-Wave` erzeugt,
weil 10.000 simulierte Sekunden mehrere 100 MB ergeben (Laufzeit ca. 40 s).
Phase 3 simuliert ca. 500 beschleunigte Sekunden in ca. 4 s (Wellenform ebenfalls nur mit `-Wave`).
Die selbstpruefenden Testbenches stoppen bei einer falschen Ausgabe mit Fehler.
Die verkleinerten Simulationsparameter beschleunigen den Test; sie sind keine
realen Sekunden- oder Entprellmessungen.

Tatsaechlich ausgefuehrte Tests mit **GHDL 6.0.0**:

| Phase | Ergebnis | Abdeckung |
| --- | --- | --- |
| 1 | PASS bei 69.050 ns | SW0: Start 0, +-1, +-10, Grenze 0, 99 -> 0, 95 + 10 -> 0; SW1 91; SW2 93; SW3 alle 0..15; ungueltige Schalter dunkel; Prellen, Halten, Reset, Werterhalt |
| 2 | PASS bei 101.151.070 ns | SW0 Sekunde 1..102 inkl. 99 -> 00, links dunkel; SW1 4-stellig inkl. 9999 -> 0000; Stoppuhr Start/Stopp/Halten/Nullen (im Lauf ignoriert), Hintergrundbetrieb, 99.99 -> 00.00; Taster ausserhalb SW2 wirkungslos; ungueltige Schalter dunkel; Reset |
| 3 | PASS bei 4.974.290 ns | Reset 00:00 / Weckzeit 07:00; Sekundentakt, 59 -> 00, 23:59:59 -> 00:00:00; Stellen (Halt, s = 00, ohne Uebertrag, volle 1. Sekunde), Auto-Repeat; SW2-Vorrang, Uhr laeuft; Wecken 07:00:00 mit Ton, 2-Hz-Piep, LEDs; Ende per Taste (gehaltene Taste verstellt nicht), nach 60 s, SW3 aus; nicht scharf; Temperatur 42 °C fuer 3 s; XADC-Umrechnung; Reset |

Protokolle: [Phase 1](phase_1/sim/testergebnis.txt),
[Phase 2](phase_2/sim/testergebnis.txt), [Phase 3](phase_3/sim/testergebnis.txt).
Phase 3 zusaetzlich: alle RTL-Quellen mit GHDL `--std=93c` analysiert und
synthetisiert; Gegenprobe (Wecker ohne Minutenwechsel-Bedingung) wird von der
Testbench erkannt.

## Dokumente bearbeiten und neu erzeugen

Die Berichte enthalten Theorie, Blockschaltbilder fuer Phase I ... III,
Pinbelegung, Implementierung, Testmethodik, beobachtete Ergebnisse,
Board-Prueflisten und Quellen. Die vollstaendigen VHDL-Dateien und
Testbenches sind als separate, direkt kompilierbare Abgabedateien enthalten.

Phase 1: 32 Folien, Phase 2: 35 Folien, Phase 3: 38 Folien, jeweils 40 Minuten
mit Sprechernotizen (Fragerunde zusaetzlich).

```powershell
python -m pip install -r scripts/requirements.txt
python phase_1/scripts/create_docs.py   # Phase 1
python phase_2/scripts/create_docs.py   # Phase 2
python phase_3/scripts/create_docs.py   # Phase 3
```

Die Generatoren aktualisieren DOCX, Markdown, PPTX und PNG-Grafiken.
PDFs anschliessend aus den aktualisierten DOCX-Dateien mit Word exportieren
(Phase 1: 25 Seiten, Phase 2: 25 Seiten, Phase 3: 28 Seiten).

## Vor der endgueltigen Abgabe

- Autor und Gruppe in Berichten und Praesentationen ergaenzen.
- Vivado-Synthese, Implementation, DRC und Timinganalyse durchfuehren.
- Den realen Boardtest anhand der Prueflisten durchfuehren und protokollieren.
- Gemessene Ressourcen-, Timing- und Boarddaten ergaenzen.

**Offener Nachweis:** Auf diesem Rechner war Vivado nicht verfuegbar.
Es wurde kein physischer Boardtest durchgefuehrt. Die Dokumente trennen
die bestandene RTL-Simulation ausdruecklich von diesen offenen Schritten.
