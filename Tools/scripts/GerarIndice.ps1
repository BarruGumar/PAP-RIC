<#
  Gera o Indice.html (o site das provas) a partir das pastas do projeto.
  O aspeto está em Tools/site/indice_modelo.html; aqui só se juntam os dados (JSON) e se mete no lugar de /*DADOS*/.

  Uso:
    powershell -File Tools\scripts\GerarIndice.ps1 -Pasta "C:\Users\pedro\OneDrive\Documentos\PAP_RIC" -Projeto .

  -Pasta    pasta das provas (pode estar no OneDrive). Contém:
              agenda.txt               uma linha por evento (criado com um exemplo se não existir)
              funcionalidades.json     lista das funcionalidades (ver exemplos/)
              Provas\Fotos\AAAA-MM-DD_HH-mm_Nome.png
              Provas\Videos\<pasta da funcionalidade>\AAAA-MM-DD_HH-mm_Nome_Limpo.mp4 (ou _Debug.mp4)
              Provas\AutoTeste\AAAA-MM-DD\*.log   (opcional: linha "RESULTADO: N PASS, M FAIL")
              Provas\novidades.txt     (opcional) AAAA-MM-DD HH:mm | commit | resumo
  -Projeto  repositório git (commits) com docs\relatorio\diario\*.md, docs\relatorio\decisoes.md
            e docs\PLANEAMENTO.md (subfases e estado de cada etapa)
#>
param(
    [Parameter(Mandatory = $true)][string]$Pasta,
    [string]$Projeto = (Get-Location).Path
)

$ErrorActionPreference = 'Stop'
$Raiz = (Resolve-Path $Pasta).Path
$Projeto = (Resolve-Path $Projeto).Path
$Provas = Join-Path $Raiz 'Provas'
$Modelo = Join-Path $PSScriptRoot '..\site\indice_modelo.html'

function Rel([string]$full) { ($full.Substring($Raiz.Length + 1)) -replace '\\', '/' }
function Href([string]$full) { ((Rel $full).Split('/') | ForEach-Object { [Uri]::EscapeDataString($_) }) -join '/' }

# Funcionalidades (uma página por funcionalidade no separador Funcionalidades)
$Funcionalidades = @()
$fj = Join-Path $Raiz 'funcionalidades.json'
if (Test-Path $fj) { $Funcionalidades = @((Get-Content $fj -Raw -Encoding UTF8 | ConvertFrom-Json) | ForEach-Object { $_ }) }

# Agenda
$agendaTxt = Join-Path $Raiz 'agenda.txt'
if (-not (Test-Path $agendaTxt)) {
    $modeloAgenda = @(
        '# Agenda da PAP: uma linha por evento. Edita no Bloco de Notas e guarda.',
        '# Formato:   AAAA-MM-DD | texto                (um dia)',
        '#            AAAA-MM-DD..AAAA-MM-DD | texto    (fase com vários dias)',
        '# Começa o texto com ! para marcar uma ENTREGA ou prazo (fica a vermelho).',
        '',
        "$(Get-Date -Format 'yyyy-MM-dd') | Início do site de provas"
    )
    [IO.File]::WriteAllLines($agendaTxt, $modeloAgenda, (New-Object Text.UTF8Encoding($true)))
}
$agenda = New-Object System.Collections.ArrayList
foreach ($l in (Get-Content $agendaTxt -Encoding UTF8)) {
    if ($l -match '^\s*(\d{4}-\d{2}-\d{2})(?:\s*\.\.\s*(\d{4}-\d{2}-\d{2}))?\s*\|\s*(.+?)\s*$') {
        $de = $Matches[1]; $ate = $Matches[2]; $txt = $Matches[3]
        $tipo = 'evento'
        if ($ate) { $tipo = 'fase' } else { $ate = $de }
        if ($txt.StartsWith('!')) { $tipo = 'entrega'; $txt = $txt.Substring(1).Trim() }
        [void]$agenda.Add([ordered]@{ de = $de; ate = $ate; texto = $txt; tipo = $tipo })
    }
}

# Tudo junto por dia
$dias = @{}
function Dia([string]$d) {
    if (-not $dias.ContainsKey($d)) {
        $dias[$d] = @{ videos = (New-Object System.Collections.ArrayList); fotos = (New-Object System.Collections.ArrayList)
                       commits = (New-Object System.Collections.ArrayList); novidades = (New-Object System.Collections.ArrayList); logs = @() }
    }
    $dias[$d]
}
Get-ChildItem (Join-Path $Provas 'Videos') -Recurse -File -ErrorAction SilentlyContinue | Sort-Object Name | ForEach-Object {
    if ($_.Name -match '^(\d{4}-\d{2}-\d{2})') {
        $tipo = ''
        if ($_.BaseName -match '_(Limpo|Debug)$') { $tipo = $Matches[1] }
        [void](Dia $Matches[1]).videos.Add([ordered]@{ href = (Href $_.FullName); nome = $_.Name; parte = $_.Directory.Name; tipo = $tipo })
    }
}
Get-ChildItem (Join-Path $Provas 'Fotos') -File -ErrorAction SilentlyContinue | Sort-Object Name | ForEach-Object {
    if ($_.Name -match '^(\d{4}-\d{2}-\d{2})') { [void](Dia $Matches[1]).fotos.Add([ordered]@{ href = (Href $_.FullName); nome = $_.Name }) }
}
Get-ChildItem (Join-Path $Provas 'AutoTeste') -Directory -ErrorAction SilentlyContinue | ForEach-Object {
    $d = $_.Name
    Get-ChildItem $_.FullName -File | Sort-Object Name | ForEach-Object {
        if ($_.Extension -eq '.log') { (Dia $d).logs += $_ }
        else { [void](Dia $d).fotos.Add([ordered]@{ href = (Href $_.FullName); nome = $_.Name }) }
    }
}

# Commits (descrição e ficheiros mudados). O git escreve em UTF-8; sem isto o PowerShell 5.1 estraga os acentos.
if (Test-Path (Join-Path $Projeto '.git')) {
    $encAntes = [Console]::OutputEncoding
    [Console]::OutputEncoding = New-Object Text.UTF8Encoding($false)
    try {
        $log = git -C $Projeto -c i18n.logOutputEncoding=UTF-8 -c core.quotepath=false log --reverse --numstat --date=format:'%Y-%m-%d|%H:%M' `
            --format='%x1e%ad%x1f%h%x1f%s%x1f%b%x1d'
    } finally { [Console]::OutputEncoding = $encAntes }
    foreach ($bloco in (($log -join "`n") -split [char]0x1e)) {
        if (-not $bloco.Trim()) { continue }
        $cab, $resto = $bloco -split [char]0x1d, 2
        $c = $cab -split [char]0x1f
        if ($c.Count -lt 4) { continue }
        $dh = $c[0] -split '\|'
        $corpo = (($c[3] -split "`n") | Where-Object { $_ -notmatch '^Co-Authored-By:' }) -join "`n"
        $fich = New-Object System.Collections.ArrayList
        foreach ($l in ($resto -split "`n")) {
            if ($l -match '^(\d+|-)\t(\d+|-)\t(.+)$') { [void]$fich.Add([ordered]@{ f = $Matches[3]; a = $Matches[1]; r = $Matches[2] }) }
        }
        [void](Dia $dh[0]).commits.Add([ordered]@{ hora = $dh[1]; hash = $c[1]; assunto = $c[2]; corpo = $corpo.Trim(); ficheiros = @($fich) })
    }
}

# Diário: docs\relatorio\diario\*.md, uma secção "## AAAA-MM-DD ..." por dia
$diario = @{}
Get-ChildItem (Join-Path $Projeto 'docs\relatorio\diario') -Filter '*.md' -ErrorAction SilentlyContinue | ForEach-Object {
    $atual = $null; $buf = @()
    $juntar = {
        $texto = ($buf -join "`n").Trim()
        if ($diario.ContainsKey($atual)) { $diario[$atual] = $diario[$atual] + "`n`n" + $texto } else { $diario[$atual] = $texto }
    }
    foreach ($l in (Get-Content $_.FullName -Encoding UTF8)) {
        if ($l -match '^## (\d{4}-\d{2}-\d{2})') { if ($atual) { . $juntar }; $atual = $Matches[1]; $buf = @($l) }
        elseif ($atual -and $l -match '^---\s*$') { . $juntar; $atual = $null; $buf = @() }
        elseif ($atual) { $buf += $l }
    }
    if ($atual) { . $juntar }
}
foreach ($k in @($diario.Keys)) { [void](Dia $k) }

# Decisões: docs\relatorio\decisoes.md, "## D1 — título (AAAA-MM-DD)"
$decisoes = @{}
$fd = Join-Path $Projeto 'docs\relatorio\decisoes.md'
if (Test-Path $fd) {
    $atual = $null; $tit = ''; $buf = @()
    $fecha = { if ($atual) { if (-not $decisoes.ContainsKey($atual)) { $decisoes[$atual] = New-Object System.Collections.ArrayList }
                             [void]$decisoes[$atual].Add([ordered]@{ titulo = $tit; md = ($buf -join "`n").Trim() }) } }
    foreach ($l in (Get-Content $fd -Encoding UTF8)) {
        if ($l -match '^## (.+?)\s*\((\d{4}-\d{2}-\d{2})\)\s*$') { . $fecha; $atual = $Matches[2]; $tit = $Matches[1]; $buf = @() }
        elseif ($l -match '^(## |---|<!--)') { . $fecha; $atual = $null; $buf = @() }
        elseif ($atual) { $buf += $l }
    }
    . $fecha
    foreach ($k in @($decisoes.Keys)) { [void](Dia $k) }
}

# Novidades (resumo de cada sessão)
$novidades = Join-Path $Provas 'novidades.txt'
if (Test-Path $novidades) {
    Get-Content $novidades -Encoding UTF8 | Where-Object { $_ -match '^(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2})\s*\|\s*([^|]*?)\s*\|\s*(.+)$' } | ForEach-Object {
        [void](Dia $Matches[1]).novidades.Add([ordered]@{ hora = $Matches[2]; commit = $Matches[3]; texto = $Matches[4].Trim() })
    }
}

# Plano: subfases das 3 etapas, lidas das tabelas do docs\PLANEAMENTO.md ("| **1.1** | Foco | Estado |").
# Fonte única: muda-se o estado lá e o site acompanha (é o que os relatórios intercalares descrevem).
$plano = New-Object System.Collections.ArrayList
$fp = Join-Path $Projeto 'docs\PLANEAMENTO.md'
if (Test-Path $fp) {
    foreach ($l in (Get-Content $fp -Encoding UTF8)) {
        if ($l -match '^\|\s*\*\*(\d+)\.(\d+)\*\*\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*$') {
            [void]$plano.Add([ordered]@{ id = "$($Matches[1]).$($Matches[2])"; etapa = $Matches[1]; foco = $Matches[3]; estado = $Matches[4] })
        }
    }
}

$listaDias = New-Object System.Collections.ArrayList
foreach ($d in ($dias.Keys | Sort-Object -Descending)) {
    $x = $dias[$d]
    $teste = $null
    if ($x.logs.Count -gt 0) {
        $ult = $x.logs | Sort-Object Name | Select-Object -Last 1
        $r = Get-Content $ult.FullName -Encoding UTF8 | Select-String 'RESULTADO' | Select-Object -Last 1
        if ($r) {
            $t = ($r.Line -replace '^\s*RESULTADO:\s*', '').Trim()
            $teste = [ordered]@{ texto = $t; curto = ($t -replace '(\d+) PASS, (\d+) FAIL', '$1 / $2'); ok = ($t -match ' 0 FAIL'); href = (Href $ult.FullName) }
        }
    }
    $dec = @(); if ($decisoes.ContainsKey($d)) { $dec = @($decisoes[$d]) }
    [void]$listaDias.Add([ordered]@{ d = $d; novidades = @($x.novidades); teste = $teste; commits = @($x.commits)
                                     videos = @($x.videos); fotos = @($x.fotos); diario = $diario[$d]; decisoes = $dec })
}

$dados = [ordered]@{ gerado = (Get-Date -Format 'yyyy-MM-dd HH:mm'); dias = @($listaDias); agenda = @($agenda); funcionalidades = @($Funcionalidades); plano = @($plano) }
$json = (ConvertTo-Json -InputObject $dados -Depth 8 -Compress) -replace '</', '<\/'   # nunca fechar o <script> por engano
$html = [IO.File]::ReadAllText($Modelo, [Text.Encoding]::UTF8).Replace('/*DADOS*/', $json)
[IO.File]::WriteAllText((Join-Path $Raiz 'Indice.html'), $html, (New-Object Text.UTF8Encoding($false)))
Write-Host "Índice gerado: $(Join-Path $Raiz 'Indice.html')"
