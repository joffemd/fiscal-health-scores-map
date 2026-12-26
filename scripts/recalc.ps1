# Calculate the workbook in Excel and save a copy with values:  powershell -File scripts\recalc.ps1 IN.xlsx OUT.xlsx   (full paths)
param([Parameter(Mandatory)][string]$In,[Parameter(Mandatory)][string]$Out)
$x=New-Object -ComObject Excel.Application; $x.Visible=$false; $x.DisplayAlerts=$false
try { $b=$x.Workbooks.Open($In); $x.CalculateFull(); $b.SaveAs($Out,51); $b.Close($false) } finally { $x.Quit(); [void][Runtime.InteropServices.Marshal]::ReleaseComObject($x) }
