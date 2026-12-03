param([int]$From)
Get-Process python -ErrorAction SilentlyContinue | ? { $_.Path -like "*z-image-turbo*" } | Stop-Process -Force
Start-Sleep 2
Set-Location C:\Users\rodri\Pictures\omniverse-zoom\zoom
$bk = "old_from$From" + "_" + (Get-Date -Format HHmmss); New-Item -ItemType Directory $bk -Force | Out-Null
Get-ChildItem layer_0*.png | ? { [int]$_.Name.Substring(6,3) -ge $From -and $_.Name.Split('.').Count -eq 2 } | Move-Item -Destination $bk -Force
$env:HF_HOME="C:\pinokio\cache\HF_HOME"; $env:HF_HUB_OFFLINE="1"; $env:PYTHONIOENCODING="utf-8"
$env:PLAN="p8.json"; $env:STRENGTH="0.9"; $env:OV="0.34"; $env:CM="0.45"; $env:HARM="0"; $env:PREFIX="layer"; Remove-Item Env:IN_FILE -ErrorAction SilentlyContinue
& C:\pinokio\api\z-image-turbo\app\env\Scripts\python.exe outpaint.py 2>&1 | Select-String "OK|DONE|Error|Traceback"
$env:BRIDGE="Photograph of a luminous wormhole tunnel in deep space, the swirling violet, cyan and gold light spirals inward and dissolves seamlessly into the warm interior of a cozy bar with amber lamps and a wooden counter, the bar walls melt into the spiral light, no window, no frame, no border, no rectangle, photorealistic."
& C:\pinokio\api\z-image-turbo\app\env\Scripts\python.exe loop.py 2>&1 | Select-String "LOOP|Error|Traceback"
