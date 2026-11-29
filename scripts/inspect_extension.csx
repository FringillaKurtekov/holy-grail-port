using System;
using System.Linq;
using UndertaleModLib;
using UndertaleModLib.Models;
using UndertaleModLib.Decompiler;

foreach (var f in Data.Functions)
{
    if (f.Name != null && f.Name.Content != null && f.Name.Content.Contains("execute_shell"))
        ScriptMessage($"FUNC name={f.Name.Content} occurrences={f.Occurrences} firstaddr={f.FirstAddress}");
}

ScriptMessage($"Extensions: {Data.Extensions.Count}");
foreach (var e in Data.Extensions)
{
    ScriptMessage($"EXT name={e.Name?.Content} class={e.ClassName?.Content} files={e.Files?.Count}");
    if (e.Files != null)
        foreach (var file in e.Files)
        {
            ScriptMessage($"  EXTFILE name={file.Filename?.Content} kind={file.Kind} funcs={file.Functions?.Count}");
            if (file.Functions != null)
                foreach (var ef in file.Functions)
                    ScriptMessage($"    EXTFUNC name={ef.Name?.Content} id={ef.ID} kind={ef.Kind} ret={ef.RetType} ext={ef.ExtName?.Content} args={ef.Arguments?.Count}");
        }
}

var code = Data.Code.ByName("gml_Script_execute_shell_simple");
ScriptMessage("Instructions: " + code.Instructions.Count);
