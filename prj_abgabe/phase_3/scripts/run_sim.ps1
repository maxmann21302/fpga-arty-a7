param([string]$Ghdl = 'ghdl', [switch]$Wave)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$build = Join-Path $root 'sim/build'
New-Item -ItemType Directory -Force $build | Out-Null
$sources = @('clock_pkg', 'tick_gen', 'seg7_decoder', 'ssd_driver', 'btn_debounce', 'btn_repeat',
             'time_core', 'alarm_ctrl', 'buzzer', 'temp_sensor', 'phase3_top') | ForEach-Object { "$root/src/$_.vhd" }
Push-Location $build
try {
    & $Ghdl -a --std=08 @sources "$root/sim/xadc_model.vhd" "$root/sim/tb_phase3_top.vhd"
    if ($LASTEXITCODE -ne 0) { throw 'VHDL-Analyse fehlgeschlagen' }
    # Wellenform nur auf Wunsch: mehrere simulierte Minuten ergeben grosse Dateien
    $simArgs = @('--assert-level=error')
    if ($Wave) { $simArgs += '--wave=simulation.ghw' }
    & $Ghdl --elab-run --std=08 tb_phase3_top @simArgs
    if ($LASTEXITCODE -ne 0) { throw 'Simulation fehlgeschlagen' }
} finally {
    Pop-Location
}
