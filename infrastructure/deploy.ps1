param(
    [Parameter(Mandatory = $true)][string]$Bucket,
    [Parameter(Mandatory = $true)][string]$CertificateArn,
    [Parameter(Mandatory = $true)][string]$Region,
    [switch]$EnableNetworkFirewall
)

$ErrorActionPreference = 'Stop'
if (-not (Get-Command aws -ErrorAction SilentlyContinue)) {
    throw 'Для развертывания установите AWS CLI и настройте аккаунт.'
}

# This script creates paid AWS resources. It is supplied for a future AWS account;
# it is not executed during this local laboratory work.
$revision = (Get-Date).ToUniversalTime().ToString('yyyyMMddHHmmss')
$prefix = "study-catalog/lab11/$revision"
$baseUrl = "https://s3.$Region.amazonaws.com/$Bucket/$prefix"
$firewall = if ($EnableNetworkFirewall) { 'true' } else { 'false' }

& aws sts get-caller-identity --region $Region
if ($LASTEXITCODE -ne 0) { throw 'Нет доступа к AWS.' }
& aws s3 cp (Join-Path $PSScriptRoot 'templates') "s3://$Bucket/$prefix/" --recursive --exclude '*' --include '*.yaml' --region $Region
if ($LASTEXITCODE -ne 0) { throw 'Не удалось загрузить вложенные шаблоны в S3.' }
& aws cloudformation deploy `
    --stack-name study-catalog-lab11 `
    --template-file (Join-Path $PSScriptRoot 'template.yaml') `
    --parameter-overrides "TemplateBaseUrl=$baseUrl" "AcmCertificateArn=$CertificateArn" "EnableNetworkFirewall=$firewall" `
    --region $Region
if ($LASTEXITCODE -ne 0) { throw 'Развертывание CloudFormation завершилось с ошибкой.' }
& aws cloudformation describe-stacks --stack-name study-catalog-lab11 --query 'Stacks[0].Outputs' --region $Region
