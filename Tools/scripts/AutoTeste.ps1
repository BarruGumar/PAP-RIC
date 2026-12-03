<#
  Corre os testes do RIC (pytest) e guarda o resultado na pasta das provas, para o site mostrar.
  Grava <Pasta>\Provas\AutoTeste\AAAA-MM-DD\pytest.log, que termina com a linha
  "RESULTADO: N PASS, M FAIL" (é essa linha que o GerarIndice.ps1 lê). Correr outra vez no mesmo dia substitui o log.

  Uso (na pasta do projeto):
    powershell -File Tools\scripts\AutoTeste.ps1 -Pasta "C:\Users\pedro\OneDrive\Documentos\PAP_RIC"

  Só grava o texto do pytest: nada de ric-data, .env ou áudio.
#>
param(
    [Parameter(Mandatory = $true)][string]$Pasta,
    [string]$Projeto = ''
)

$ErrorActionPreference = 'Stop'
if (-not $Projeto) { $Projeto = Join-Path $PSScriptRoot '..\..' }   # no PS 5.1 o $PSScriptRoot ainda está vazio no param()
$Raiz = (Resolve-Path $Pasta).Path
$Projeto = (Resolve-Path $Projeto).Path
$Hoje = Get-Date -Format 'yyyy-MM-dd'
$Destino = Join-Path $Raiz "Provas\AutoTeste\$Hoje"
New-Item -ItemType Directory -Force $Destino | Out-Null

# O pytest escreve em UTF-8; sem isto o PowerShell 5.1 estraga os acentos.
$encAntes = [Console]::OutputEncoding
[Console]::OutputEncoding = New-Object Text.UTF8Encoding($false)
$env:PYTHONIOENCODING = 'utf-8'
Push-Location $Projeto
try {
    $ErrorActionPreference = 'Continue'   # avisos no stderr não são erros: conta o resumo do pytest
    $saida = & py -m pytest tests/ -q -p no:cacheprovider 2>&1 | ForEach-Object { "$_" }
    $codigo = $LASTEXITCODE
    $commit = (& git rev-parse --short HEAD 2>$null)
} finally {
    $ErrorActionPreference = 'Stop'
    Pop-Location
    [Console]::OutputEncoding = $encAntes
}

# Resumo do pytest, ex.: "2 failed, 158 passed in 7.9s" (erros de recolha contam como FAIL).
$resumo = $saida | Where-Object { $_ -match '\d+ (passed|failed|error)' } | Select-Object -Last 1
$conta = { param($tipo) if ($resumo -match "(\d+) $tipo") { [int]$Matches[1] } else { 0 } }
$pass = & $conta 'passed'
$fail = (& $conta 'failed') + (& $conta 'errors?')
if (-not $resumo -or ($codigo -ne 0 -and $fail -eq 0)) { $fail = [Math]::Max($fail, 1) }   # pytest nem chegou a correr

$linhas = @(
    "Auto-teste do RIC — $(Get-Date -Format 'yyyy-MM-dd HH:mm')",
    "Commit: $commit",
    'Comando: py -m pytest tests/ -q',
    ''
) + $saida + @('', "RESULTADO: $pass PASS, $fail FAIL")
$log = Join-Path $Destino 'pytest.log'
[IO.File]::WriteAllLines($log, [string[]]$linhas, (New-Object Text.UTF8Encoding($false)))
Write-Host "RESULTADO: $pass PASS, $fail FAIL  ->  $log"
if ($fail -gt 0) { exit 1 }
