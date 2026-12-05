# Diagnóstico somente leitura do PC Windows. Não altera nada, não envia nada.
# Uso: powershell -ExecutionPolicy Bypass -File scripts\inspect-windows.ps1 > inspecao.txt
$ErrorActionPreference = "SilentlyContinue"
$os = Get-CimInstance Win32_OperatingSystem; $cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
$cs = Get-CimInstance Win32_ComputerSystem
"== Sistema";  "{0} build {1}" -f $os.Caption, $os.BuildNumber
"== CPU";      "{0} | {1} núcleos / {2} threads | Virtualização no firmware: {3}" -f $cpu.Name.Trim(), $cpu.NumberOfCores, $cpu.NumberOfLogicalProcessors, $cpu.VirtualizationFirmwareEnabled
"== RAM";      "{0:N1} GB total | {1:N1} GB livres" -f ($cs.TotalPhysicalMemory/1GB), ($os.FreePhysicalMemory/1MB)
"== Discos";   Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3" | ForEach-Object { "{0} {1:N0} GB livres de {2:N0} GB" -f $_.DeviceID, ($_.FreeSpace/1GB), ($_.Size/1GB) }
"== WSL";      wsl --status 2>&1 | Out-String; wsl -l -v 2>&1 | Out-String
"== Ferramentas no Windows"
foreach ($t in "git","gh","node","npm","python","docker","claude","codex","grok","tailscale") {
  $c = Get-Command $t -ErrorAction SilentlyContinue
  if ($c) { "{0,-10} {1}" -f $t, $c.Source } else { "{0,-10} (não encontrado)" -f $t }
}
"== Energia (o PC dorme? afeta a operação)"; powercfg /query SCHEME_CURRENT SUB_SLEEP STANDBYIDLE 2>&1 | Select-String "Índice|Index" | Out-String
"== Recomendação"
if ($cs.TotalPhysicalMemory/1GB -lt 8) { "RAM < 8 GB: rode só Paperclip + 1 agente de IA por vez." } else { "RAM suficiente para Paperclip + 3 CLIs de IA em sequência." }
