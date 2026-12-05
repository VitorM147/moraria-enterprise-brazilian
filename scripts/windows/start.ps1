# Sobe o Paperclip e o escritório dentro do WSL e abre o escritório no navegador do Windows.
# Uso (PowerShell): powershell -ExecutionPolicy Bypass -File scripts\windows\start.ps1
$ErrorActionPreference = 'Stop'
$repo = if ($env:AVS_WSL_REPO) { $env:AVS_WSL_REPO } else { '~/avs' }
wsl -e bash -lc "cd $repo && bash scripts/start.sh"
if ($LASTEXITCODE -ne 0) { Write-Error 'Paperclip não subiu. Veja a mensagem acima (o doctor recusa se houver chave de API paga).'; exit $LASTEXITCODE }
$job = Start-Job { param($r) wsl -e bash -lc "cd $r && python3 -m avs office --port 8780" } -ArgumentList $repo
Start-Sleep -Seconds 3
$out = Receive-Job $job -Keep | Out-String
$url = [regex]::Match($out, 'http://127\.0\.0\.1:8780/\?t=\S+').Value
if (-not $url) { Write-Error "Escritório não respondeu: $out"; exit 1 }
Start-Process $url
Write-Host 'Escritório aberto. Feche esta janela para parar o escritório (o Paperclip continua no WSL).'
Wait-Job $job | Out-Null
