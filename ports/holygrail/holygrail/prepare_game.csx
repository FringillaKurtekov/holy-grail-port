// Run inside UndertaleModCli on the handheld. Export, ASTC-compress and replace
// one texture at a time so the 1 GB target does not retain all PNGs in memory.
using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Text;
using UndertaleModLib;
using UndertaleModLib.Compiler;
using UndertaleModLib.Util;

string pvrDir = Environment.GetEnvironmentVariable("GRAIL_PVR_DIR");
string astcenc = Environment.GetEnvironmentVariable("GRAIL_ASTCENC");
if (String.IsNullOrWhiteSpace(pvrDir) || String.IsNullOrWhiteSpace(astcenc))
    throw new Exception("GRAIL_PVR_DIR and GRAIL_ASTCENC are required.");
Directory.CreateDirectory(pvrDir);

const int expectedCodeCount = 2477;
if (Data.GeneralInfo.Name.Content != "HolyGrail" || Data.Code.Count != expectedCodeCount)
    throw new Exception("Unrecognised game build. This port supports Steam build 26355069 only.");

void WriteBigEndian(Stream stream, uint value)
{
    stream.WriteByte((byte)(value >> 24));
    stream.WriteByte((byte)(value >> 16));
    stream.WriteByte((byte)(value >> 8));
    stream.WriteByte((byte)value);
}

uint PngCrc(byte[] bytes)
{
    uint crc = 0xffffffff;
    foreach (byte value in bytes)
    {
        crc ^= value;
        for (int bit = 0; bit < 8; bit++)
            crc = (crc & 1) != 0 ? (crc >> 1) ^ 0xedb88320 : crc >> 1;
    }
    return crc ^ 0xffffffff;
}

void WritePngChunk(Stream stream, string type, byte[] payload)
{
    byte[] kind = Encoding.ASCII.GetBytes(type);
    WriteBigEndian(stream, (uint)payload.Length);
    stream.Write(kind, 0, kind.Length);
    stream.Write(payload, 0, payload.Length);
    byte[] crcInput = new byte[kind.Length + payload.Length];
    Buffer.BlockCopy(kind, 0, crcInput, 0, kind.Length);
    Buffer.BlockCopy(payload, 0, crcInput, kind.Length, payload.Length);
    WriteBigEndian(stream, PngCrc(crcInput));
}

byte[] CreateStubPng(int index)
{
    // Two RGBA pixels: the first is GMLoaderNext's texture-stream marker.
    byte[] pixels = new byte[] { 0, 0xde, 0xad, 0xbe, 0xff,
                                 (byte)index, (byte)(index >> 8), (byte)(index >> 16), 0xff };
    byte[] compressed;
    using (var output = new MemoryStream())
    {
        using (var z = new ZLibStream(output, CompressionLevel.Optimal, true))
            z.Write(pixels, 0, pixels.Length);
        compressed = output.ToArray();
    }
    using (var png = new MemoryStream())
    {
        byte[] signature = new byte[] { 137, 80, 78, 71, 13, 10, 26, 10 };
        png.Write(signature, 0, signature.Length);
        byte[] ihdr = new byte[] { 0, 0, 0, 2, 0, 0, 0, 1, 8, 6, 0, 0, 0 };
        WritePngChunk(png, "IHDR", ihdr);
        WritePngChunk(png, "IDAT", compressed);
        WritePngChunk(png, "IEND", new byte[0]);
        return png.ToArray();
    }
}

void CompressTexture(GMImage image, int index)
{
    string pngPath = Path.Combine(pvrDir, index + ".png");
    string astcPath = Path.Combine(pvrDir, index + ".astc");
    string pvrPath = Path.Combine(pvrDir, index + ".pvr");
    using (var png = File.Create(pngPath)) image.SavePng(png);
    var start = new ProcessStartInfo(astcenc);
    start.UseShellExecute = false;
    start.ArgumentList.Add("-cl");
    start.ArgumentList.Add(pngPath);
    start.ArgumentList.Add(astcPath);
    start.ArgumentList.Add("4x4");
    start.ArgumentList.Add("-medium");
    start.ArgumentList.Add("-silent");
    using (var process = Process.Start(start))
    {
        process.WaitForExit();
        if (process.ExitCode != 0)
            throw new Exception("astcenc failed on texture page " + index + " (exit " + process.ExitCode + ").");
    }
    using (var input = File.OpenRead(astcPath))
    using (var output = File.Create(pvrPath))
    using (var writer = new BinaryWriter(output))
    {
        byte[] header = new byte[16];
        if (input.Read(header, 0, header.Length) != header.Length ||
            header[0] != 0x13 || header[1] != 0xab || header[2] != 0xa1 || header[3] != 0x5c)
            throw new Exception("Unexpected ASTC output on texture page " + index + ".");
        writer.Write((uint)0x03525650); // PVR v3 magic
        writer.Write((uint)0);          // flags
        writer.Write((ulong)0x1b);      // ASTC 4x4
        writer.Write((uint)0);          // colour space
        writer.Write((uint)0);          // channel type
        writer.Write((uint)(header[10] | header[11] << 8 | header[12] << 16)); // height
        writer.Write((uint)(header[7] | header[8] << 8 | header[9] << 16));    // width
        writer.Write((uint)1); // depth
        writer.Write((uint)1); // surfaces
        writer.Write((uint)1); // faces
        writer.Write((uint)1); // mip levels
        writer.Write((uint)0); // metadata size
        input.CopyTo(output);
    }
    File.Delete(pngPath);
    File.Delete(astcPath);
    Console.WriteLine("Compressed texture page " + index + ".");
}

// Handheld display setup: fullscreen, preserve aspect, mask letterbox bars.
var group = new CodeImportGroup(Data);
group.QueueAppend(Data.Code.ByName("gml_Object_o_overgame_Create_0"),
    "\n// PortMaster: handheld display setup\nglobal.window_restore_timer = 0;\nglobal.window_restore_timer_first_time = false;\nglobal.fullscreen_requested = true;\nwindow_set_fullscreen(true);\n");
string maskCode = "\n// PortMaster: cover pixels outside the letterboxed application surface\nvar _app_pos = application_get_position();\nvar _gui_w = display_get_gui_width();\nvar _gui_h = display_get_gui_height();\nvar _screen_w = window_get_width();\nvar _screen_h = window_get_height();\nvar _scale_x = (_app_pos[2] - _app_pos[0]) / _gui_w;\nvar _scale_y = (_app_pos[3] - _app_pos[1]) / _gui_h;\nvar _gui_left = -_app_pos[0] / _scale_x;\nvar _gui_top = -_app_pos[1] / _scale_y;\nvar _gui_right = (_screen_w - _app_pos[0]) / _scale_x;\nvar _gui_bottom = (_screen_h - _app_pos[1]) / _scale_y;\nvar _old_color = draw_get_color();\nvar _old_alpha = draw_get_alpha();\ndraw_set_color(c_black);\ndraw_set_alpha(1);\nif (_gui_top < 0) draw_rectangle(_gui_left, _gui_top, _gui_right, 0, false);\nif (_gui_bottom > _gui_h) draw_rectangle(_gui_left, _gui_h, _gui_right, _gui_bottom, false);\nif (_gui_left < 0) draw_rectangle(_gui_left, 0, 0, _gui_h, false);\nif (_gui_right > _gui_w) draw_rectangle(_gui_w, 0, _gui_right, _gui_h, false);\ndraw_set_alpha(_old_alpha);\ndraw_set_color(_old_color);\n";
var overgame = Data.GameObjects.ByName("o_overgame");
group.QueueAppend(overgame.EventHandlerFor(EventType.Draw, EventSubtypeDraw.DrawGUIEnd, Data), maskCode);
group.Import();
Data.GeneralInfo.Info |= UndertaleGeneralInfo.InfoFlags.Scale;
Data.GeneralInfo.Info &= ~UndertaleGeneralInfo.InfoFlags.ShowCursor;

int textureCount = 0;
foreach (var texture in Data.EmbeddedTextures)
{
    int i = textureCount;
    var image = texture.TextureData.Image;
    if (image == null) throw new Exception("Texture page " + i + " has no image data.");
    CompressTexture(image, i);
    texture.TextureData.Image = GMImage.FromPng(CreateStubPng(i), false);
    image = null;
    GC.Collect(2, GCCollectionMode.Forced, true, true);
    textureCount++;
}

// Remove the Windows-only execute_shell_simple extension and its references.
var shellGroup = new CodeImportGroup(Data);
shellGroup.QueueFindReplace(Data.Code.ByName("gml_Script_execute_shell_simple"),
    "execute_shell_simple_raw(_path, _args, _action, _showCmd)", "0", false);
shellGroup.Import();
var extension = Data.Extensions.FirstOrDefault(e => e.Name != null && e.Name.Content == "execute_shell_simple_ext");
if (extension != null) Data.Extensions.Remove(extension);
var function = Data.Functions.FirstOrDefault(f => f.Name != null && f.Name.Content == "execute_shell_simple_raw");
if (function != null) Data.Functions.Remove(function);

ScriptMessage("Prepared handheld game data and compressed " + textureCount + " texture pages.");
