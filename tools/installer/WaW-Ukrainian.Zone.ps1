# Зони гри Call of Duty: World at War (fastfile) для інсталятора WaW-Ukrainian.ps1:
# розпакування й запаковування (Adler-32 нових даних – із WaW-Ukrainian.dat).

# Fastfile: 12 байтів заголовка ("IWffu100" + версія), далі потік zlib: 2 байти, deflate, Adler-32 (big-endian)
function Expand-Zone([byte[]]$file) {
    $inflate = [IO.Compression.DeflateStream]::new([IO.MemoryStream]::new($file, 14, $file.Length - 14),
        [IO.Compression.CompressionMode]::Decompress)
    $out = [IO.MemoryStream]::new()
    $inflate.CopyTo($out)
    $inflate.Close()
    return , $out.ToArray()
}

function Compress-Zone([byte[]]$file, [byte[]]$data, [uint32]$adler) {
    $out = [IO.MemoryStream]::new()
    $out.Write($file, 0, 12)
    $out.WriteByte(0x78)
    $out.WriteByte(0xDA)
    $deflate = [IO.Compression.DeflateStream]::new($out, [IO.Compression.CompressionLevel]::Optimal, $true)
    $deflate.Write($data, 0, $data.Length)
    $deflate.Close()
    foreach ($shift in 24, 16, 8, 0) { $out.WriteByte([byte](($adler -shr $shift) -band 0xFF)) }
    return , $out.ToArray()
}
