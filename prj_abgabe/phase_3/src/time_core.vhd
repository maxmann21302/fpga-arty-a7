----------------------------------------------------------------------------------
-- Projekt      : Labor 7-Segment-Anzeige, Phase III
-- Modul        : time_core
-- Beschreibung : Uhrwerk HH:MM:SS (24 h) mit eigenem Sekundenteiler
--                set_i = 1: Uhr steht, Sekunden 00, Vorteiler geloescht,
--                inc/dec stellen Stunden bzw. Minuten (Ueberlauf ohne Uebertrag)
----------------------------------------------------------------------------------

library ieee;
use ieee.std_logic_1164.all;

entity time_core is
    generic (
        CLK_HZ : positive := 100_000_000
    );
    port (
        clk   : in  std_logic;
        rst   : in  std_logic;
        set_i : in  std_logic;
        inc_h : in  std_logic;
        dec_h : in  std_logic;
        inc_m : in  std_logic;
        dec_m : in  std_logic;
        hh    : out natural range 0 to 23;
        mm    : out natural range 0 to 59;
        ss    : out natural range 0 to 59;
        sec_o : out std_logic;   -- Puls zusammen mit dem neuen Sekundenwert
        min_o : out std_logic    -- Puls zusammen mit dem neuen Minutenwert
    );
end entity time_core;

architecture rtl of time_core is
    signal run     : std_logic;
    signal tick    : std_logic;
    signal h       : natural range 0 to 23 := 0;
    signal m       : natural range 0 to 59 := 0;
    signal s       : natural range 0 to 59 := 0;
    signal sec_evt : std_logic := '0';
    signal min_evt : std_logic := '0';
begin

    run <= not set_i;

    -- clr beim Stellen: nach dem Loslassen beginnt eine volle erste Sekunde
    u_tick_sec : entity work.tick_gen
        generic map (DIV => CLK_HZ)
        port map (clk => clk, rst => rst, en => run, clr => set_i, tick => tick);

    process (clk)
    begin
        if rising_edge(clk) then
            sec_evt <= '0';
            min_evt <= '0';
            if rst = '1' then
                h <= 0;
                m <= 0;
                s <= 0;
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
            end if;
        end if;
    end process;

    hh    <= h;
    mm    <= m;
    ss    <= s;
    sec_o <= sec_evt;
    min_o <= min_evt;

end architecture rtl;
