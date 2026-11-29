# Phase III – Digitale Uhr mit Wecker

Laborbericht Digitale Schaltungstechnik | Gruppe: Marc (Endziffern Matrikelnummer 91) und Maxi (93)

Status: RTL-Simulation (GHDL 6.0.0) bestanden; Vivado-Build und physischer Boardtest offen.

![Gesamtblockschaltbild](img/architektur.png)

## 01 Einleitung, Ziel und Anforderungen

Phase III schließt das Labor „7-Segment-Anzeige“ ab. Laut Aufgabenstellung (Folie 208) ist eine digitale Uhr mit Wecker zu bauen. Die Uhr gibt Stunden und Minuten auf 7-Segment-Anzeigen aus, ein Schalter schaltet auf die Sekunden um, Stunden und Minuten werden mit Tastern +/− gestellt. Der Wecker besitzt eine eigene, ebenfalls mit +/− einstellbare Weckzeit und meldet das Wecken optisch über LEDs und akustisch. Als Option ist eine Temperaturanzeige vorgesehen. Die Roadmap (Folie 209) gliedert die Arbeit in Entwurf (Blockdiagramm, Automaten), Implementierung (modularer VHDL-Aufbau), Test (Testbench und FPGA-Board) und Ergebnis (Präsentation, Abgabe).

Unsere Umsetzung baut direkt auf Phase I und II auf: Zwei Pmod SSD an JA/JB und JC/JD bilden eine vierstellige Anzeige, die generischen Module tick_gen, ssd_driver, seg7_decoder, btn_debounce und das Package clock_pkg werden weiterverwendet. Anders als in Phase I/II, wo die Logik im Top-Level stand, ist Phase III entsprechend der Roadmap strukturell aufgebaut: Uhrwerk (time_core), Weckzeit mit Wecker-Automat (alarm_ctrl), Tonerzeugung (buzzer), Auto-Repeat (btn_repeat) und Temperaturmessung über den XADC des FPGAs (temp_sensor) sind eigene Entities, phase3_top verbindet sie. Die Option Temperatur ist umgesetzt.

Der Bericht beschreibt den implementierten Stand exakt. Die RTL-Simulation mit GHDL 6.0.0 ist bestanden; alle synthetisierbaren Quellen wurden zusätzlich mit GHDL im Modus VHDL-93 analysiert und synthetisiert. Vivado-Build mit Timing-Analyse und der Boardtest sind offen und als Prüfliste in Kapitel 15 aufgeführt.

| ID | Anforderung | Umsetzung | Nachweis |
| --- | --- | --- | --- |
| P3-01 | Start nach Reset: 00:00:00 | time_core: rst | TB „reset HH\|MM“ |
| P3-02 | Weckzeit nach Reset: 07:00 | alarm_ctrl: rst | TB „reset alarm time“ |
| P3-03 | Ausgabe HH \| MM, SW0: MM \| SS | Anzeige-MUX | TB: Sekunde 1 … 61 |
| P3-04 | Sekundentakt, 59 → 00 mit Übertrag | tick_gen 1 s, Kaskade | TB „SW0 second 60“ |
| P3-05 | 24 h: 23:59:59 → 00:00:00 | Kaskade Stunden | TB „24 h wrap“ |
| P3-06 | SW1: Uhrzeit stellen ±, Uhr steht | set_i, Überlauf ohne Übertrag | TB: 7 Tastendrücke |
| P3-07 | Nach dem Stellen: s = 00, volle 1. Sekunde | clr am Sekundenteiler | TB „first second“ |
| P3-08 | Halten = Auto-Repeat | btn_repeat 0,5 s / 0,2 s | TB: 5 Schritte / 1 Schritt |
| P3-09 | SW2: Weckzeit ±, Vorrang, Uhr läuft | set_alarm, Tasten-Routing | TB „SW2 priority“ |
| P3-10 | Wecken zur Weckzeit, nur bei SW3 = 1 | Automat BEREIT → KLINGELT | TB: 07:00:00, 07:05 |
| P3-11 | Signal akustisch | buzzer: 1 kHz im 2-Hz-Takt | TB: Tonflanken, Pause |
| P3-12 | Signal optisch (LEDs) | LD4 … LD7 im Piep-Takt | TB: led = 1111 / 0000 |
| P3-13 | Beenden per Taste, ohne Verstellen | quit, quit_lock | TB „quit“, „held“ |
| P3-14 | Auto-Aus nach 60 s, SW3 = 0 beendet | ring_cnt, armed_i | TB „auto-off“, „SW3 off“ |
| P3-15 | Option: Temperatur (3 s per Taste) | temp_sensor, Symbole ° C | TB „temperature 42 C“ |
| P3-16 | Umrechnung XADC-Code → °C | xadc_to_celsius | TB: 4 Codes |
| P3-17 | Status-LEDs | led_status | TB: je Schalter |
| P3-18 | Reset per Taster | rst → alle Register | TB „reset during operation“ |

## 02 Hardware: Arty A7-35T, zwei Pmod SSD, Piezo und LEDs

Zielplattform ist wie in Phase I und II das Arty A7-35T mit dem FPGA xc7a35ticsg324-1L und einem 100-MHz-Oszillator an Pin E3. Verwendet werden die Schiebeschalter SW0 … SW3, die Taster BTN0 … BTN3 (gedrückt = 1), der rote RESET-Taster ck_rst (gedrückt = 0) und neu die vier grünen LEDs LD4 … LD7. Alle Signale nutzen LVCMOS33.

Die Anzeige besteht unverändert aus zwei Digilent Pmod SSD: Das linke Modul an JC/JD zeigt Stunden (bzw. Minuten), das rechte an JA/JB Minuten (bzw. Sekunden). Beide stecken in der UNTEREN Reihe (Pins 7 … 12); J1 an JA bzw. JC, J2 an JB bzw. JD.

Für die akustische Ausgabe wird ein passiver Piezo-Schallwandler zwischen JA1 (FPGA-Pin G13, obere Reihe) und JA5 (GND) angeschlossen. Ein passiver Piezo braucht eine Wechselspannung; das FPGA erzeugt dafür ein 1-kHz-Rechteck. JA ist ein „Standard“-Pmod mit 200-Ω-Schutzwiderständen; ein zusätzlicher Vorwiderstand von ca. 100 Ω ist optional. Verdeckt das Pmod SSD die obere Reihe von JA, wird der Piezo über Jumper-Kabel angeschlossen.

Für die Option Temperatur ist keine zusätzliche Hardware nötig: Der XADC ist ein im FPGA integrierter 12-Bit-Analog-Digital-Wandler mit eingebautem Temperatursensor. Gemessen wird damit die Chiptemperatur, die im Betrieb typisch 10 … 20 K über der Raumtemperatur liegt.

![Verdrahtung: zwei Pmod SSD (untere Reihe), Piezo an JA1/JA5, LEDs LD4 … LD7](img/verdrahtung.png)

*Abbildung 1: Verdrahtung: zwei Pmod SSD (untere Reihe), Piezo an JA1/JA5, LEDs LD4 … LD7*

| Port | FPGA-Pin | Verbindung | Bedeutung |
| --- | --- | --- | --- |
| CLK100MHZ | E3 | Board-Oszillator | 100 MHz, Periode 10 ns |
| ck_rst | C2 | RESET-Taster (rot) | aktiv Low: 00:00:00, Weckzeit 07:00 |
| sw[0] | A8 | SW0 | Sekundenanzeige MM \| SS |
| sw[1] | C11 | SW1 | Uhrzeit stellen |
| sw[2] | C10 | SW2 | Weckzeit stellen (Vorrang vor SW1) |
| sw[3] | A10 | SW3 | Wecker scharf |
| btn[0] | D9 | BTN0 | Stunde + |
| btn[1] | C9 | BTN1 | Stunde − |
| btn[2] | B9 | BTN2 | Minute + |
| btn[3] | B8 | BTN3 | Minute − |
| led[0 … 3] | H5, J5, T9, T10 | LD4 … LD7 | Status, Blinken beim Klingeln |
| buzzer_o | G13 | JA1 → Piezo, Masse an JA5 | 1 kHz im 2-Hz-Takt |
| seg_r[0 … 3] | D13, B18, A18, K16 | JA7 … JA10 → SSD rechts AA … AD | Segmente a … d |
| seg_r[4 … 6] | J17, J18, K15 | JB7 … JB9 → SSD rechts AE … AG | Segmente e … g |
| dsel_r | J15 | JB10 → SSD rechts C | Ziffernauswahl rechts |
| seg_l[0 … 3] | U14, V14, T13, U13 | JC7 … JC10 → SSD links AA … AD | Segmente a … d |
| seg_l[4 … 6] | E2, D2, H2 | JD7 … JD9 → SSD links AE … AG | Segmente e … g |
| dsel_l | G2 | JD10 → SSD links C | Ziffernauswahl links |

## 03 Theorie: 7-Segment-Anzeige, Piezo und XADC

Die Grundlagen der 7-Segment-Ansteuerung wurden in den Berichten zu Phase I und II behandelt und gelten unverändert. Dieses Kapitel fasst sie zusammen und ergänzt die Theorie der beiden neuen Ausgaben bzw. Eingaben: Piezo und XADC.

### 3.1 Segmente und gemeinsame Kathode

Eine Ziffer besteht aus sieben LED-Segmenten a … g. Im VHDL-Vektor seg(6 downto 0) steht Bit 6 für g und Bit 0 für a („gfedcba“); logisch 1 schaltet ein Segment ein (aktiv High). Innerhalb eines Pmod SSD sind die Anoden gleichnamiger Segmente beider Ziffern verbunden, der Pin C wählt die leitende Kathode. Je SSD leuchtet daher immer nur eine Ziffer.

![Segmentbezeichnung und Zuordnung Bit → Pmod-Pin → FPGA-Pin für beide SSD](img/segment_aufbau.png)

*Abbildung 2: Segmentbezeichnung und Zuordnung Bit → Pmod-Pin → FPGA-Pin für beide SSD*

### 3.2 Zeitmultiplex

Jeder ssd_driver schaltet mit einem tick_gen (DIV = CLK_HZ / (2 · REFRESH_HZ) = 100.000) jede Millisekunde zwischen Einer- und Zehnerstelle um. Jede Ziffer wird mit 500 Hz angesteuert – weit über der Flimmergrenze. Zwei unabhängige Treiber bedienen die beiden SSD.

![Zeitmultiplex eines SSD am Beispiel 42](img/multiplex_timing.png)

*Abbildung 3: Zeitmultiplex eines SSD am Beispiel 42*

### 3.3 Neue Symbole ° und C

Für die Temperaturanzeige wird der seg7_decoder um zwei Codes oberhalb von 9 erweitert: Code 10 erzeugt das Gradzeichen (Segmente a, b, f, g), Code 11 ein C (a, d, e, f). Die Codes 12 … 15 liefern wie bisher den Mittelstrich. Im Package stehen dafür die Konstanten SYM_DEG und SYM_C.

![Segmentmuster der Ziffern 0 … 9 und der neuen Symbole ° und C](img/segment_muster.png)

*Abbildung 4: Segmentmuster der Ziffern 0 … 9 und der neuen Symbole ° und C*

### 3.4 Passiver Piezo

Ein Piezo-Schallwandler enthält eine Keramikscheibe, die sich beim Anlegen einer Spannung verformt. Eine Rechteckspannung lässt sie im Takt schwingen und erzeugt einen Ton dieser Frequenz. Ein passiver Piezo hat keinen eigenen Oszillator – Tonhöhe und Rhythmus bestimmt allein das FPGA. 1 kHz liegt im gut hörbaren Bereich und ist mit einem tick_gen exakt aus 100 MHz ableitbar (Halbperiode 50.000 Takte). Das Ein- und Ausschalten im 2-Hz-Takt ergibt das typische Wecker-Piepen.

### 3.5 XADC-Temperatursensor

Der XADC der 7-Series-FPGAs (UG480) wandelt unter anderem den internen Temperatursensor (Kanal 0). Das Ergebnis steht als 12-Bit-Code in den Bits 15 … 4 des Statusregisters 0x00. Die Temperatur ergibt sich zu T = Code · 503,975 / 4096 − 273,15 °C. Gelesen wird über den Dynamic Reconfiguration Port (DRP): Die Logik legt die Adresse an DADDR, setzt DEN für einen Takt und erhält einige Takte später DRDY = 1 zusammen mit den Daten an DO.

## 04 Bedienkonzept

In Phase I und II wählten die Schalter one-hot eine Betriebsart. Bei der Uhr hat jeder Schalter dagegen eine eigene Funktion; mehrere Schalter dürfen gleichzeitig oben sein. Konflikte löst eine feste Priorität: Weckzeit stellen (SW2) vor Uhrzeit stellen (SW1) vor Sekundenanzeige (SW0). SW3 schaltet den Wecker unabhängig davon scharf.

| Situation | SSD links | SSD rechts | Taster |
| --- | --- | --- | --- |
| Normalbetrieb (keine Schalter) | Stunden | Minuten | Taste → 3 s Temperatur |
| SW0: Sekunden | Minuten | Sekunden | Taste → 3 s Temperatur |
| SW1: Uhrzeit stellen | Stunden | Minuten | BTN0/1 Stunde ±, BTN2/3 Minute ± |
| SW2: Weckzeit stellen | Weck-Stunde | Weck-Minute | wie SW1, wirkt auf die Weckzeit |
| Temperatur (3 s) | Grad (00 … 99) | ° C | – |
| Klingeln (SW3 = 1) | je nach Schaltern | je nach Schaltern | jede Taste beendet |

![Anzeige beider SSD und LEDs je Situation](img/anzeige_modi.png)

*Abbildung 5: Anzeige beider SSD und LEDs je Situation*

![Alle 16 Schalterstellungen mit Anzeige und Tastenwirkung](img/schalter_tabelle.png)

*Abbildung 6: Alle 16 Schalterstellungen mit Anzeige und Tastenwirkung*

Entwurfsentscheidungen, die über die Aufgabenstellung hinausgehen und deshalb explizit festgelegt wurden:

- Reset über den roten RESET-Taster: Uhr 00:00:00, Weckzeit 07:00, Wecker-Automat AUS (bei SW3 = 1 im nächsten Takt BEREIT).
- Stellen ohne Übertrag: Minute 59 → 00 ändert die Stunde nicht, Stunde 23 → 00 und 00 → 23 laufen im Kreis. So ist jede Stelle unabhängig einstellbar – wie bei handelsüblichen Digitaluhren.
- Während SW1 steht die Uhr, die Sekunden sind 00. Nach dem Zurückschalten beginnt eine volle erste Sekunde – die Uhr lässt sich sekundengenau mit einer Referenz synchronisieren.
- Auto-Repeat: Gehaltene Taste wiederholt nach 0,5 s fünfmal pro Sekunde; 59 Minuten sind in ca. 12 s eingestellt.
- Das Wecken löst beim Minutenwechsel auf die Weckzeit aus (hh:mm:00). Stellt man die Uhrzeit auf die Weckzeit, klingelt es nicht.
- Beenden: jede Taste, SW3 = 0 oder automatisch nach 60 s. Die beendende Taste verstellt nichts – auch nicht, wenn sie gehalten wird.
- Temperatur nur im Normalbetrieb (SW1 = SW2 = 0) und nicht beim Klingeln; Anzeige 3 s, danach wieder die Uhrzeit.
- Führende Nullen werden angezeigt (07 | 05).

## 05 Gesamtarchitektur

Das Design besitzt genau eine Taktdomäne: Alle Register werden mit CLK100MHZ getaktet. Langsame Vorgänge – Sekunde, Multiplex, Entprellung, Auto-Repeat, Ton, Piep-Takt, XADC-Abfrage – entstehen ausschließlich über Zähler und 1-Takt-Freigabepulse. Es gibt keinen abgeleiteten Takt, damit keine Taktdomänenübergänge und eine einfache Timing-Analyse.

![Signalfluss Phase III](img/signalfluss.png)

*Abbildung 7: Signalfluss Phase III*

Der Datenfluss: Reset und Schalter werden synchronisiert, die vier Taster entprellt und um Auto-Repeat ergänzt. Der Modus-Decoder bildet aus den Schaltern set_time, set_alarm, show_sec, armed und normal. Das Tasten-Routing verteilt die Tastenpulse je nach Situation an time_core, alarm_ctrl, den Temperatur-Timer oder nutzt sie zum Beenden. time_core zählt HH:MM:SS, alarm_ctrl vergleicht beim Minutenwechsel mit der Weckzeit, temp_sensor liest zyklisch den XADC – alle Blöcke laufen immer. Der Anzeige-MUX wählt nach Priorität, was die beiden SSD zeigen; buzzer und LED-Logik melden das Klingeln.

![Gesamtblockschaltbild von phase3_top](img/architektur.png)

*Abbildung 8: Gesamtblockschaltbild von phase3_top*

![Modulhierarchie: neue, erweiterte und unverändert übernommene Module](img/hierarchie.png)

*Abbildung 9: Modulhierarchie: neue, erweiterte und unverändert übernommene Module*

| Signal | Typ / Bereich | Bedeutung |
| --- | --- | --- |
| rst | std_logic | synchron freigegebener Reset |
| sw_sync | std_logic_vector(3 downto 0) | synchronisierte Schalter |
| press / level / step | std_logic_vector(3 downto 0) | Druckpuls / entprellter Pegel / Schritt mit Auto-Repeat |
| show_sec, set_time, set_alarm, armed, normal | std_logic | Modus-Decoder (SW2 vor SW1) |
| t_step, a_step | std_logic_vector(3 downto 0) | Stellpulse an time_core bzw. alarm_ctrl |
| quit_lock | std_logic | sperrt das Stellen bis zum Loslassen der beendenden Taste |
| temp_req, temp_show | std_logic | Temperatur anfordern / anzeigen (3 s) |
| hh, mm, ss | natural 0 … 23 / 0 … 59 | Uhrzeit |
| sec_evt, min_evt | std_logic | Puls mit dem neuen Sekunden- bzw. Minutenwert |
| al_h, al_m | natural 0 … 23 / 0 … 59 | Weckzeit |
| ringing | std_logic | Wecker-Automat im Zustand KLINGELT |
| buzz, beep | std_logic | Piezo-Signal / Piep-Takt für die LEDs |
| temp_c | natural 0 … 99 | Chiptemperatur in °C |
| val_l, val_r, sym_r | natural 0 … 99, std_logic | Anzeigewerte, rechts Symbole ° C |

## 06 Eingangsstufe: Synchronisation, Entprellung, Auto-Repeat, Tasten-Routing

### 6.1 Reset, Schalter und Modus-Decoder

Reset- und Schaltersynchronisation sind aus Phase I/II übernommen: ck_rst (aktiv Low) setzt die Kette reset_sync asynchron, die Freigabe erfolgt synchron nach zwei Takten. Die Schalter durchlaufen zwei Flipflops. Der Modus-Decoder besteht aus fünf nebenläufigen Zuweisungen; set_time ist nur aktiv, wenn SW2 unten ist.

```vhdl
process (CLK100MHZ, ck_rst)
begin
    if ck_rst = '0' then
        reset_sync <= (others => '1');
    elsif rising_edge(CLK100MHZ) then
        reset_sync <= reset_sync(0) & '0';
    end if;
end process;

rst <= reset_sync(1);

process (CLK100MHZ)
begin
    if rising_edge(CLK100MHZ) then
        sw_meta <= sw;
        sw_sync <= sw_meta;
    end if;
end process;

show_sec  <= sw_sync(0);
set_alarm <= sw_sync(2);
set_time  <= sw_sync(1) and not sw_sync(2);
armed     <= sw_sync(3);
normal    <= not sw_sync(1) and not sw_sync(2);
```

### 6.2 Entprellung

Jeder Taster läuft durch eine Instanz von btn_debounce aus Phase I: zwei Flipflops zur Synchronisation, dann muss der Pegel 10 ms stabil sein. Jeder akzeptierte Druck liefert genau einen 1-Takt-Puls press. Für Phase III ist der Ausgang level_o hinzugekommen, der den entprellten Pegel ausgibt – Phase I und II sind davon nicht betroffen.

![Zeitverlauf der Entprellung (aus Phase I)](img/entprell_timing.png)

*Abbildung 10: Zeitverlauf der Entprellung (aus Phase I)*

```vhdl
gen_btn : for i in 0 to 3 generate
    u_deb : entity work.btn_debounce
        generic map (DEBOUNCE_CYCLES => DEBOUNCE_CYCLES)
        port map (clk => CLK100MHZ, rst => rst, btn_i => btn(i),
                  press_o => press(i), level_o => level(i));

    u_rep : entity work.btn_repeat
        generic map (DELAY_CYCLES => REPEAT_DELAY, PERIOD_CYCLES => REPEAT_PERIOD)
        port map (clk => CLK100MHZ, rst => rst, press_i => press(i),
                  level_i => level(i), step_o => step(i));
end generate;
```

### 6.3 Auto-Repeat (btn_repeat)

btn_repeat erzeugt aus press und level die Stellschritte step: Der Druck selbst ergibt sofort einen Schritt. Bleibt die Taste gedrückt, folgt nach DELAY_CYCLES (0,5 s) ein Schritt und danach alle PERIOD_CYCLES (0,2 s) ein weiterer. Beim Loslassen (level = 0) wird der Zähler gelöscht. Beide Zeiten werden in phase3_top aus CLK_HZ berechnet und skalieren in der Simulation mit.

![Auto-Repeat: sofort, nach 0,5 s, dann alle 0,2 s](img/autorepeat_timing.png)

*Abbildung 11: Auto-Repeat: sofort, nach 0,5 s, dann alle 0,2 s*

```vhdl
if rst = '1' or level_i = '0' then
    cnt    <= 0;
    repeat <= '0';
elsif press_i = '1' then
    step <= '1';
    cnt  <= 0;
elsif (repeat = '0' and cnt = DELAY_CYCLES - 1) or
      (repeat = '1' and cnt = PERIOD_CYCLES - 1) then
    step   <= '1';
    cnt    <= 0;
    repeat <= '1';
else
    cnt <= cnt + 1;
end if;
```

### 6.4 Tasten-Routing

Dieselben vier Taster haben je nach Situation eine andere Bedeutung. Klingelt der Wecker, beendet jeder Druck nur das Klingeln. quit_lock sperrt danach das Stellen, bis alle Tasten losgelassen sind – sonst würde der Auto-Repeat einer gehaltenen Taste die Zeit verstellen. Ohne Klingeln gehen die Schritte bei SW2 an die Weckzeit, bei SW1 an die Uhrzeit; im Normalbetrieb fordert jeder Druck die Temperaturanzeige an.

![Tasten-Routing: Klingeln → beenden, SW2 → Weckzeit, SW1 → Uhrzeit, sonst Temperatur](img/tasten_routing.png)

*Abbildung 12: Tasten-Routing: Klingeln → beenden, SW2 → Weckzeit, SW1 → Uhrzeit, sonst Temperatur*

```vhdl
-- Die quittierende Taste darf auch beim Halten (Auto-Repeat) nichts verstellen
process (CLK100MHZ)
begin
    if rising_edge(CLK100MHZ) then
        if rst = '1' then
            quit_lock <= '0';
        elsif ringing = '1' and any_press = '1' then
            quit_lock <= '1';
        elsif any_level = '0' then
            quit_lock <= '0';
        end if;
    end if;
end process;

adj_en   <= not ringing and not quit_lock;
t_step   <= step when set_time = '1' and adj_en = '1' else "0000";
a_step   <= step when set_alarm = '1' and adj_en = '1' else "0000";
temp_req <= any_press when normal = '1' and ringing = '0' else '0';
```

## 07 Uhrwerk time_core

time_core enthält die Uhrzeit als drei Register h (0 … 23), m (0 … 59) und s (0 … 59) – binär, nicht BCD. Zerlegt in Ziffern wird erst im Anzeigepfad. Ein eigener tick_gen mit DIV = CLK_HZ liefert den Sekundenpuls. Neben der Zeit gibt das Modul zwei Ereignisse aus: sec_o mit jedem neuen Sekundenwert (für LD7) und min_o mit jedem neuen Minutenwert (für den Wecker).

![Aktiver Datenpfad im Normalbetrieb: HH | MM (mit SW0 analog MM | SS)](img/modus_normal.png)

*Abbildung 13: Aktiver Datenpfad im Normalbetrieb: HH | MM (mit SW0 analog MM | SS)*

### 7.1 Sekundentakt und Übertragskaskade

Bei jedem Sekundenpuls wird s erhöht; bei 59 folgt 0 und der Übertrag in m, bei 59 Minuten der Übertrag in h, nach 23 wieder 0. Alle Grenzen werden vor der Rechnung geprüft, kein Register verlässt seinen Bereich. Wichtig für den Wecker: min_evt wird in derselben Taktflanke gesetzt, in der die neue Minute in m übernommen wird – der Puls erscheint also einen Takt nach dem Sekundenpuls, zusammen mit dem neuen Wert. alarm_ctrl vergleicht damit immer die neue Uhrzeit.

![Übertragskaskade Sekunden → Minuten → Stunden](img/uhr_kaskade.png)

*Abbildung 14: Übertragskaskade Sekunden → Minuten → Stunden*

```vhdl
elsif tick = '1' then
    sec_evt <= '1';
    if s = 59 then
        s       <= 0;
        min_evt <= '1';
        if m = 59 then
            m <= 0;
            if h = 23 then h <= 0; else h <= h + 1; end if;
        else
            m <= m + 1;
        end if;
    else
        s <= s + 1;
    end if;
```

![Zeitbasis am Tageswechsel 23:59:59 → 00:00:00](img/zeitbasis.png)

*Abbildung 15: Zeitbasis am Tageswechsel 23:59:59 → 00:00:00*

| Größe | Formel | Wert (Board) | Wert (Simulation) |
| --- | --- | --- | --- |
| Systemtakt | CLK_HZ | 100 MHz | 1 kHz (skaliert) |
| Sekundenpuls | DIV = CLK_HZ | 100.000.000 Takte | 1.000 Takte |
| Multiplex-Slot | CLK_HZ / (2 · REFRESH_HZ) | 1 ms | 5 Takte |
| Entprellung | DEBOUNCE_CYCLES | 10 ms | 4 Takte |
| Auto-Repeat | CLK_HZ / 2, CLK_HZ / 5 | 0,5 s / 0,2 s | 500 / 200 Takte |
| Piezo-Ton | CLK_HZ / (2 · TONE_HZ) | 1 kHz | 100 Hz (TONE_HZ = 100) |
| Piep-Takt | CLK_HZ / (2 · BEEP_HZ) | 2 Hz: 250 ms an / aus | 250 Takte |
| XADC-Abfrage | CLK_HZ / 4 | alle 250 ms | 250 Takte |
| Temperaturanzeige | TEMP_SEC · CLK_HZ | 3 s | 3.000 Takte |
| Klingeldauer | RING_SEC | 60 s | 60.000 Takte |

### 7.2 Uhrzeit stellen

Mit SW1 = 1 (und SW2 = 0) ist set_i aktiv. Der Sekundenteiler wird über en = 0 angehalten und über clr = 1 gelöscht, s wird 0. Die Stellpulse inc_h/dec_h und inc_m/dec_m verändern Stunden und Minuten jeweils im Kreis, ohne Übertrag in die andere Stelle. Nach dem Zurückschalten beginnt der Teiler bei 0 – die erste Sekunde ist vollständig.

![Aktiver Datenpfad beim Stellen der Uhrzeit (SW1)](img/modus_zeit.png)

*Abbildung 16: Aktiver Datenpfad beim Stellen der Uhrzeit (SW1)*

![Stellen: Stunden und Minuten laufen getrennt im Kreis](img/stellen.png)

*Abbildung 17: Stellen: Stunden und Minuten laufen getrennt im Kreis*

```vhdl
elsif set_i = '1' then
    s <= 0;
    if inc_h = '1' then
        if h = 23 then h <= 0; else h <= h + 1; end if;
    elsif dec_h = '1' then
        if h = 0 then h <= 23; else h <= h - 1; end if;
    end if;
    if inc_m = '1' then
        if m = 59 then m <= 0; else m <= m + 1; end if;
    elsif dec_m = '1' then
        if m = 0 then m <= 59; else m <= m - 1; end if;
    end if;
```

```vhdl
run <= not set_i;

-- clr beim Stellen: nach dem Loslassen beginnt eine volle erste Sekunde
u_tick_sec : entity work.tick_gen
    generic map (DIV => CLK_HZ)
    port map (clk => clk, rst => rst, en => run, clr => set_i, tick => tick);
```

| Uhrzeit vorher | Taste | Uhrzeit nachher |
| --- | --- | --- |
| 00:01 | BTN1 (Stunde −) | 23:01 |
| 23:00 | BTN3 (Minute −) | 23:59 – Stunde bleibt |
| 23:59 | BTN2 (Minute +) | 23:00 – Stunde bleibt |
| 23:59 | BTN0 (Stunde +) | 00:59 |
| 00:00 | BTN2 1,2 s gehalten | 00:05 (Auto-Repeat) |

## 08 Weckzeit und Wecker-Automat alarm_ctrl

alarm_ctrl enthält zwei Teile: das Weckzeit-Register ah:am und den Wecker-Automaten. Das Register wird mit SW2 und denselben vier Tasten gestellt wie die Uhrzeit – mit identischer Logik (Kreis ohne Übertrag). Nach Reset steht die Weckzeit auf 07:00. Die Uhr läuft beim Stellen der Weckzeit weiter.

![Aktiver Datenpfad beim Stellen der Weckzeit (SW2)](img/modus_weckzeit.png)

*Abbildung 18: Aktiver Datenpfad beim Stellen der Weckzeit (SW2)*

### 8.1 Automat mit drei Zuständen

Der Automat ist ein Moore-Automat mit den Zuständen AUS, BEREIT und KLINGELT; der Ausgang ringing ist genau im Zustand KLINGELT 1. Ausgelöst wird in BEREIT, wenn time_core den Minutenwechsel meldet (min_i = 1) und die neue Uhrzeit hh:mm gleich der Weckzeit ist. SW3 = 0 hat in BEREIT und KLINGELT Vorrang und führt nach AUS.

![Zustandsdiagramm des Wecker-Automaten](img/wecker_automat.png)

*Abbildung 19: Zustandsdiagramm des Wecker-Automaten*

| Zustand | ringing | Übergang | Bedingung |
| --- | --- | --- | --- |
| AUS | 0 | → BEREIT | armed_i = 1 (SW3) |
| BEREIT | 0 | → AUS | armed_i = 0 |
| BEREIT | 0 | → KLINGELT | min_i = 1 und hh = ah und mm = am |
| KLINGELT | 1 | → AUS | armed_i = 0 |
| KLINGELT | 1 | → BEREIT | quit_i = 1 (beliebige Taste) |
| KLINGELT | 1 | → BEREIT | RING_SEC = 60 Sekunden vergangen |

```vhdl
case state is
    when S_OFF =>
        if armed_i = '1' then
            state <= S_ARMED;
        end if;
    when S_ARMED =>
        if armed_i = '0' then
            state <= S_OFF;
        elsif min_i = '1' and hh_i = ah and mm_i = am then
            state    <= S_RING;
            ring_cnt <= 0;
        end if;
    when S_RING =>
        if armed_i = '0' then
            state <= S_OFF;
        elsif quit_i = '1' then
            state <= S_ARMED;
        elsif ring_tick = '1' then
            if ring_cnt = RING_SEC - 1 then
                state <= S_ARMED;
            else
                ring_cnt <= ring_cnt + 1;
            end if;
        end if;
end case;
```

### 8.2 Ablauf beim Wecken

Beispiel Weckzeit 07:00: Bei 06:59:59 kommt der nächste Sekundenpuls, time_core schaltet auf 07:00:00 und setzt min_evt. Im folgenden Takt wechselt der Automat nach KLINGELT. Der Piezo piept sofort, LD4 … LD7 blinken im selben Takt. Ein Tastendruck führt zurück nach BEREIT; die nächste Auslösung ist erst wieder beim nächsten Erreichen der Weckzeit, also nach 24 h.

![Zeitverlauf: Auslösung, Piepen, LEDs und Beenden per Taste](img/alarm_ablauf.png)

*Abbildung 20: Zeitverlauf: Auslösung, Piepen, LEDs und Beenden per Taste*

### 8.3 Begründung der Entwurfsentscheidungen

- Auslösung beim Minutenwechsel statt bei „Uhrzeit = Weckzeit“: Nach dem Beenden ist die Uhrzeit noch eine Minute lang gleich der Weckzeit – ein Pegelvergleich würde sofort wieder auslösen. Mit dem Ereignis min_i braucht der Automat keinen zusätzlichen Zustand „stumm geschaltet“.
- Beim Stellen der Uhrzeit steht die Uhr, es entsteht kein min_i – also kein Klingeln, wenn man die Uhrzeit auf die Weckzeit stellt.
- Die 60 s zählt ein eigener tick_gen, der außerhalb von KLINGELT gelöscht ist. Er läuft unabhängig vom Uhrwerk – auch wenn dieses beim Stellen angehalten ist – und beginnt mit dem Klingeln bei 0.
- quit_i ist ein beliebiger Druckpuls. Die Sperre gegen Verstellen durch eine gehaltene Taste (quit_lock) liegt im Tasten-Routing von phase3_top.

```vhdl
ring_clr <= '0' when state = S_RING else '1';

u_ring_sec : entity work.tick_gen
    generic map (DIV => CLK_HZ)
    port map (clk => clk, rst => rst, clr => ring_clr, tick => ring_tick);
```

## 09 Signalausgabe: Piezo und LEDs

Solange ringing = 1 ist, erzeugt das Modul buzzer das akustische Signal, und die LED-Logik schaltet alle vier LEDs auf den Piep-Takt. So ist das Wecken auch ohne Ton sichtbar.

![Aktiver Datenpfad beim Klingeln](img/modus_alarm.png)

*Abbildung 21: Aktiver Datenpfad beim Klingeln*

### 9.1 Tonerzeugung (buzzer)

buzzer enthält zwei tick_gen: u_tone mit DIV = CLK_HZ / (2 · TONE_HZ) = 50.000 schaltet das Signal tone alle 0,5 ms um (1 kHz), u_beep mit DIV = CLK_HZ / (2 · BEEP_HZ) = 25.000.000 schaltet beep alle 250 ms um (2 Hz). Der Piezo erhält buzz = tone and beep, also 250 ms Ton und 250 ms Pause. Beide Teiler sind gelöscht, solange en = 0 ist; dadurch beginnt jedes Klingeln sofort mit einem vollständigen Piep. buzz ist registriert, der Ausgang damit störimpulsfrei.

![Tonerzeugung: 1-kHz-Rechteck, im 2-Hz-Takt ein- und ausgeschaltet](img/buzzer_signal.png)

*Abbildung 22: Tonerzeugung: 1-kHz-Rechteck, im 2-Hz-Takt ein- und ausgeschaltet*

```vhdl
if rst = '1' or en = '0' then
    tone <= '0';
    beep <= '1';
    buzz <= '0';
else
    if tone_tick = '1' then
        tone <= not tone;
    end if;
    if beep_tick = '1' then
        beep <= not beep;
    end if;
    buzz <= tone and beep;
end if;
```

### 9.2 LEDs

Im Normalfall zeigen die LEDs den Status: LD4 = Wecker scharf (SW3), LD5 = Uhrzeit stellen, LD6 = Weckzeit stellen, LD7 wechselt mit jeder gezählten Sekunde (heartbeat). Steht die Uhr beim Stellen, bleibt LD7 stehen – ein sichtbarer Hinweis. Beim Klingeln blinken alle vier mit beep_o, also synchron zum Piepen.

```vhdl
led_status <= heartbeat & set_alarm & set_time & armed;
led_blink  <= beep & beep & beep & beep;
led        <= led_blink when ringing = '1' else led_status;
```

| LED | Port | Normal | Klingeln |
| --- | --- | --- | --- |
| LD4 | led[0], H5 | SW3: Wecker scharf | blinkt 2 Hz |
| LD5 | led[1], J5 | Uhrzeit stellen (SW1, nicht SW2) | blinkt 2 Hz |
| LD6 | led[2], T9 | Weckzeit stellen (SW2) | blinkt 2 Hz |
| LD7 | led[3], T10 | wechselt jede Sekunde | blinkt 2 Hz |

## 10 Option: Temperaturanzeige mit dem XADC

Die Option der Aufgabenstellung ist mit dem XADC des FPGAs umgesetzt. Im Normalbetrieb zeigt ein Druck auf eine beliebige Taste drei Sekunden lang die Chiptemperatur: links die Gradzahl, rechts „°C“. Danach erscheint wieder die Uhrzeit.

![Aktiver Datenpfad bei der Temperaturanzeige](img/modus_temp.png)

*Abbildung 23: Aktiver Datenpfad bei der Temperaturanzeige*

![Temperaturmessung: XADC → DRP-Leseautomat → Umrechnung → Anzeige](img/temperatur.png)

*Abbildung 24: Temperaturmessung: XADC → DRP-Leseautomat → Umrechnung → Anzeige*

### 10.1 XADC-Konfiguration

temp_sensor instanziiert das XADC-Primitive über eine Komponentendeklaration. Die Konfigurationsregister werden über Generics vorbelegt: INIT_40 = 0000h wählt Kanal 0 (Temperatursensor), INIT_41 = 31AFh den Einzelkanal-Modus (SEQ = 0011) mit abgeschalteten Alarmen, INIT_42 = 0400h teilt den 100-MHz-DCLK durch 4 auf 25 MHz ADCCLK (zulässig bis 26 MHz). Der XADC wandelt danach dauerhaft und legt jedes Ergebnis in Register 0x00 ab. Vivado bindet die Komponente an das UNISIM-Primitive; in der Simulation bindet sie an das Modell sim/xadc_model.vhd.

```vhdl
-- Einzelkanal-Modus (SEQ = 0011) auf Kanal 0; ADCCLK = 100 MHz / 4 = 25 MHz
u_xadc : XADC
    generic map (
        INIT_40 => X"0000",
        INIT_41 => X"31AF",
        INIT_42 => X"0400"
    )
    port map (
        ALM          => open,
        BUSY         => open,
        CHANNEL      => open,
        DO           => dout,
        DRDY         => drdy,
        EOC          => open,
        EOS          => open,
        JTAGBUSY     => open,
        JTAGLOCKED   => open,
        JTAGMODIFIED => open,
        MUXADDR      => open,
        OT           => open,
        CONVST       => '0',
        CONVSTCLK    => '0',
        DADDR        => ADDR_TEMP,
        DCLK         => clk,
        DEN          => den,
        DI           => ZERO16,
        DWE          => '0',
        RESET        => rst,
        VAUXN        => ZERO16,
        VAUXP        => ZERO16,
        VN           => '0',
        VP           => '0'
    );
```

### 10.2 DRP-Leseautomat

Ein tick_gen erzeugt alle 250 ms einen Puls poll. Der Automat wechselt dann von IDLE nach READ und legt für genau einen Takt DEN = 1 bei DADDR = 00h an. In WAIT wartet er auf DRDY, übernimmt die Bits 15 … 4 von DO, rechnet sie um und kehrt nach IDLE zurück. Geschrieben wird nie (DWE = 0).

![DRP-Leseautomat in temp_sensor](img/drp_automat.png)

*Abbildung 25: DRP-Leseautomat in temp_sensor*

```vhdl
case state is
    when S_IDLE =>
        if poll = '1' then
            state <= S_READ;
        end if;
    when S_READ =>
        state <= S_WAIT;
    when S_WAIT =>
        if drdy = '1' then
            temp  <= xadc_to_celsius(unsigned(dout(15 downto 4)));
            state <= S_IDLE;
        end if;
end case;
```

### 10.3 Umrechnung in ganze Grad

Die Funktion xadc_to_celsius in clock_pkg rechnet die Formel aus UG480 ganzzahlig: 503,975 wird durch 504 angenähert (Fehler < 0,01 %), der Summand 1434 = (0,5 − 0,15) · 4096 sorgt für Rundung und berücksichtigt den Nachkommaanteil von 273,15. Die Division durch 4096 ist ein Schieben um 12 Bit, die Multiplikation mit der Konstanten 504 setzt die Synthese in Addierer um. Das Ergebnis wird auf 0 … 99 begrenzt, damit es auf das linke SSD passt.

```vhdl
-- UG480: T = code * 503,975 / 4096 - 273,15; 1434 = (0,5 - 0,15) * 4096 rundet
function xadc_to_celsius (code : unsigned(11 downto 0)) return natural is
    variable t : integer;
begin
    t := (to_integer(code) * 504 + 1434) / 4096 - 273;
    if t < 0 then
        return 0;
    elsif t > 99 then
        return 99;
    else
        return t;
    end if;
end function;
```

| XADC-Code | exakt (°C) | xadc_to_celsius |
| --- | --- | --- |
| 0 | −273,15 | 0 (begrenzt) |
| 2423 | 24,98 | 25 |
| 2561 | 41,96 | 42 (Wert des Simulationsmodells) |
| 2600 | 46,75 | 47 |
| 4095 | 230,7 | 99 (begrenzt) |

### 10.4 Anzeige für drei Sekunden

Der Temperatur-Timer in phase3_top setzt temp_show bei temp_req und löscht es nach TEMP_SEC · CLK_HZ Takten. Ein Schalter auf SW1 oder SW2 oder ein beginnendes Klingeln brechen die Anzeige sofort ab. Ein weiterer Tastendruck während der Anzeige startet die drei Sekunden neu.

```vhdl
if rst = '1' or normal = '0' or ringing = '1' then
    temp_show <= '0';
    temp_cnt  <= 0;
elsif temp_req = '1' then
    temp_show <= '1';
    temp_cnt  <= 0;
elsif temp_show = '1' then
    if temp_cnt = TEMP_CYCLES - 1 then
        temp_show <= '0';
        temp_cnt  <= 0;
    else
        temp_cnt <= temp_cnt + 1;
    end if;
end if;
```

## 11 Anzeigepfad und Anzeige-Priorität

Der Anzeige-MUX ist ein kombinatorischer Prozess mit einer if-elsif-Kette, die die Priorität direkt abbildet. Ergebnis sind zwei Werte 0 … 99 und das Flag sym_r. to_bcd2 zerlegt die Werte in Ziffern; ist sym_r = 1, werden rechts statt der Ziffern die Codes SYM_DEG und SYM_C an den ssd_driver gelegt. Da eine Uhr immer etwas anzeigt, wird der blank-Eingang des ssd_driver in Phase III nicht mehr benötigt.

![Anzeigepfad beider SSD mit Symbolumschaltung](img/anzeigepfad.png)

*Abbildung 26: Anzeigepfad beider SSD mit Symbolumschaltung*

| Priorität | Bedingung | SSD links | SSD rechts |
| --- | --- | --- | --- |
| 1 | set_alarm (SW2) | al_h | al_m |
| 2 | set_time (SW1) | hh | mm |
| 3 | temp_show | temp_c | ° C (sym_r = 1) |
| 4 | show_sec (SW0) | mm | ss |
| 5 | sonst | hh | mm |

```vhdl
process (set_alarm, set_time, temp_show, show_sec, hh, mm, ss, al_h, al_m, temp_c)
begin
    sym_r <= '0';
    if set_alarm = '1' then
        val_l <= al_h;
        val_r <= al_m;
    elsif set_time = '1' then
        val_l <= hh;
        val_r <= mm;
    elsif temp_show = '1' then
        val_l <= temp_c;
        val_r <= 0;
        sym_r <= '1';
    elsif show_sec = '1' then
        val_l <= mm;
        val_r <= ss;
    else
        val_l <= hh;
        val_r <= mm;
    end if;
end process;

bcd_l  <= to_bcd2(to_unsigned(val_l, 7));
bcd_r  <= to_bcd2(to_unsigned(val_r, 7));
dig_r1 <= SYM_DEG when sym_r = '1' else bcd_r.tens;
dig_r0 <= SYM_C   when sym_r = '1' else bcd_r.ones;
```

Die Erweiterung des seg7_decoder um die beiden Symbole ist rein kombinatorisch und ändert das Verhalten für 0 … 9 nicht:

```vhdl
with digit select
    --         gfedcba
    pattern <= "0111111" when "0000",
               "0000110" when "0001",
               "1011011" when "0010",
               "1001111" when "0011",
               "1100110" when "0100",
               "1101101" when "0101",
               "1111101" when "0110",
               "0000111" when "0111",
               "1111111" when "1000",
               "1101111" when "1001",
               "1100011" when "1010",   -- Grad: a, b, f, g
               "0111001" when "1011",   -- C: a, d, e, f
               "1000000" when others;   -- ungueltig: Mittelstrich
```

## 12 Modulhierarchie, Wiederverwendung und Dateien

Alle Quellen liegen lokal in phase_3/src; das Projekt ist eigenständig. Die erste Weckerversion aus prj_final, die bisher in phase_3 lag, ist unverändert nach phase_3/alt verschoben. Die Roadmap fordert einen modularen VHDL-Aufbau – deshalb sind die Funktionen der Uhr anders als in Phase I/II eigene Entities mit klaren Schnittstellen.

| Datei | Inhalt | Status |
| --- | --- | --- |
| src/phase3_top.vhd | Top-Level: Sync, Modus-Decoder, Tasten-Routing, Temperatur-Timer, LEDs, Anzeige-MUX | neu |
| src/time_core.vhd | Uhrwerk HH:MM:SS, Stellen, sec_o/min_o | neu |
| src/alarm_ctrl.vhd | Weckzeit-Register, Wecker-Automat, 60-s-Zähler | neu |
| src/buzzer.vhd | 1-kHz-Ton im 2-Hz-Takt, beep_o | neu |
| src/btn_repeat.vhd | Auto-Repeat (4 Instanzen) | neu |
| src/temp_sensor.vhd | XADC + DRP-Leseautomat | neu |
| src/btn_debounce.vhd | Entprellung (4 Instanzen) | erweitert um level_o |
| src/seg7_decoder.vhd | BCD → gfedcba | erweitert um ° und C |
| src/clock_pkg.vhd | bcd2_t, to_bcd2, max_nat | erweitert um SYM_DEG, SYM_C, xadc_to_celsius |
| src/tick_gen.vhd | generischer Pulsgeber (8 Instanzen) | unverändert |
| src/ssd_driver.vhd | Multiplex zweier Ziffern (2 Instanzen) | unverändert |
| sim/tb_phase3_top.vhd | selbstprüfende Testbench | neu |
| sim/xadc_model.vhd | Verhaltensmodell des XADC-DRP | neu |
| constraints/arty_a7_35_ssd.xdc | Pins, IO-Standard, Takt | erweitert um led, buzzer_o |
| scripts/run_sim.ps1, create_project.tcl | GHDL-Simulation, Vivado-Projekt | angepasst |

tick_gen ist das am häufigsten verwendete Modul: Sekundenteiler im Uhrwerk, 60-s-Zähler im Wecker, Ton- und Piep-Teiler im buzzer, Abfragetakt im temp_sensor und je ein Multiplex-Teiler in den beiden ssd_driver – acht Instanzen mit unterschiedlichen Generics, aber identischem Code.

Die Generics CLK_HZ, DEBOUNCE_CYCLES, REFRESH_HZ, TONE_HZ, RING_SEC und TEMP_SEC trennen Logik und Zeitkonstanten. Alle Teiler werden aus CLK_HZ berechnet; die Testbench verkleinert CLK_HZ und prüft dieselbe Logik in kurzer Simulationszeit.

Der synthetisierbare Code verwendet ausschließlich VHDL-93-Sprachmittel (bedingte Zuweisungen nur nebenläufig, keine Ausdrücke in Port-Maps, Defaultwerte für alle Register). Analyse und Synthese aller Quellen mit GHDL im Modus --std=93c liefen fehlerfrei; bei der Synthese diente das XADC-Modell als Platzhalter für das Primitive. Das Vivado-Projekt wird als VHDL-2008 angelegt, weil die Testbench std.env.finish verwendet.

## 13 Pin-Constraints und Vivado-Ablauf

constraints/arty_a7_35_ssd.xdc ordnet alle 31 Ports zu, setzt LVCMOS33 und beschreibt den 100-MHz-Takt (create_clock, Periode 10 ns). Gegenüber Phase II sind die vier LEDs und der Piezo-Ausgang hinzugekommen; Schalter, Taster und beide SSD sind unverändert. Der XADC braucht keine Pin-Constraints – er ist intern.

```vhdl
## LD4 scharf | LD5 Uhrzeit stellen | LD6 Weckzeit stellen | LD7 Sekundenpuls; Klingeln: alle blinken
set_property -dict { PACKAGE_PIN H5  IOSTANDARD LVCMOS33 } [get_ports {led[0]}]
set_property -dict { PACKAGE_PIN J5  IOSTANDARD LVCMOS33 } [get_ports {led[1]}]
set_property -dict { PACKAGE_PIN T9  IOSTANDARD LVCMOS33 } [get_ports {led[2]}]
set_property -dict { PACKAGE_PIN T10 IOSTANDARD LVCMOS33 } [get_ports {led[3]}]
## Passiver Piezo: JA Pin 1 (obere Reihe), ca. 100 Ohm in Reihe, Masse an JA Pin 5
set_property -dict { PACKAGE_PIN G13 IOSTANDARD LVCMOS33 } [get_ports buzzer_o]
```

Projektanlage: Im Ordner phase_3 „vivado -mode gui -source scripts/create_project.tcl“ ausführen oder im Vivado-Tcl-Terminal „source scripts/create_project.tcl“. Das Skript erkennt die Phase am Ordnernamen, legt das Projekt unter vivado/ an und setzt phase3_top bzw. tb_phase3_top als Top-Level. sim/xadc_model.vhd liegt nur im Simulations-Fileset; in der Synthese wird die Komponente XADC an das echte Primitive gebunden. Danach: Behavioral Simulation, Synthesis, Implementation, Report Timing Summary / DRC, Generate Bitstream, Hardware Manager.

Hinweis zur Behavioral Simulation in Vivado: Die Testbench simuliert rund 500 beschleunigte Sekunden (≈ 5 Mio. Takte). In xsim dauert das länger als in GHDL, ist aber in wenigen Minuten erledigt.

| Prüfpunkt | Akzeptanzkriterium |
| --- | --- |
| Top-Level | phase3_top / tb_phase3_top |
| Part | xc7a35ticsg324-1L |
| Ports | alle 31 Ports zugeordnet, keine unconstrained-IO-Warnung |
| XADC | Primitive XADC in der Netzliste (Utilization: 1 XADC) |
| Timing | 10-ns-Takt, WNS und WHS ≥ 0 |
| Bitstream | erzeugt und auf das Board geladen |

## 14 Simulation und Testergebnisse

tb_phase3_top ist selbstprüfend und betrachtet das Design als Black Box: Assertions prüfen nur die externen Ausgänge – Segmente und Ziffernauswahl beider SSD, die LEDs und buzzer_o. Die Prozedur read_ssd beobachtet beide SSD über 12 Takte, dekodiert jedes Muster zurück in eine Ziffer bzw. die Symbole ° und C und verlangt, dass jeder Zeitschlitz gesehen wird und stabil ist. Interne Signale werden nicht gelesen; die Sekundenphase bestimmt die Testbench über LD7.

Simulationsparameter: CLK_HZ = 1000 (1 s = 1.000 Takte), DEBOUNCE_CYCLES = 4, REFRESH_HZ = 100, TONE_HZ = 100 (Ton = 10 Takte Periode). Daraus folgen Auto-Repeat 500/200 Takte, Piep-Takt 250 Takte, Klingeldauer 60.000 Takte und Temperaturanzeige 3.000 Takte. Das XADC-Modell liefert bei jedem DRP-Lesezugriff nach drei Takten den Code 2561 (= 42 °C). Die Testbench läuft damit über rund 500 simulierte Sekunden – einschließlich Tageswechsel und vier Weckvorgängen – in ca. 4 s Rechenzeit.

![Ablauf der Testbench über die simulierte Zeit](img/testablauf.png)

*Abbildung 27: Ablauf der Testbench über die simulierte Zeit*

```vhdl
-- LD7 wechselt mit jeder gezaehlten Sekunde; danach Sekundenmitte
procedure next_second(what : string) is
begin
    wait on led(3) for 2 * SEC * 10 ns;
    assert led(3)'event report what & ": no second pulse on LD7" severity failure;
    cycles(SEC / 2);
end procedure;

procedure buzz_edges(amount : natural; variable count : out natural) is
    variable start : natural;
begin
    start := buzz_cnt;
    cycles(amount);
    count := buzz_cnt - start;
end procedure;

procedure wait_ring(timeout : natural; what : string) is
begin
    for i in 1 to timeout loop
        wait until falling_edge(clk);
        exit when buzzer = '1';
    end loop;
    assert buzzer = '1' report what & ": alarm did not ring" severity failure;
end procedure;
```

Der Abschnitt zum ersten Wecken prüft Zeitpunkt, Ton, Pause und LEDs:

```vhdl
-- P3-10 / P3-11 / P3-12: Alarm um 07:00:00 (Reset-Weckzeit)
sw <= "1000";
t0 := cyc;
cycles(4);
assert led(2 downto 0) = "001" report "SW3: LD4 expected" severity failure;
expect(6, 59, "armed at 06:59");
wait_ring(61 * SEC, "alarm 07:00");
assert cyc - t0 >= 60 * SEC and cyc - t0 <= 60 * SEC + 20
    report "alarm not at 07:00:00: " & img(cyc - t0) severity failure;
expect(7, 0, "display while ringing");
assert led = "1111" report "LEDs not on in first beep half" severity failure;
buzz_edges(200, n);
assert n >= 15 report "tone missing: " & img(n) & " edges" severity failure;
cycles(60);
assert led = "0000" report "LEDs not off in second beep half" severity failure;
expect_silent(200, "beep pause");
cycles(50);
assert led = "1111" report "LEDs not on in next beep" severity failure;
```

| ID | Stimulus | Erwartung |
| --- | --- | --- |
| P3-16 | xadc_to_celsius(2423 / 2561 / 0 / 4095) | 25 / 42 / 0 / 99 |
| P3-01/02/17 | Reset, sw = 0000 / 0100 | 00 \| 00, 07 \| 00, LEDs 0000 / LD6 |
| P3-03/04 | SW0, Sekunde 1 … 61 | MM \| SS = 00 \| 01 … 01 \| 01 |
| P3-06 | SW1 + SW0; BTN1, BTN3, BTN3, BTN2, BTN3, BTN0, BTN1 | 23\|01, 23\|00, 23\|59, 23\|00, 23\|59, 00\|59, 23\|59 |
| P3-06 | 3 s in SW1 warten | 23 \| 59, LD7 unverändert |
| P3-07 | SW1 → 0, SW0 | 59 \| 00, nächster Sekundenpuls nach 1.000 Takten |
| P3-05 | 60 s laufen lassen | 59 \| 59 → 00 \| 00, HH \| MM = 00 \| 00 |
| P3-08 | BTN2 / BTN3 1,2 s gehalten, BTN0 0,3 s | +5, −5, +1 |
| P3-10/11/12 | Uhr 06:59, SW3 = 1 | Klingeln nach genau 60 s, Ton, Pause stumm, LEDs 1111 / 0000 |
| P3-13 | BTN0 beim Klingeln | stumm, Anzeige 07 \| 00, LD4 |
| P3-09 | SW1 + SW2, BTN2 | Weckzeit 07 \| 01, Uhr läuft weiter |
| P3-14 | Wecken 07:01 ohne Eingriff | nach 59 s Ton, nach 60 s stumm |
| P3-13 | Klingeln in SW2, BTN2 1,2 s gehalten | stumm, Weckzeit bleibt 07 \| 03, nächster Druck → 07 \| 04 |
| P3-14 | Wecken 07:04, SW3 = 0, wieder SW3 = 1 | stumm, LD4 aus, kein erneutes Klingeln |
| P3-10 | Weckzeit 07:05, SW3 = 0 | 62 s stumm, Uhr 07 \| 05 |
| P3-15 | BTN1 im Normalbetrieb | 42 \| °C für 3 s, dann 07 \| 05 |
| P3-18 | Reset bei SW3 = 1 | 00 \| 00, Weckzeit 07 \| 00, Piezo aus |

Ergebnis mit GHDL 6.0.0: „PASS: phase 3 clock 1 s, 59->00 carry, 23:59:59->00:00:00, set time (halt, s=00, wrap w/o carry, full 1st s), auto-repeat, SW2 priority + clock running, alarm 07:00:00 (tone, 2 Hz beep, LEDs), quit by button (held button no adjust), auto-off 60 s, SW3 off, not armed, temperature 42 C for 3 s, XADC conversion, reset“ nach 4.974.290 ns Simulationszeit, ohne Assertion-Fehler. Das Protokoll liegt in sim/testergebnis.txt. Aufruf aus dem Ordner phase_3: ./scripts/run_sim.ps1 -Ghdl <Pfad zu ghdl.exe> [-Wave].

Gegenprobe der Testbench: In einer Kopie des Designs wurde im Wecker-Automaten die Bedingung min_i = 1 entfernt, sodass der Automat auf „Uhrzeit = Weckzeit“ reagiert. Die Testbench bricht dann ab („after quit: buzzer active“) – genau der Fehler, den die Auslösung beim Minutenwechsel verhindert. Die Tests erkennen also tatsächlich Fehlverhalten.

Grenzen der Simulation: Die Zeitkonstanten sind verkleinert; geprüft wird die Logik, nicht die Ganggenauigkeit des Oszillators. Das echte XADC-Primitive, die Lautstärke des Piezos, Prellen realer Taster und die Steckerorientierung lassen sich nur am Board prüfen.

## 15 Boardabnahme, Fazit und Quellen

Die logischen Anforderungen sind in der RTL-Simulation nachgewiesen. Offen sind Synthese, Implementation und Timing-Analyse in Vivado sowie der Boardtest. Die folgende Prüfliste ist ein Abnahmeplan; Datum, Vivado-Version und Beobachtungen werden beim Test eingetragen.

- [ ] Verdrahtung bei ausgeschalteter Versorgung geprüft (SSD untere Reihe; Piezo JA1/JA5, ggf. per Jumper-Kabel)
- [ ] Nach RESET: 00 | 00, LD7 wechselt jede Sekunde; SW0: Sekunden zählen (über 60 s mit Handy-Uhr vergleichen)
- [ ] SW1: Uhr steht, LD5 an; BTN0 … BTN3 stellen im Kreis ohne Übertrag; Halten = Auto-Repeat
- [ ] SW1 zurück: Uhr startet mit Sekunde 00 und voller erster Sekunde
- [ ] SW2: Weckzeit 07 | 00, LD6 an; Stellen; SW1 + SW2 zeigt die Weckzeit
- [ ] Weckzeit = aktuelle Zeit + 1 min, SW3: bei hh:mm:00 Piepton 2 Hz, LD4 … LD7 blinken
- [ ] Taste beendet, ohne zu verstellen; ohne Eingriff Ende nach 60 s; SW3 = 0 beendet sofort
- [ ] Normalbetrieb, Taste: 3 s Temperatur „tt °C“ (plausibel 30 … 60 °C), danach Uhrzeit
- [ ] Ziffern links/rechts nicht vertauscht; kein Flackern oder Ghosting; Piezo deutlich hörbar
- [ ] Timing-Bericht ohne Verletzungen; Utilization zeigt 1 XADC

Fazit: Phase III erfüllt die Aufgabenstellung vollständig: Ausgabe von Stunden und Minuten, Sekunden per Schalter, Stellen von Uhrzeit und Weckzeit mit Tastern +/−, Wecksignal optisch über vier LEDs und akustisch über einen Piezo – und die Option Temperaturanzeige über den XADC. Entsprechend der Roadmap ist der Entwurf mit Blockschaltbild und Automaten dokumentiert und modular implementiert. Aus Phase I und II wurden fünf Module übernommen, drei davon abwärtskompatibel erweitert; sechs Entities sind neu. Die selbstprüfende Testbench deckt alle 18 Anforderungen ab.

Ausblick: Schlummerfunktion (Snooze) als vierter Zustand des Automaten, 12-h-Anzeige, Raumtemperatur statt Chiptemperatur mit einem Pmod TMP3 (I²C), Synchronisation über ein DCF77-Funkuhrmodul, Helligkeitsregelung der SSD per PWM.

Aufgabenstellung: Laborfolien „Labor-Aufgabe: Digitale Uhr/Wecker“ (Folie 208) und „Roadmap“ (Folie 209), phase_3/task/.

Digilent Arty A7 Reference Manual: https://digilent.com/reference/programmable-logic/arty-a7/reference-manual

Digilent Pmod SSD Reference Manual: https://digilent.com/reference/pmod/pmodssd/reference-manual

Digilent Master-XDC: https://github.com/Digilent/digilent-xdc/blob/master/Arty-A7-35-Master.xdc

AMD/Xilinx UG480, 7 Series FPGAs and Zynq-7000 SoC XADC Dual 12-Bit 1 MSPS Analog-to-Digital Converter User Guide: https://docs.amd.com/v/u/en-US/ug480_7Series_XADC

GHDL-Dokumentation: https://ghdl.github.io/ghdl/

Lokale Referenz: phase_1 und phase_2 (Module, Testmethodik, Verdrahtung), prj_final (erste Weckerversion, jetzt phase_3/alt/).
