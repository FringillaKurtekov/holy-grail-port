// Run on a COPY using UndertaleModCli load -s; does not save a modified WAD.
using System;
using System.IO;
using System.Linq;
using UndertaleModLib;
using UndertaleModLib.Decompiler;

var root = Environment.GetEnvironmentVariable("GRAIL_INSPECT_OUT");
if (String.IsNullOrWhiteSpace(root)) throw new Exception("Set GRAIL_INSPECT_OUT");
Directory.CreateDirectory(root);
var info = Data.GeneralInfo;
using (var w = new StreamWriter(Path.Combine(root, "metadata.txt"))) {
    w.WriteLine("DetectedVersion=" + info.Major + "." + info.Minor + "." + info.Release + "." + info.Build);
    w.WriteLine("Bytecode=" + info.BytecodeVersion);
    w.WriteLine("Window=" + info.DefaultWindowWidth + "x" + info.DefaultWindowHeight);
    w.WriteLine("Flags=" + info.Info);
    w.WriteLine("FPS=" + info.GMS2FPS);
    w.WriteLine("Name=" + info.Name.Content);
    foreach (var f in Data.Functions) w.WriteLine("FUNCTION " + f.Name.Content);
    foreach (var e in Data.Extensions) w.WriteLine("EXTENSION " + e.Name.Content);
    foreach (var t in Data.EmbeddedTextures) w.WriteLine("TEXTURE " + t.TextureData.Width + "x" + t.TextureData.Height);
    foreach (var s in Data.Shaders) w.WriteLine("SHADER " + s.Name.Content + " GLES_VERTEX=" + (s.GLSL_ES_Vertex?.Content?.Length ?? 0) + " GLES_FRAGMENT=" + (s.GLSL_ES_Fragment?.Content?.Length ?? 0));
    foreach (var r in Data.Rooms.Take(5)) {
        w.WriteLine("ROOM " + r.Name.Content + " " + r.Width + "x" + r.Height);
        foreach (var v in r.Views.Take(1)) w.WriteLine("VIEW " + v.ViewWidth + "x" + v.ViewHeight + " PORT=" + v.PortWidth + "x" + v.PortHeight);
    }
}
