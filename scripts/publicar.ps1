<#
Publica o portfolio no GitHub Pages: commit de tudo o que mudou e push para a main.
Uso: clique duas vezes em publicar.bat, ou no PowerShell: .\publicar.ps1 "mensagem opcional"
Modo automatico (sem perguntas, com log em publicar.log): .\publicar.ps1 -Silencioso
#>
param([string]$Mensagem = "", [switch]$Silencioso)
$ErrorActionPreference = "Stop"

function Pausa { if (-not $Silencioso) { Read-Host "Pressione Enter para fechar" | Out-Null } }
function Registrar($t) { if ($Silencioso) { Add-Content -Path (Join-Path $PSScriptRoot "publicar.log") -Value ("{0}  {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $t) } }
function Falhar($texto) { Write-Host "ERRO: $texto" -ForegroundColor Red; Registrar "ERRO: $texto"; Pausa; exit 1 }

# 1) Localiza o git (PATH ou instalacao padrao)
$git = (Get-Command git -ErrorAction SilentlyContinue).Source
if (-not $git) {
    foreach ($c in @("C:\Program Files\Git\cmd\git.exe", "C:\Program Files (x86)\Git\cmd\git.exe")) { if (Test-Path $c) { $git = $c; break } }
}
if (-not $git) { Falhar "Git nao encontrado. Instale com: winget install --id Git.Git -e" }

# 2) Vai para a raiz do repositorio (pasta acima de scripts)
$raiz = Split-Path -Parent $PSScriptRoot
Set-Location -Path $raiz
if (-not (Test-Path ".git")) { Falhar "Esta pasta nao e um repositorio git: $raiz" }

# 3) Confere se ha o que publicar
$mudancas = & $git status --porcelain
if (-not $mudancas) { Write-Host "Nada para publicar: nenhuma alteracao." -ForegroundColor Yellow; Pausa; exit 0 }
Write-Host "Alteracoes encontradas:" -ForegroundColor Cyan
$mudancas | Select-Object -First 15
if (@($mudancas).Count -gt 15) { Write-Host "... e mais $(@($mudancas).Count - 15) arquivo(s)" }

# 4) Trava de seguranca: nunca publicar arquivos sensiveis
$proibidos = $mudancas | Where-Object { $_ -match '(\.env|_diag_ssh|\.pem|\.key|senha|token)' }
if ($proibidos) { Falhar "Arquivo suspeito na lista (nome sugere segredo). Revise antes de publicar:`n$($proibidos -join "`n")" }

# 5) Commit e push
if (-not $Mensagem) { $Mensagem = "Atualizacao do portfolio " + (Get-Date -Format "yyyy-MM-dd HH:mm") }
& $git add -A
if ($LASTEXITCODE -ne 0) { Falhar "git add falhou." }
& $git commit -m $Mensagem
if ($LASTEXITCODE -ne 0) { Falhar "git commit falhou." }
& $git push
if ($LASTEXITCODE -ne 0) { Falhar "git push falhou. Se pedir login, autorize no navegador e rode de novo." }

Write-Host "`nPublicado. O site atualiza em 1 a 2 minutos:" -ForegroundColor Green
Write-Host "https://danielporteirinha-design.github.io/portfolio-modulos-dados/"
Registrar "Publicado: $Mensagem"
Pausa
