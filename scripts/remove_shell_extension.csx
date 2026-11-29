// Remove the Windows-only execute_shell_simple extension completely.
// The GML wrapper is never called, but the runner resolves extension
// declarations at load time; with extensions disabled that lookup aborts.
using System;
using System.Linq;
using UndertaleModLib;
using UndertaleModLib.Compiler;

if (Data.GeneralInfo.Name.Content != "HolyGrail" ||
    (Data.Code.Count != 2477 && Data.Code.Count != 2478))
    throw new Exception("Unrecognised game build. This patch is for Steam build 26355069 only.");

var group = new CodeImportGroup(Data);
group.QueueFindReplace(
    Data.Code.ByName("gml_Script_execute_shell_simple"),
    "execute_shell_simple_raw(_path, _args, _action, _showCmd)",
    "0",
    false);
group.Import();

var ext = Data.Extensions.FirstOrDefault(e => e.Name != null && e.Name.Content == "execute_shell_simple_ext");
if (ext != null)
{
    Data.Extensions.Remove(ext);
    ScriptMessage("Removed execute_shell_simple_ext extension.");
}

var fn = Data.Functions.FirstOrDefault(f => f.Name != null && f.Name.Content == "execute_shell_simple_raw");
if (fn != null)
{
    Data.Functions.Remove(fn);
    ScriptMessage("Removed execute_shell_simple_raw function entry.");
}
