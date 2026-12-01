# ============================================================================
# Bússola Pública — inicia o n8n local já configurado para o projeto
#
# Como usar (a partir da raiz do projeto):
#   powershell -ExecutionPolicy Bypass -File .\n8n\iniciar_n8n.ps1
#
# Depois abra http://localhost:5678 no navegador.
# Deixe esta janela aberta: fechar a janela desliga o n8n.
# ============================================================================

# Raiz do projeto = pasta acima de n8n/
$raiz = Split-Path -Parent $PSScriptRoot

# Garante que node/n8n/python instalados recentemente sejam encontrados
$env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' +
            [Environment]::GetEnvironmentVariable('Path', 'User')

# Onde procurar o comando n8n instalado com "npm install -g n8n":
#   1) no PATH;  2) na pasta padrão do npm (AppData\Roaming\npm);  3) em %USERPROFILE%\npm-global
$candidatos = @(
    (Join-Path ([Environment]::GetFolderPath('ApplicationData')) 'npm\n8n.cmd'),
    (Join-Path $env:USERPROFILE 'npm-global\n8n.cmd')
)
$comandoN8n = (Get-Command n8n.cmd -ErrorAction SilentlyContinue).Source
if (-not $comandoN8n) {
    $comandoN8n = $candidatos | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $comandoN8n) {
    Write-Error 'n8n não encontrado. Instale com:  npm install -g n8n'
    exit 1
}

# Lê o TELEGRAM_CHAT_ID do .env (o workflow usa {{ $env.TELEGRAM_CHAT_ID }})
$arquivoEnv = Join-Path $raiz '.env'
if (Test-Path $arquivoEnv) {
    foreach ($linha in Get-Content $arquivoEnv) {
        if ($linha -match '^\s*TELEGRAM_CHAT_ID\s*=\s*(.*)$') {
            $env:TELEGRAM_CHAT_ID = $Matches[1].Trim()
        }
    }
}
if (-not $env:TELEGRAM_CHAT_ID) {
    Write-Warning 'TELEGRAM_CHAT_ID está vazio no .env: os alertas não terão para onde ir.'
}

# Pasta do projeto: o nó "Rodar pipeline" usa %BUSSOLA_RAIZ% para achar o main.py
$env:BUSSOLA_RAIZ = $raiz

# Fuso de Brasília para o agendamento das 06h
$env:GENERIC_TIMEZONE = 'America/Sao_Paulo'
$env:TZ = 'America/Sao_Paulo'

# n8n 2.x desliga o nó "Execute Command" por padrão; precisamos dele para rodar o Python
$env:NODES_EXCLUDE = '[]'

# Permite que o workflow leia variáveis de ambiente ($env.TELEGRAM_CHAT_ID)
$env:N8N_BLOCK_ENV_ACCESS_IN_NODE = 'false'

# Prefere IPv4: em redes sem IPv6, a conexão com api.telegram.org expira (ETIMEDOUT)
$env:NODE_OPTIONS = '--dns-result-order=ipv4first'

# Acentos corretos na saída do Python
$env:PYTHONIOENCODING = 'utf-8'

Write-Host "Projeto: $raiz"
Write-Host 'Abrindo o n8n em http://localhost:5678 ...'
& $comandoN8n start
