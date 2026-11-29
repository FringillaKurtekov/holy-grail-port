// Remove the only reference to the Windows-only execute_shell_simple
// extension. The GML wrapper urlMyAss() is never called by the game, but
// the runner still resolves the external function while loading the data
// and aborts if it is unavailable. Returning 0 keeps the script valid.
using System;
using UndertaleModLib;
using UndertaleModLib.Compiler;

if (Data.GeneralInfo.Name.Content != "HolyGrail" || Data.Code.Count != 2477)
    throw new Exception("Unrecognised game build. This patch is for Steam build 26355069 only.");

var group = new CodeImportGroup(Data);
group.QueueFindReplace(
    Data.Code.ByName("gml_Script_execute_shell_simple"),
    "execute_shell_simple_raw(_path, _args, _action, _showCmd)",
    "0",
    false);
group.Import();

ScriptMessage("Removed execute_shell_simple_raw reference.");
