<#
Cria (ou remove) uma tarefa do Windows que publica o portfolio sozinha.
Uso:
  .\agendar_publicacao.ps1                 -> a cada 30 minutos, enquanto o PC estiver ligado
  .\agendar_publicacao.ps1 -Minutos 10     -> a cada 10 minutos
  .\agendar_publicacao.ps1 -Remover        -> apaga a tarefa
A tarefa roda como o seu usuario (usa o login do GitHub ja salvo) e so envia se houver alteracoes.
#>
param([int]$Minutos = 30, [switch]$Remover)
$ErrorActionPreference = "Stop"
$nome = "Publicar_Portfolio_GitHub"

if ($Remover) { Unregister-ScheduledTask -TaskName $nome -Confirm:$false; Write-Host "Tarefa removida."; exit 0 }
if ($Minutos -lt 5) { Write-Host "Use no minimo 5 minutos." -ForegroundColor Red; exit 1 }

$script = Join-Path $PSScriptRoot "publicar.ps1"
if (-not (Test-Path $script)) { Write-Host "publicar.ps1 nao encontrado." -ForegroundColor Red; exit 1 }

$acao = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$script`" -Silencioso" -WorkingDirectory $PSScriptRoot
$gatilho = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes $Minutos)
$cfg = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 10)
Register-ScheduledTask -TaskName $nome -Action $acao -Trigger $gatilho -Settings $cfg -Description "Commit e push automaticos do portfolio" -Force | Out-Null
Write-Host "Tarefa '$nome' criada: roda a cada $Minutos minutos. Log em publicar.log (nesta pasta)." -ForegroundColor Green
