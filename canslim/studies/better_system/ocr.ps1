# Reads the scanned rating notices in data\events\rating_scan with Windows' own text recognition -> <name>.ocr.txt beside each picture. Resumable.
param([string]$Dir = "data\events\rating_scan")
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[void][Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]; [void][Windows.Graphics.Imaging.BitmapDecoder,Windows.Foundation,ContentType=WindowsRuntime]; [void][Windows.Storage.StorageFile,Windows.Foundation,ContentType=WindowsRuntime]
$as = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Wait-Op($op, $type) { $t = $as.MakeGenericMethod($type).Invoke($null, @($op)); $t.Wait(); $t.Result }
[void][Windows.Globalization.Language,Windows.Globalization,ContentType=WindowsRuntime]; $eng = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage([Windows.Globalization.Language]::new("en-US"))
if ($null -eq $eng) { "no text recognition for en-US"; exit 1 }
 $n = 0; $bad = 0
foreach ($f in Get-ChildItem -Path $Dir -Filter *.jpg) {
  $o = $f.FullName -replace '\.jpg$', '.ocr.txt'; if (Test-Path -LiteralPath $o) { continue }
  try {
    $file = Wait-Op ([Windows.Storage.StorageFile]::GetFileFromPathAsync($f.FullName)) ([Windows.Storage.StorageFile]); $st = Wait-Op ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    $dec = Wait-Op ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($st)) ([Windows.Graphics.Imaging.BitmapDecoder]); $bmp = Wait-Op ($dec.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $r = Wait-Op ($eng.RecognizeAsync($bmp)) ([Windows.Media.Ocr.OcrResult]); [IO.File]::WriteAllText($o, (($r.Lines | ForEach-Object { $_.Text }) -join "`n")); $st.Dispose(); $n++
  } catch { $bad++; if ($bad -le 3) { "$($f.Name): $($_.Exception.Message)" } }
}
"$n read, $bad failed"
