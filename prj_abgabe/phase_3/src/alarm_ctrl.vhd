----------------------------------------------------------------------------------
-- Projekt      : Labor 7-Segment-Anzeige, Phase III
-- Modul        : alarm_ctrl
-- Beschreibung : Weckzeit-Register (Reset 07:00) und Wecker-Automat
--                AUS -> BEREIT (SW3) -> KLINGELT (Minutenwechsel auf Weckzeit)
--                KLINGELT -> BEREIT: Taste oder nach RING_SEC Sekunden
--                SW3 = 0 fuehrt aus jedem Zustand nach AUS
----------------------------------------------------------------------------------

library ieee;
use ieee.std_logic_1164.all;

entity alarm_ctrl is
    generic (
        CLK_HZ   : positive := 100_000_000;
        RING_SEC : positive := 60
    );
    port (
        clk       : in  std_logic;
        rst       : in  std_logic;
        set_i     : in  std_logic;
        inc_h     : in  std_logic;
        dec_h     : in  std_logic;
        inc_m     : in  std_logic;
        dec_m     : in  std_logic;
        armed_i   : in  std_logic;
        quit_i    : in  std_logic;
        min_i     : in  std_logic;
        hh_i      : in  natural range 0 to 23;
        mm_i      : in  natural range 0 to 59;
        al_h      : out natural range 0 to 23;
        al_m      : out natural range 0 to 59;
        ringing_o : out std_logic
    );
end entity alarm_ctrl;

architecture rtl of alarm_ctrl is
    type state_t is (S_OFF, S_ARMED, S_RING);

    signal state    : state_t := S_OFF;
    signal ah       : natural range 0 to 23 := 7;
    signal am       : natural range 0 to 59 := 0;
    signal ring_clr  : std_logic;
    signal ring_tick : std_logic;
    signal ring_cnt  : natural range 0 to RING_SEC - 1 := 0;
begin

    -- freilaufend ab Klingelbeginn, unabhaengig vom (evtl. angehaltenen) Uhrwerk
    ring_clr <= '0' when state = S_RING else '1';

    u_ring_sec : entity work.tick_gen
        generic map (DIV => CLK_HZ)
        port map (clk => clk, rst => rst, clr => ring_clr, tick => ring_tick);

    process (clk)
    begin
        if rising_edge(clk) then
            if rst = '1' then
                ah <= 7;
                am <= 0;
            elsif set_i = '1' then
                if inc_h = '1' then
                    if ah = 23 then ah <= 0; else ah <= ah + 1; end if;
                elsif dec_h = '1' then
                    if ah = 0 then ah <= 23; else ah <= ah - 1; end if;
                end if;
                if inc_m = '1' then
                    if am = 59 then am <= 0; else am <= am + 1; end if;
                elsif dec_m = '1' then
                    if am = 0 then am <= 59; else am <= am - 1; end if;
                end if;
            end if;
        end if;
    end process;

    process (clk)
    begin
        if rising_edge(clk) then
            if rst = '1' then
                state    <= S_OFF;
                ring_cnt <= 0;
            else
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
            end if;
        end if;
    end process;

    al_h      <= ah;
    al_m      <= am;
    ringing_o <= '1' when state = S_RING else '0';

end architecture rtl;
