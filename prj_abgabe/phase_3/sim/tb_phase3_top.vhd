library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.env.all;

use work.clock_pkg.all;

entity tb_phase3_top is
end entity;

architecture test of tb_phase3_top is
    -- beschleunigt: 1 s = 1000 Takte, 5 Takte je Ziffer, Ton 100 Hz = 10 Takte
    constant SIM_CLK_HZ : positive := 1000;
    constant SEC        : positive := SIM_CLK_HZ;
    constant DELAY      : positive := SIM_CLK_HZ / 2;
    constant PERIOD     : positive := SIM_CLK_HZ / 5;
    constant WINDOW     : positive := 12;
    constant DARK       : integer := -1;
    constant BAD        : integer := -2;
    constant DEG_C      : integer := -4;

    signal clk      : std_logic := '0';
    signal reset_n  : std_logic := '0';
    signal sw       : std_logic_vector(3 downto 0) := "0000";
    signal btn      : std_logic_vector(3 downto 0) := "0000";
    signal led      : std_logic_vector(3 downto 0);
    signal seg_r    : std_logic_vector(6 downto 0);
    signal seg_l    : std_logic_vector(6 downto 0);
    signal dsel_r   : std_logic;
    signal dsel_l   : std_logic;
    signal buzzer   : std_logic;
    signal cyc      : natural := 0;
    signal buzz_cnt : natural := 0;

    type patterns_t is array (0 to 11) of std_logic_vector(6 downto 0);
    constant patterns : patterns_t := (
        "0111111", "0000110", "1011011", "1001111", "1100110",
        "1101101", "1111101", "0000111", "1111111", "1101111",
        "1100011", "0111001"   -- 10 = Grad, 11 = C
    );

    function digit_of(p : std_logic_vector(6 downto 0)) return integer is
    begin
        if p = "0000000" then
            return DARK;
        end if;
        for d in patterns'range loop
            if p = patterns(d) then
                return d;
            end if;
        end loop;
        return BAD;
    end function;

    function combine(tens, ones : integer) return integer is
    begin
        if tens = 10 and ones = 11 then
            return DEG_C;
        elsif tens < 0 or ones < 0 or tens > 9 or ones > 9 then
            return BAD;
        end if;
        return tens * 10 + ones;
    end function;

    function img(v : integer) return string is
    begin
        return integer'image(v);
    end function;
begin
    clk <= not clk after 5 ns;

    process (clk)
    begin
        if rising_edge(clk) then
            cyc <= cyc + 1;
        end if;
    end process;

    process (buzzer)
    begin
        if rising_edge(buzzer) then
            buzz_cnt <= buzz_cnt + 1;
        end if;
    end process;

    dut : entity work.phase3_top
        generic map (CLK_HZ => SIM_CLK_HZ, DEBOUNCE_CYCLES => 4, REFRESH_HZ => 100, TONE_HZ => 100)
        port map (
            CLK100MHZ => clk, ck_rst => reset_n, sw => sw, btn => btn, led => led,
            seg_r => seg_r, dsel_r => dsel_r, seg_l => seg_l, dsel_l => dsel_l, buzzer_o => buzzer
        );

    process
        variable l, r   : integer;
        variable r1     : integer;
        variable n      : natural;
        variable t0     : natural;
        variable hb     : std_logic;

        procedure cycles(amount : natural) is
        begin
            for i in 1 to amount loop
                wait until falling_edge(clk);
            end loop;
        end procedure;

        -- beide Anzeigen ueber WINDOW Takte lesen; jede Ziffer muss stabil sein
        procedure read_ssd(variable l_out, r_out : out integer; what : string) is
            type slots_t is array (0 to 3) of integer;
            variable slot : slots_t := (others => -3);
            variable idx  : natural;
            variable d    : integer;
        begin
            for i in 1 to WINDOW loop
                wait until falling_edge(clk);
                d := digit_of(seg_r);
                if dsel_r = '0' then idx := 0; else idx := 1; end if;
                if slot(idx) = -3 then
                    slot(idx) := d;
                else
                    assert slot(idx) = d report what & ": right SSD unstable" severity failure;
                end if;
                d := digit_of(seg_l);
                if dsel_l = '0' then idx := 2; else idx := 3; end if;
                if slot(idx) = -3 then
                    slot(idx) := d;
                else
                    assert slot(idx) = d report what & ": left SSD unstable" severity failure;
                end if;
            end loop;
            for i in 0 to 3 loop
                assert slot(i) /= -3 report what & ": digit slot not observed" severity failure;
            end loop;
            r_out := combine(slot(1), slot(0));
            l_out := combine(slot(3), slot(2));
            assert r_out /= BAD and l_out /= BAD report what & ": invalid or dark display" severity failure;
        end procedure;

        procedure expect(l_exp, r_exp : integer; what : string) is
            variable lv, rv : integer;
        begin
            read_ssd(lv, rv, what);
            assert lv = l_exp and rv = r_exp
                report what & ": expected " & img(l_exp) & " | " & img(r_exp) &
                       ", got " & img(lv) & " | " & img(rv) severity failure;
        end procedure;

        procedure press(index : natural) is
        begin
            btn(index) <= '1'; cycles(10);
            btn(index) <= '0'; cycles(10);
        end procedure;

        procedure hold(index : natural; amount : natural) is
        begin
            btn(index) <= '1'; cycles(amount);
            btn(index) <= '0'; cycles(20);
        end procedure;

        procedure set_switches(value : std_logic_vector(3 downto 0)) is
        begin
            sw <= value;
            cycles(4);
        end procedure;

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

        procedure expect_silent(amount : natural; what : string) is
            variable count : natural;
        begin
            buzz_edges(amount, count);
            assert count = 0 report what & ": buzzer active (" & img(count) & " edges)" severity failure;
        end procedure;
    begin
        -- P3-16: Umrechnung XADC-Code -> Grad Celsius
        assert xadc_to_celsius(to_unsigned(2423, 12)) = 25 report "xadc 2423 -> 25" severity failure;
        assert xadc_to_celsius(to_unsigned(2561, 12)) = 42 report "xadc 2561 -> 42" severity failure;
        assert xadc_to_celsius(to_unsigned(0, 12)) = 0 report "xadc 0 -> 0" severity failure;
        assert xadc_to_celsius(to_unsigned(4095, 12)) = 99 report "xadc 4095 -> 99" severity failure;

        cycles(4);
        reset_n <= '1';
        cycles(4);

        -- P3-01 / P3-02 / P3-17: Startzustand
        expect(0, 0, "reset HH|MM");
        assert led = "0000" report "reset: LEDs not off" severity failure;
        set_switches("0100");
        expect(7, 0, "reset alarm time");
        assert led = "0100" report "SW2: LD6 expected" severity failure;
        set_switches("0001");
        expect(0, 0, "SW0 start");

        -- P3-03 / P3-04: Sekundentakt, 59 -> 00 mit Minutenuebertrag
        for k in 1 to 61 loop
            next_second("second " & img(k));
            expect(k / 60, k mod 60, "SW0 second " & img(k));
        end loop;
        set_switches("0000");
        expect(0, 1, "HH|MM after 61 s");

        -- P3-06: Uhrzeit stellen, Ueberlauf ohne Uebertrag, Uhr steht
        set_switches("0011");
        assert led(2 downto 0) = "010" report "SW1: LD5 expected" severity failure;
        expect(0, 1, "SW1 has priority over SW0");
        press(1); expect(23, 1, "H- 00 -> 23");
        press(3); expect(23, 0, "M- 01 -> 00");
        press(3); expect(23, 59, "M- 00 -> 59 without hour borrow");
        press(2); expect(23, 0, "M+ 59 -> 00 without hour carry");
        press(3); expect(23, 59, "M- 00 -> 59");
        press(0); expect(0, 59, "H+ 23 -> 00");
        press(1); expect(23, 59, "H- 00 -> 23");
        hb := led(3);
        cycles(3 * SEC);
        expect(23, 59, "clock halted while setting");
        assert led(3) = hb report "LD7 toggled while clock halted" severity failure;

        -- P3-07: Sekunden 00, danach volle erste Sekunde
        sw <= "0001";
        t0 := cyc;
        cycles(4);
        expect(59, 0, "seconds zeroed by setting");
        wait on led(3) for 2 * SEC * 10 ns;
        assert led(3)'event and cyc - t0 >= SEC and cyc - t0 <= SEC + 10
            report "first second after setting not full: " & img(cyc - t0) severity failure;
        cycles(SEC / 2);
        expect(59, 1, "first second after setting");

        -- P3-05: 23:59:59 -> 00:00:00
        for k in 2 to 60 loop
            next_second("wrap second " & img(k));
            if k = 59 then
                expect(59, 59, "23:59:59");
            end if;
        end loop;
        expect(0, 0, "MM|SS after 23:59:59");
        set_switches("0000");
        expect(0, 0, "24 h wrap to 00:00");

        -- P3-08: Auto-Repeat (sofort, nach DELAY, dann alle PERIOD)
        set_switches("0010");
        expect(0, 0, "SW1 at 00:00");
        hold(2, DELAY + 3 * PERIOD + PERIOD / 2);
        expect(0, 5, "auto-repeat M+ gives 5 steps");
        hold(3, DELAY + 3 * PERIOD + PERIOD / 2);
        expect(0, 0, "auto-repeat M- gives 5 steps");
        hold(0, DELAY - PERIOD);
        expect(1, 0, "short hold gives 1 step");
        for k in 1 to 5 loop
            press(0);
        end loop;
        press(3);
        expect(6, 59, "time set to 06:59");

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

        -- P3-13: Taste beendet, kein Verstellen, keine Temperatur
        press(0);
        expect_silent(5 * SEC, "after quit");
        expect(7, 0, "quit press changes nothing");
        assert led(2 downto 0) = "001" report "status LEDs after quit" severity failure;

        -- P3-09: SW2 vor SW1, Weckzeit stellen, Uhr laeuft weiter
        set_switches("1001");
        read_ssd(l, r1, "seconds before SW2");
        set_switches("1110");
        assert led(2 downto 0) = "101" report "SW1+SW2: only LD6 + LD4 expected" severity failure;
        expect(7, 0, "SW2 has priority over SW1");
        press(2);
        expect(7, 1, "alarm time 07:01");
        cycles(2 * SEC);
        set_switches("1001");
        read_ssd(l, r, "seconds after SW2");
        assert l = 0 and r >= r1 + 2 report "clock not running in SW2" severity failure;

        -- P3-14: automatisch aus nach 60 s
        set_switches("1000");
        wait_ring(61 * SEC, "alarm 07:01");
        cycles(59 * SEC);
        buzz_edges(250, n);
        assert n > 0 report "alarm stopped before 60 s" severity failure;
        cycles(SEC);
        expect_silent(2 * SEC, "alarm after 60 s");
        assert led(0) = '1' and led(2 downto 1) = "00" report "status LEDs after auto-off" severity failure;

        -- P3-13: Klingeln in SW2, gehaltene Quittiertaste verstellt nichts
        set_switches("1100");
        press(2); press(2);
        expect(7, 3, "alarm time 07:03");
        wait_ring(61 * SEC, "alarm 07:03 in SW2");
        expect(7, 3, "SW2 display while ringing");
        hold(2, DELAY + 3 * PERIOD + PERIOD / 2);
        expect_silent(SEC, "after quit in SW2");
        expect(7, 3, "held quit button did not adjust");
        press(2);
        expect(7, 4, "adjust works again after release");

        -- P3-14: SW3 aus beendet das Klingeln
        set_switches("1000");
        wait_ring(61 * SEC, "alarm 07:04");
        cycles(SEC / 2);
        set_switches("0000");
        expect_silent(SEC, "after SW3 off");
        assert led(2 downto 0) = "000" report "LD4 still on after SW3 off" severity failure;
        set_switches("1000");
        expect_silent(2 * SEC, "re-armed after the alarm minute started");

        -- P3-10: nicht scharf -> kein Alarm
        set_switches("0100");
        press(2);
        expect(7, 5, "alarm time 07:05");
        set_switches("0000");
        expect_silent(62 * SEC, "SW3 off at 07:05");
        expect(7, 5, "time 07:05 without alarm");

        -- P3-15: Temperatur per Taste im Normalbetrieb
        press(1);
        expect(42, DEG_C, "temperature 42 C");
        cycles(2 * SEC + SEC / 2);
        expect(42, DEG_C, "temperature still shown after 2.5 s");
        cycles(SEC);
        expect(7, 5, "time shown again after 3 s");

        -- P3-18: Reset im Betrieb
        set_switches("1000");
        reset_n <= '0'; cycles(4);
        reset_n <= '1'; cycles(4);
        expect(0, 0, "reset during operation");
        set_switches("1100");
        expect(7, 0, "alarm time after reset");
        assert buzzer = '0' report "buzzer after reset" severity failure;

        report "PASS: phase 3 clock 1 s, 59->00 carry, 23:59:59->00:00:00, set time (halt, s=00, wrap w/o carry, full 1st s), " &
               "auto-repeat, SW2 priority + clock running, alarm 07:00:00 (tone, 2 Hz beep, LEDs), quit by button " &
               "(held button no adjust), auto-off 60 s, SW3 off, not armed, temperature 42 C for 3 s, XADC conversion, reset" severity note;
        finish;
    end process;
end architecture;
