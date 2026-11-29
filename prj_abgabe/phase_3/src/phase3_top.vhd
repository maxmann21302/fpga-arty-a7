----------------------------------------------------------------------------------
-- Projekt      : Labor 7-Segment-Anzeige, Phase III
-- Modul        : phase3_top
-- Beschreibung : Digitale Uhr mit Wecker auf zwei Pmod SSD (links JC/JD, rechts JA/JB)
--                normal: HH | MM          SW0: MM | SS
--                SW1   : Uhrzeit stellen (Uhr steht, Sekunden 00)
--                SW2   : Weckzeit anzeigen/stellen (Vorrang vor SW1, Uhr laeuft)
--                SW3   : Wecker scharf
--                BTN0 Std+, BTN1 Std-, BTN2 Min+, BTN3 Min- (Auto-Repeat)
--                Klingeln: Piezo an JA1, LD4..LD7 blinken; Taste/SW3 aus beendet,
--                nach RING_SEC automatisch aus
--                Taste im Normalbetrieb: TEMP_SEC lang Chiptemperatur "tt | Grad C"
----------------------------------------------------------------------------------

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

use work.clock_pkg.all;

entity phase3_top is
    generic (
        CLK_HZ          : positive := 100_000_000;
        DEBOUNCE_CYCLES : positive := 1_000_000;
        REFRESH_HZ      : positive := 500;
        TONE_HZ         : positive := 1000;
        RING_SEC        : positive := 60;
        TEMP_SEC        : positive := 3
    );
    port (
        CLK100MHZ : in  std_logic;
        ck_rst    : in  std_logic;
        sw        : in  std_logic_vector(3 downto 0);
        btn       : in  std_logic_vector(3 downto 0);
        led       : out std_logic_vector(3 downto 0);
        seg_r     : out std_logic_vector(6 downto 0);
        dsel_r    : out std_logic;
        seg_l     : out std_logic_vector(6 downto 0);
        dsel_l    : out std_logic;
        buzzer_o  : out std_logic
    );
end entity phase3_top;

architecture rtl of phase3_top is

    constant REPEAT_DELAY  : positive := max_nat(1, CLK_HZ / 2);
    constant REPEAT_PERIOD : positive := max_nat(1, CLK_HZ / 5);
    constant TEMP_CYCLES   : positive := TEMP_SEC * CLK_HZ;

    signal reset_sync : std_logic_vector(1 downto 0) := (others => '1');
    signal rst        : std_logic;
    signal sw_meta    : std_logic_vector(3 downto 0) := (others => '0');
    signal sw_sync    : std_logic_vector(3 downto 0) := (others => '0');

    signal press      : std_logic_vector(3 downto 0);
    signal level      : std_logic_vector(3 downto 0);
    signal step       : std_logic_vector(3 downto 0);
    signal any_press  : std_logic;
    signal any_level  : std_logic;

    signal show_sec   : std_logic;
    signal set_time   : std_logic;
    signal set_alarm  : std_logic;
    signal armed      : std_logic;
    signal normal     : std_logic;

    signal quit_lock  : std_logic := '0';
    signal adj_en     : std_logic;
    signal t_step     : std_logic_vector(3 downto 0);
    signal a_step     : std_logic_vector(3 downto 0);
    signal temp_req   : std_logic;

    signal hh         : natural range 0 to 23;
    signal mm         : natural range 0 to 59;
    signal ss         : natural range 0 to 59;
    signal sec_evt    : std_logic;
    signal min_evt    : std_logic;
    signal al_h       : natural range 0 to 23;
    signal al_m       : natural range 0 to 59;
    signal ringing    : std_logic;

    signal buzz       : std_logic;
    signal beep       : std_logic;
    signal heartbeat  : std_logic := '0';
    signal led_status : std_logic_vector(3 downto 0);
    signal led_blink  : std_logic_vector(3 downto 0);

    signal temp_c     : natural range 0 to 99;
    signal temp_show  : std_logic := '0';
    signal temp_cnt   : natural range 0 to TEMP_CYCLES - 1 := 0;

    signal val_l      : natural range 0 to 99;
    signal val_r      : natural range 0 to 99;
    signal sym_r      : std_logic;
    signal bcd_l      : bcd2_t;
    signal bcd_r      : bcd2_t;
    signal dig_r0     : bcd_t;
    signal dig_r1     : bcd_t;

begin

    -- Reset: asynchron anfordern (ck_rst aktiv Low), synchron freigeben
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

    ------------------------------------------------------------------ Taster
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

    any_press <= press(0) or press(1) or press(2) or press(3);
    any_level <= level(0) or level(1) or level(2) or level(3);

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

    ------------------------------------------------------------------ Uhr und Wecker
    u_time : entity work.time_core
        generic map (CLK_HZ => CLK_HZ)
        port map (
            clk   => CLK100MHZ,
            rst   => rst,
            set_i => set_time,
            inc_h => t_step(0),
            dec_h => t_step(1),
            inc_m => t_step(2),
            dec_m => t_step(3),
            hh    => hh,
            mm    => mm,
            ss    => ss,
            sec_o => sec_evt,
            min_o => min_evt
        );

    u_alarm : entity work.alarm_ctrl
        generic map (CLK_HZ => CLK_HZ, RING_SEC => RING_SEC)
        port map (
            clk       => CLK100MHZ,
            rst       => rst,
            set_i     => set_alarm,
            inc_h     => a_step(0),
            dec_h     => a_step(1),
            inc_m     => a_step(2),
            dec_m     => a_step(3),
            armed_i   => armed,
            quit_i    => any_press,
            min_i     => min_evt,
            hh_i      => hh,
            mm_i      => mm,
            al_h      => al_h,
            al_m      => al_m,
            ringing_o => ringing
        );

    u_buzzer : entity work.buzzer
        generic map (CLK_HZ => CLK_HZ, TONE_HZ => TONE_HZ)
        port map (clk => CLK100MHZ, rst => rst, en => ringing, buzz_o => buzz, beep_o => beep);

    buzzer_o <= buzz;

    ------------------------------------------------------------------ Temperatur
    u_temp : entity work.temp_sensor
        generic map (CLK_HZ => CLK_HZ)
        port map (clk => CLK100MHZ, rst => rst, temp_o => temp_c);

    process (CLK100MHZ)
    begin
        if rising_edge(CLK100MHZ) then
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
        end if;
    end process;

    ------------------------------------------------------------------ LEDs
    process (CLK100MHZ)
    begin
        if rising_edge(CLK100MHZ) then
            if rst = '1' then
                heartbeat <= '0';
            elsif sec_evt = '1' then
                heartbeat <= not heartbeat;
            end if;
        end if;
    end process;

    led_status <= heartbeat & set_alarm & set_time & armed;
    led_blink  <= beep & beep & beep & beep;
    led        <= led_blink when ringing = '1' else led_status;

    ------------------------------------------------------------------ Anzeige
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

    display_r : entity work.ssd_driver
        generic map (CLK_HZ => CLK_HZ, REFRESH_HZ => REFRESH_HZ)
        port map (
            clk    => CLK100MHZ,
            rst    => rst,
            digit0 => dig_r0,
            digit1 => dig_r1,
            seg    => seg_r,
            dsel   => dsel_r
        );

    display_l : entity work.ssd_driver
        generic map (CLK_HZ => CLK_HZ, REFRESH_HZ => REFRESH_HZ)
        port map (
            clk    => CLK100MHZ,
            rst    => rst,
            digit0 => bcd_l.ones,
            digit1 => bcd_l.tens,
            seg    => seg_l,
            dsel   => dsel_l
        );

end architecture rtl;
