----------------------------------------------------------------------------------
-- Projekt      : Labor 7-Segment-Anzeige, Phase III
-- Modul        : temp_sensor
-- Beschreibung : Chiptemperatur ueber das XADC-Primitive (UG480)
--                XADC wandelt dauerhaft Kanal 0 (Temperatursensor);
--                ein DRP-Leseautomat holt alle 250 ms Register 0x00
--                und rechnet den 12-Bit-Code in ganze Grad Celsius um.
----------------------------------------------------------------------------------

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

use work.clock_pkg.all;

entity temp_sensor is
    generic (
        CLK_HZ : positive := 100_000_000
    );
    port (
        clk    : in  std_logic;
        rst    : in  std_logic;
        temp_o : out natural range 0 to 99
    );
end entity temp_sensor;

architecture rtl of temp_sensor is

    -- Vivado bindet das UNISIM-Primitive, GHDL das Modell sim/xadc_model.vhd
    component XADC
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
    end component;

    constant POLL_DIV : positive := max_nat(1, CLK_HZ / 4);
    constant ADDR_TEMP : std_logic_vector(6 downto 0) := "0000000";
    constant ZERO16    : std_logic_vector(15 downto 0) := (others => '0');

    type state_t is (S_IDLE, S_READ, S_WAIT);

    signal state : state_t := S_IDLE;
    signal poll  : std_logic;
    signal den   : std_logic;
    signal drdy  : std_logic;
    signal dout  : std_logic_vector(15 downto 0);
    signal temp  : natural range 0 to 99 := 0;

begin

    u_poll : entity work.tick_gen
        generic map (DIV => POLL_DIV)
        port map (clk => clk, rst => rst, tick => poll);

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

    process (clk)
    begin
        if rising_edge(clk) then
            if rst = '1' then
                state <= S_IDLE;
                temp  <= 0;
            else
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
            end if;
        end if;
    end process;

    den <= '1' when state = S_READ else '0';

    temp_o <= temp;

end architecture rtl;
