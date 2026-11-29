----------------------------------------------------------------------------------
-- Projekt      : Labor 7-Segment-Anzeige, Phase III
-- Modul        : btn_repeat
-- Beschreibung : Auto-Repeat: Druck = sofort ein Schritt; wird die Taste
--                gehalten, folgt nach DELAY_CYCLES ein Schritt und danach
--                alle PERIOD_CYCLES ein weiterer
----------------------------------------------------------------------------------

library ieee;
use ieee.std_logic_1164.all;

use work.clock_pkg.all;

entity btn_repeat is
    generic (
        DELAY_CYCLES  : positive := 50_000_000;
        PERIOD_CYCLES : positive := 20_000_000
    );
    port (
        clk     : in  std_logic;
        rst     : in  std_logic;
        press_i : in  std_logic;
        level_i : in  std_logic;
        step_o  : out std_logic
    );
end entity btn_repeat;

architecture rtl of btn_repeat is
    constant CNT_MAX : positive := max_nat(DELAY_CYCLES, PERIOD_CYCLES);

    signal cnt    : natural range 0 to CNT_MAX - 1 := 0;
    signal repeat : std_logic := '0';
    signal step   : std_logic := '0';
begin

    process (clk)
    begin
        if rising_edge(clk) then
            step <= '0';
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
        end if;
    end process;

    step_o <= step;

end architecture rtl;
