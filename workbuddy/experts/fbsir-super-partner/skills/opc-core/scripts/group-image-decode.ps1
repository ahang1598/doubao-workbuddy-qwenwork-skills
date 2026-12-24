param([Parameter(Mandatory=$true)][string]$LiteralPath,[Parameter(Mandatory=$true)][string]$OutputPngPath)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$stream=[System.IO.File]::OpenRead($LiteralPath)
try {
 $image=[System.Drawing.Image]::FromStream($stream,$true,$true)
 try {
  if($image.Width -gt 4096 -or $image.Height -gt 4096){throw 'image_dimensions'}
  $bitmap=New-Object System.Drawing.Bitmap($image)
  try {
   $null=$bitmap.GetPixel($bitmap.Width-1,$bitmap.Height-1)
   if(Test-Path -LiteralPath $OutputPngPath){throw 'output_exists'}
   $bitmap.Save($OutputPngPath,[System.Drawing.Imaging.ImageFormat]::Png)
  } finally {$bitmap.Dispose()}
  @{width=$image.Width;height=$image.Height;decoder='System.Drawing'}|ConvertTo-Json -Compress
 } finally {$image.Dispose()}
} finally {$stream.Dispose()}
