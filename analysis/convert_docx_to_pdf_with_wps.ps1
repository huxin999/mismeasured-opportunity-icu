param(
    [Parameter(Mandatory = $true)]
    [string[]] $InputFiles
)

$ErrorActionPreference = "Stop"
$app = New-Object -ComObject kwps.Application
$app.Visible = $false
$converted = @()

try {
    foreach ($inputFile in $InputFiles) {
        $resolved = (Resolve-Path -LiteralPath $inputFile).Path
        $outputFile = [System.IO.Path]::ChangeExtension($resolved, ".pdf")
        $document = $null
        try {
            $document = $app.Documents.Open($resolved, $false, $true)
            $document.ExportAsFixedFormat($outputFile, 17)
            if (-not (Test-Path -LiteralPath $outputFile)) {
                throw "PDF conversion did not create $outputFile"
            }
            $converted += $outputFile
        }
        finally {
            if ($document) {
                $document.Close(0)
            }
        }
    }
}
finally {
    if ($app.Documents.Count -eq 0) {
        $app.Quit()
    }
}

$converted | ForEach-Object { Write-Output $_ }
