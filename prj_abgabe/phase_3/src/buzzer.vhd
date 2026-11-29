----------------------------------------------------------------------------------
-- Projekt      : Labor 7-Segment-Anzeige, Phase III
-- Modul        : buzzer
-- Beschreibung : Rechteckton TONE_HZ fuer einen passiven Piezo, im Takt
--                BEEP_HZ ein- und ausgeschaltet (je halbe Periode)
--                beep_o liefert den Piep-Takt fuer das LED-Blinken
----------------------------------------------------------------------------------

library ieee;
use ieee.std_logic_1164.all;

use work.clock_pkg.all;

entity buzzer is
    generic (
        CLK_HZ  : positive := 100_000_000;
        TONE_HZ : positive := 1000;
        BEEP_HZ : positive := 2
    );
    port (
        clk    : in  std_logic;
        rst    : in  std_logic;
        en     : in  std_logic;
        buzz_o : out std_logic;
        beep_o : out std_logic
    );
end entity buzzer;

architecture rtl of buzzer is
    constant TONE_DIV : positive := max_nat(1, CLK_HZ / (2 * TONE_HZ));
    constant BEEP_DIV : positive := max_nat(1, CLK_HZ / (2 * BEEP_HZ));

    signal idle      : std_logic;
    signal tone_tick : std_logic;
    signal beep_tick : std_logic;
    signal tone      : std_logic := '0';
    signal beep      : std_logic := '1';
    signal buzz      : std_logic := '0';
begin

    idle <= not en;

    -- beide Teiler starten mit dem Klingeln neu: erster Piep sofort, volle Laenge
    u_tone : entity work.tick_gen
        generic map (DIV => TONE_DIV)
        port map (clk => clk, rst => rst, clr => idle, tick => tone_tick);

    u_beep : entity work.tick_gen
        generic map (DIV => BEEP_DIV)
        port map (clk => clk, rst => rst, clr => idle, tick => beep_tick);

    process (clk)
    begin
        if rising_edge(clk) then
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
        end if;
    end process;

    buzz_o <= buzz;
    beep_o <= beep and en;

end architecture rtl;
