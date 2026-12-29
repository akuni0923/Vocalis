# PowerShell 7. No certificate is installed into the system trust store.
$ErrorActionPreference='Stop'
Set-Location (Join-Path $PSScriptRoot '..')
$env:PYTHONUTF8='1'
$k=[System.Security.Cryptography.RSA]::Create(2048)
$req=[System.Security.Cryptography.X509Certificates.CertificateRequest]::new('CN=localhost',$k,[System.Security.Cryptography.HashAlgorithmName]::SHA256,[System.Security.Cryptography.RSASignaturePadding]::Pkcs1)
$san=[System.Security.Cryptography.X509Certificates.SubjectAlternativeNameBuilder]::new()
$san.AddIpAddress([ipaddress]::Loopback)
$req.CertificateExtensions.Add($san.Build())
$cert=$req.CreateSelfSigned([datetimeoffset]::Now.AddMinutes(-1),[datetimeoffset]::Now.AddHours(1))
try {
    $cert.ExportCertificatePem() | Set-Content .tools/test-cert.pem
    $k.ExportPkcs8PrivateKeyPem() | Set-Content .tools/test-key.pem
    .venv/Scripts/python.exe -m backend.tests.tls
    if ($LASTEXITCODE -ne 0) { throw 'TLS test failed' }
} finally {
    $k.Dispose()
    $cert.Dispose()
    Remove-Item -LiteralPath .tools/test-key.pem,.tools/test-cert.pem -ErrorAction SilentlyContinue
}
