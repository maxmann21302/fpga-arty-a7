----------------------------------------------------------------------------------
-- Projekt      : Labor 7-Segment-Anzeige, Phase III
-- Modul        : XADC (nur Simulation)
-- Beschreibung : Verhaltensmodell des XADC-DRP-Ports fuer GHDL/xsim.
--                Jeder Lesezugriff liefert nach 3 Takten DRDY und den
--                Temperaturcode SIM_CODE (2561 = 42 Grad C) in DO(15:4).
----------------------------------------------------------------------------------

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity XADC is
    generic (
        INIT_40 : bit_vector := X"0000";
        INIT_41 : bit_vector := X"0000";
        INIT_42 : bit_vector := X"0800"
    );
    port (
        ALM          : out std_logic_vector(7 downto 0);
        BUSY         : out std_ulogic;
        CHANNEL      : out std_logic_vector(4 downto 0);
        DO           : out std_logic_vector(15 downto 0);
        DRDY         : out std_ulogic;
        EOC          : out std_ulogic;
        EOS          : out std_ulogic;
        JTAGBUSY     : out std_ulogic;
        JTAGLOCKED   : out std_ulogic;
        JTAGMODIFIED : out std_ulogic;
        MUXADDR      : out std_logic_vector(4 downto 0);
        OT           : out std_ulogic;
        CONVST       : in  std_ulogic;
        CONVSTCLK    : in  std_ulogic;
        DADDR        : in  std_logic_vector(6 downto 0);
        DCLK         : in  std_ulogic;
        DEN          : in  std_ulogic;
        DI           : in  std_logic_vector(15 downto 0);
        DWE          : in  std_ulogic;
        RESET        : in  std_ulogic;
        VAUXN        : in  std_logic_vector(15 downto 0);
        VAUXP        : in  std_logic_vector(15 downto 0);
        VN           : in  std_ulogic;
        VP           : in  std_ulogic
    );
end entity XADC;

architecture model of XADC is
    constant SIM_CODE : natural := 2561;
    signal delay : natural range 0 to 3 := 0;
begin

    process (DCLK)
    begin
        if rising_edge(DCLK) then
            DRDY <= '0';
            if delay = 1 then
                DRDY  <= '1';
                delay <= 0;
            elsif delay > 1 then
                delay <= delay - 1;
            elsif DEN = '1' then
                assert DADDR = "0000000" and DWE = '0'
                    report "XADC model: only read of register 0x00 supported" severity failure;
                delay <= 3;
            end if;
        end if;
    end process;

    DO           <= std_logic_vector(to_unsigned(SIM_CODE, 12)) & "0000";
    ALM          <= (others => '0');
    BUSY         <= '0';
    CHANNEL      <= (others => '0');
    EOC          <= '0';
    EOS          <= '0';
    JTAGBUSY     <= '0';
    JTAGLOCKED   <= '0';
    JTAGMODIFIED <= '0';
    MUXADDR      <= (others => '0');
    OT           <= '0';

end architecture model;
