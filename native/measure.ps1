$ErrorActionPreference='Stop'
$env:LOCALAPPDATA=Join-Path $env:RUNNER_TEMP 'saydo-isolated'
$native=Resolve-Path './target/release/saydo-native.exe'
function Measure-Island([string]$mode,[string]$exe,[string]$marker){
  Remove-Item $marker,./failure.txt -Force -ErrorAction SilentlyContinue
  $env:SAYDO_RENDERER=$mode
  $sw=[Diagnostics.Stopwatch]::StartNew()
  $p=Start-Process $exe -ArgumentList '--smoke-test' -PassThru
  try {
    while (!(Test-Path $marker)){
      if ($p.HasExited -or $sw.ElapsedMilliseconds -gt 20000){
        if (Test-Path ./failure.txt){ Get-Content ./failure.txt | Write-Host }
        throw "No ready marker for $mode, exit code $($p.ExitCode)"
      }
      Start-Sleep -Milliseconds 10
    }
    $ready=$sw.ElapsedMilliseconds
    Start-Sleep 3
    $ids=@($p.Id)
    $tree=Get-CimInstance Win32_Process
    1..6 | ForEach-Object { $ids=@($p.Id)+@($tree | Where-Object {$ids -contains $_.ParentProcessId} | Select-Object -ExpandProperty ProcessId) }
    $procs=Get-Process -Id $ids -ErrorAction SilentlyContinue
    $cpu=($procs|Measure-Object CPU -Sum).Sum
    $sw.Restart()
    Start-Sleep 10
    $procs=Get-Process -Id $ids -ErrorAction SilentlyContinue
    $elapsed=$sw.Elapsed.TotalSeconds
    if($p.HasExited){throw "Unexpected exit $mode"}
    if ($mode -ne 'baseline' -and ($procs.ProcessName -match 'webview|chrome')) {throw 'Unexpected browser child'}
    [pscustomobject]@{
      renderer=$mode
      readyMs=$ready
      privateMiB=[Math]::Round(($procs|Measure-Object PrivateMemorySize64 -Sum).Sum/1MB,2)
      workingMiB=[Math]::Round(($procs|Measure-Object WorkingSet64 -Sum).Sum/1MB,2)
      cpuPct=[Math]::Round(((($procs|Measure-Object CPU -Sum).Sum-$cpu)*100/$elapsed/[Environment]::ProcessorCount),3)
      exeBytes=(Get-Item $exe).Length
    }
  } finally {if(!$p.HasExited){$p.Kill($true);$p.WaitForExit()}}
}
$rows=@()
foreach ($mode in @('warp','hardware','baseline')){
  try {
    if ($mode -eq 'baseline') {
      if(!(Test-Path ./baseline/saydo.exe)){ Write-Warning 'Build 33 unavailable';continue }
      $rows+=Measure-Island $mode (Resolve-Path './baseline/saydo.exe') "$env:LOCALAPPDATA\SayDoTest\passed"
    } else { $rows+=Measure-Island $mode $native (Join-Path $pwd 'ready') }
  } catch { if($mode -eq 'warp'){throw};Write-Warning "$mode unavailable $_" }
}
$rows|Format-Table|Out-String|Write-Host
$rows|ConvertTo-Json|Set-Content ./measurements.json
$env:SAYDO_RENDERER='warp'
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Windows.Forms
function Save-Panel([string]$file){
    $screen=[Windows.Forms.Screen]::PrimaryScreen.Bounds
    $w=[Math]::Min(1100,$screen.Width)
    $snap=[Drawing.Bitmap]::new($w,300)
    $g=[Drawing.Graphics]::FromImage($snap)
    try {
        $g.CopyFromScreen([int](($screen.Width-$w)/2),0,0,0,$snap.Size)
        $snap.Save((Join-Path $pwd $file),[Drawing.Imaging.ImageFormat]::Png)
    } finally {$g.Dispose();$snap.Dispose()}
}
Remove-Item ready,exercised -ErrorAction SilentlyContinue
$p=Start-Process $native -ArgumentList '--exercise' -PassThru
$wait=[Diagnostics.Stopwatch]::StartNew()
while(!(Test-Path exercised) -and !$p.HasExited -and $wait.Elapsed.TotalSeconds -lt 15){Start-Sleep -Milliseconds 50}
if(Test-Path exercised){
  try{Save-Panel 'screen.png'}catch{Write-Warning "Capture unavailable $_"}
}
if(!$p.WaitForExit(30000)){$p.Kill($true);throw 'exercise timed out'}
if($p.ExitCode -ne 0 -or !(Test-Path exercised)){if(Test-Path failure.txt){Get-Content failure.txt}; throw 'Input exercise failed'}
