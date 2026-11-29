// Export embedded texture pages as PNG for host-side ASTC compression.
using System;
using System.IO;
using UndertaleModLib;

string outDir = Environment.GetEnvironmentVariable("GRAIL_TEXTURE_DIR");
if (String.IsNullOrWhiteSpace(outDir))
    throw new Exception("Set GRAIL_TEXTURE_DIR to the export folder.");
Directory.CreateDirectory(outDir);

int id = 0;
foreach (var tex in Data.EmbeddedTextures)
{
    var img = tex.TextureData.Image;
    if (img == null)
        throw new Exception("Texture " + id + " has no image data.");
    using (var fs = File.Create(Path.Combine(outDir, id + ".png")))
        img.SavePng(fs);
    ScriptMessage($"{id}: {img.Width}x{img.Height} {img.Format}");
    id++;
}
