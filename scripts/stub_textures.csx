// Replace every embedded texture page with a 2x1 stub PNG read from
// GRAIL_STUB_DIR/<id>.png. The loader recognises the stub by its first pixel
// (0xFFBEADDE) and streams the real pixels from saves/textures/<id>.pvr.
using System;
using System.IO;
using UndertaleModLib;
using UndertaleModLib.Util;

string stubDir = Environment.GetEnvironmentVariable("GRAIL_STUB_DIR");
if (String.IsNullOrWhiteSpace(stubDir))
    throw new Exception("Set GRAIL_STUB_DIR to the folder with <id>.png stubs.");

int id = 0;
foreach (var tex in Data.EmbeddedTextures)
{
    string path = Path.Combine(stubDir, id + ".png");
    if (!File.Exists(path))
        throw new Exception("Missing stub " + path);
    tex.TextureData.Image = GMImage.FromPng(File.ReadAllBytes(path), false);
    id++;
}
ScriptMessage($"Stubbed {id} texture pages.");
