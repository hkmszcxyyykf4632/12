param([string]$DocumentPath, [string]$PdfPath)
$ErrorActionPreference = 'Stop'
$wordApp = $null
$wordDoc = $null
try {
    $wordApp = New-Object -ComObject Word.Application
    $wordApp.Visible = $false
    $wordApp.DisplayAlerts = 0
    $wordDoc = $wordApp.Documents.Open($DocumentPath, $false, $false)
    $wordDoc.Fields.Update() | Out-Null
    foreach ($toc in $wordDoc.TablesOfContents) { $toc.Update() }
    $wordDoc.Repaginate()
    $wordDoc.Save()
    $pageCount = $wordDoc.ComputeStatistics(2)
    $wordDoc.ExportAsFixedFormat($PdfPath, 17)
    [PSCustomObject]@{ pages = $pageCount; pdf = $PdfPath; docx = $DocumentPath } | ConvertTo-Json -Compress
} finally {
    if ($wordDoc) { $wordDoc.Close($false); [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($wordDoc) }
    if ($wordApp) { $wordApp.Quit(); [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($wordApp) }
}
