<#
  Publica a pasta das provas (com o Indice.html já gerado) num site privado no Cloudflare (Worker + ficheiros estáticos).
  - O site pede palavra-passe (Tools/site/worker.js). A palavra-passe fica guardada no Cloudflare como segredo
    (SITE_PASSWORD), nunca no código nem no Git. Sem ela, o site dá erro 503.
  - Ficheiros com mais de 25 MB (limite do Cloudflare) são recomprimidos com o ffmpeg só na cópia (vídeos .mp4).

  Primeira vez (numa janela do PowerShell, porque pede a palavra-passe):
    npx wrangler login
    powershell -File Tools\scripts\PublicarSite.ps1 -Pasta "C:\Users\pedro\OneDrive\Documentos\PAP_RIC" -NovaPalavraPasse
  Depois:
    powershell -File Tools\scripts\AutoTeste.ps1 -Pasta "C:\Users\pedro\OneDrive\Documentos\PAP_RIC"
    powershell -File Tools\scripts\GerarIndice.ps1 -Pasta "C:\Users\pedro\OneDrive\Documentos\PAP_RIC" -Projeto .
    powershell -File Tools\scripts\PublicarSite.ps1 -Pasta "C:\Users\pedro\OneDrive\Documentos\PAP_RIC"
#>
param(
    [Parameter(Mandatory = $true)][string]$Pasta,
    [switch]$NovaPalavraPasse
)

$ErrorActionPreference = 'Stop'
$Raiz = (Resolve-Path $Pasta).Path
$Site = Join-Path $PSScriptRoot '..\site'
$Wrangler = 'wrangler@4'
$LimiteBytes = 25MB

function Wr {   # avisos do npm no stderr não são erros: só conta o código de saída
    $ErrorActionPreference = 'Continue'
    & npx.cmd --yes $Wrangler @args 2>&1 | ForEach-Object { "$_" }; if ($LASTEXITCODE -ne 0) { throw "wrangler $($args -join ' ') falhou ($LASTEXITCODE)" } }
function WrTexto {
    $ErrorActionPreference = 'Continue'
    (& npx.cmd --yes $Wrangler @args 2>&1 | ForEach-Object { "$_" }) -join "`n"
}

if ((WrTexto whoami) -match 'not authenticated|You are not') { Write-Host 'Sem sessão no Cloudflare. Corre primeiro:  npx wrangler login'; exit 2 }
if (-not (Test-Path (Join-Path $Raiz 'Indice.html'))) { throw 'Falta o Indice.html: corre primeiro o Tools\scripts\GerarIndice.ps1.' }

# Pasta de preparação (fora do OneDrive e do Git): worker.js + feedback.js + wrangler.jsonc + public\
$Prep = Join-Path $env:LOCALAPPDATA 'SitePAP'
$Pub = Join-Path $Prep 'public'
New-Item -ItemType Directory -Force $Pub | Out-Null
Copy-Item (Join-Path $Site 'worker.js'), (Join-Path $Site 'feedback.js'), (Join-Path $Site 'wrangler.jsonc') -Destination $Prep -Force

if ($NovaPalavraPasse) {
    $s1 = Read-Host 'Palavra-passe do site' -AsSecureString
    $pw = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s1))
    if ($pw.Length -lt 12) { throw 'A palavra-passe tem de ter pelo menos 12 caracteres (o site não limita tentativas).' }
    Push-Location $Prep
    try { $pw | & npx.cmd --yes $Wrangler secret put SITE_PASSWORD } finally { Pop-Location }
    if ($LASTEXITCODE -ne 0) { throw 'Não consegui guardar a palavra-passe.' }
    Remove-Variable pw
}

# Cópia espelho (só copia o que mudou). Fica de fora: _Entrada e ficheiros > 25 MB.
robocopy $Raiz $Pub /MIR /MAX:$LimiteBytes /XD _Entrada /XF desktop.ini Indice.html /XX /NJH /NJS /NP /NFL /NDL | Out-Null
if ($LASTEXITCODE -ge 8) { throw "robocopy falhou ($LASTEXITCODE)" }
Copy-Item -LiteralPath (Join-Path $Raiz 'Indice.html') -Destination (Join-Path $Pub 'index.html') -Force

# Vídeos grandes: recomprimidos (720p) só na cópia; o resto fica só na pasta original.
$ffmpeg = (Get-Command ffmpeg -ErrorAction SilentlyContinue).Source
Get-ChildItem -LiteralPath $Raiz -Recurse -File | Where-Object { $_.Length -gt $LimiteBytes -and $_.FullName -notmatch '\\_Entrada\\' } | ForEach-Object {
    $rel = $_.FullName.Substring($Raiz.Length + 1)
    $dest = Join-Path $Pub $rel
    if ($_.Extension -ne '.mp4' -or -not $ffmpeg) { Write-Host "Fica de fora (grande demais): $rel"; return }
    if ((Test-Path -LiteralPath $dest) -and (Get-Item -LiteralPath $dest).LastWriteTime -ge $_.LastWriteTime) { return }
    New-Item -ItemType Directory -Force (Split-Path $dest) | Out-Null
    foreach ($crf in 28, 32, 36) {
        & $ffmpeg -y -loglevel error -i $_.FullName -vf "scale=-2:'min(720,ih)'" -c:v libx264 -preset slow -crf $crf -c:a aac -b:a 96k -movflags +faststart $dest
        if ((Get-Item -LiteralPath $dest).Length -le $LimiteBytes) { break }
    }
    if ((Get-Item -LiteralPath $dest).Length -gt $LimiteBytes) { Remove-Item -LiteralPath $dest; Write-Host "Fica de fora (não coube): $rel" }
    else { Write-Host "Recomprimido para o site: $rel" }
}

Push-Location $Prep
try { Wr deploy } finally { Pop-Location }
Write-Host 'Site atualizado (o endereço aparece acima, termina em .workers.dev).'
