param(
    [Parameter(Mandatory = $true)][string]$SamplesDirectory,
    [string]$Python = 'python',
    [string]$MySqlImage = 'mysql:8.4',
    [string]$BackendRepository = '',
    # Non-loopback address of a host-only adapter for the verified-TLS (--remote) test. Avoid LAN adapters.
    [string]$TlsAddress = ''
)
# SCRUM-127: real MySQL integration tests against a disposable container only. Never connects to
# Azure or any existing database. The container, certificates and temporary files are removed at the end.
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $BackendRepository) { $BackendRepository = Join-Path $here '..\..\..\pharmassist-backend' }
$name = 'pharmassist-import-it-' + [guid]::NewGuid().ToString('N').Substring(0, 12)
$work = Join-Path ([IO.Path]::GetTempPath()) $name
$database = 'pharmassist_it'
$migrations = 'V1__create_connection_check_table.sql', 'V2__create_core_medication_schema.sql',
    'V2_1__create_sample_medication_import.sql', 'V3__create_medication_section_coverage.sql',
    'V4__create_validation_record.sql'
$openssl = (Get-Command openssl -ErrorAction SilentlyContinue).Source
if (-not $openssl) { $openssl = Join-Path $env:ProgramFiles 'Git\mingw64\bin\openssl.exe' }
if (-not (Test-Path -LiteralPath $openssl)) { throw 'openssl is required to create the test certificates' }
if (-not $TlsAddress) {
    $TlsAddress = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object {
            $_.PrefixOrigin -eq 'Manual' -and $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' } |
        Select-Object -First 1).IPAddress
    if (-not $TlsAddress) { throw 'No host-only IPv4 address found; pass -TlsAddress' }
}

# Arguments for sh -c avoid embedded double quotes, which Windows PowerShell 5.1 does not pass intact.
# Native tools write progress to stderr. Windows PowerShell 5.1 turns that into errors under 'Stop',
# so native calls run with 'Continue' and are judged by their exit code.
function Invoke-Native([string]$Description, [scriptblock]$Command) {
    $ErrorActionPreference = 'Continue'
    & $Command *> $null
    if ($LASTEXITCODE -ne 0) { throw "$Description failed (exit $LASTEXITCODE)" }
}

function Invoke-Root([string]$Sql) {
    $ErrorActionPreference = 'Continue'
    $Sql | docker exec -i $name sh -c 'MYSQL_PWD=$MYSQL_ROOT_PASSWORD exec mysql --protocol=TCP -uroot -N'
    if ($LASTEXITCODE -ne 0) { throw 'MySQL statement failed' }
}

function Get-FreePort([Net.IPAddress]$Address) {
    $listener = [Net.Sockets.TcpListener]::new($Address, 0)
    $listener.Start(); $port = $listener.LocalEndpoint.Port; $listener.Stop(); return $port
}

$created = $false
$result = 1
try {
    New-Item -ItemType Directory -Path $work | Out-Null
    Set-Content -LiteralPath (Join-Path $work 'san.cnf') -Encoding ascii -Value "subjectAltName=IP:$TlsAddress"
    Push-Location $work
    try {
        foreach ($ca in 'ca', 'wrong-ca') {
            Invoke-Native "CA $ca" { & $openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj "/CN=pharmassist-it-$ca" -keyout "$ca-key.pem" -out "$ca.pem" }
        }
        Invoke-Native 'server key' { & $openssl req -newkey rsa:2048 -nodes -subj "/CN=$TlsAddress" -keyout server-key.pem -out server.csr }
        Invoke-Native 'server certificate' { & $openssl x509 -req -in server.csr -CA ca.pem -CAkey ca-key.pem -CAcreateserial -days 1 -extfile san.cnf -out server.pem }
    } finally { Pop-Location }

    $localPort = Get-FreePort ([Net.IPAddress]::Loopback)
    do { $tlsPort = Get-FreePort ([Net.IPAddress]::Parse($TlsAddress)) } while ($tlsPort -eq $localPort)
    $rootPassword = [guid]::NewGuid().ToString('N')
    $appPassword = [guid]::NewGuid().ToString('N')
    $created = $true
    Invoke-Native 'container start' {
        docker run -d --name $name --label pharmassist.purpose=scrum-127-it -e "MYSQL_ROOT_PASSWORD=$rootPassword" `
            -p "127.0.0.1:$($localPort):3306" -p "$($TlsAddress):$($tlsPort):3306" -v "${work}:/certs:ro" $MySqlImage `
            --ssl-ca=/certs/ca.pem --ssl-cert=/certs/server.pem --ssl-key=/certs/server-key.pem
    }
    $ready = $false
    for ($i = 0; $i -lt 90 -and -not $ready; $i++) {
        try {
            Invoke-Native 'ping' { docker exec $name sh -c 'MYSQL_PWD=$MYSQL_ROOT_PASSWORD exec mysqladmin --protocol=TCP -uroot ping' }
            $ready = $true
        } catch { Start-Sleep -Seconds 2 }
    }
    if (-not $ready) {
        $ErrorActionPreference = 'Continue'
        docker logs --tail 15 $name 2>&1 | ForEach-Object { "mysql: $_" }
        throw 'MySQL did not become ready'
    }

    Invoke-Root "CREATE DATABASE $database CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
    foreach ($file in $migrations) {
        $path = Join-Path $BackendRepository "src/main/resources/db/migration/$file"
        Invoke-Root ("USE $database;`n" + (Get-Content -Raw -Encoding UTF8 -LiteralPath $path))
    }
    # The importer needs no DELETE, ALTER or DDL privilege.
    Invoke-Root "CREATE USER 'importer'@'%' IDENTIFIED BY '$appPassword'; GRANT SELECT, INSERT, UPDATE ON $database.* TO 'importer'@'%';"

    $env:IMPORT_IT_PORT = $localPort
    $env:IMPORT_IT_TLS_PORT = $tlsPort
    $env:IMPORT_IT_TLS_HOST = $TlsAddress
    $env:IMPORT_IT_DATABASE = $database
    $env:IMPORT_IT_USER = 'importer'
    $env:IMPORT_IT_PASSWORD = $appPassword
    $env:IMPORT_IT_CA = Join-Path $work 'ca.pem'
    $env:IMPORT_IT_WRONG_CA = Join-Path $work 'wrong-ca.pem'
    $env:SCRUM119_SAMPLES_DIR = $SamplesDirectory
    $ErrorActionPreference = 'Continue'
    & $Python -B -m unittest discover -v -s $here -p 'test_import_*.py' 2>&1 | ForEach-Object { "$_" }
    $result = $LASTEXITCODE
    $ErrorActionPreference = 'Stop'
} finally {
    foreach ($variable in 'IMPORT_IT_PORT', 'IMPORT_IT_TLS_PORT', 'IMPORT_IT_TLS_HOST', 'IMPORT_IT_DATABASE',
        'IMPORT_IT_USER', 'IMPORT_IT_PASSWORD', 'IMPORT_IT_CA', 'IMPORT_IT_WRONG_CA') {
        Remove-Item "Env:$variable" -ErrorAction SilentlyContinue
    }
    if ($created) {
        $ErrorActionPreference = 'Continue'
        if (docker ps -a -q --filter "name=^$name$") { docker rm -f -v $name *> $null }
    }
    if (Test-Path -LiteralPath $work) { Remove-Item -LiteralPath $work -Recurse -Force }
}
if ($result -ne 0) { Write-Error "Integration tests failed (exit $result)"; exit 1 }
Write-Output 'MySQL integration tests passed.'
