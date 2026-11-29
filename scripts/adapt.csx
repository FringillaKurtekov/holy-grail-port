// Minimal handheld adaptation, applied to a user's own Steam data.win copy.
// No licence checks, ownership checks or DRM are touched.
using System;
using UndertaleModLib;
using UndertaleModLib.Compiler;

if (Data.GeneralInfo.Name.Content != "HolyGrail" || Data.Code.Count != 2477)
    throw new Exception("Unrecognised game build. This patch is for Steam build 26355069 only.");

var group = new CodeImportGroup(Data);
// The Windows runner restores a desktop window size on request. On a handheld
// that can leave the game in a small window; start fullscreen instead.
group.QueueAppend(
    Data.Code.ByName("gml_Object_o_overgame_Create_0"),
    "\n// PortMaster: handheld display setup\nglobal.window_restore_timer = 0;\nglobal.window_restore_timer_first_time = false;\nglobal.fullscreen_requested = true;\nwindow_set_fullscreen(true);\n");

// Some effects/sprites are drawn outside the application surface. Draw GUI
// coordinates are relative to that surface, but drawing beyond those bounds
// reaches the letterbox bars. Convert the actual display bounds into GUI units
// without changing the GUI transform or the game's own layout.
var maskCode = "\n// PortMaster: cover pixels outside the letterboxed application surface\nvar _app_pos = application_get_position();\nvar _gui_w = display_get_gui_width();\nvar _gui_h = display_get_gui_height();\nvar _screen_w = window_get_width();\nvar _screen_h = window_get_height();\nvar _scale_x = (_app_pos[2] - _app_pos[0]) / _gui_w;\nvar _scale_y = (_app_pos[3] - _app_pos[1]) / _gui_h;\nvar _gui_left = -_app_pos[0] / _scale_x;\nvar _gui_top = -_app_pos[1] / _scale_y;\nvar _gui_right = (_screen_w - _app_pos[0]) / _scale_x;\nvar _gui_bottom = (_screen_h - _app_pos[1]) / _scale_y;\nvar _old_color = draw_get_color();\nvar _old_alpha = draw_get_alpha();\ndraw_set_color(c_black);\ndraw_set_alpha(1);\nif (_gui_top < 0) draw_rectangle(_gui_left, _gui_top, _gui_right, 0, false);\nif (_gui_bottom > _gui_h) draw_rectangle(_gui_left, _gui_h, _gui_right, _gui_bottom, false);\nif (_gui_left < 0) draw_rectangle(_gui_left, 0, 0, _gui_h, false);\nif (_gui_right > _gui_w) draw_rectangle(_gui_w, 0, _gui_right, _gui_h, false);\ndraw_set_alpha(_old_alpha);\ndraw_set_color(_old_color);\n";
var overgame = Data.GameObjects.ByName("o_overgame");
group.QueueAppend(
    overgame.EventHandlerFor(EventType.Draw, EventSubtypeDraw.DrawGUIEnd, Data),
    maskCode);
group.Import();

// Keep aspect ratio while scaling to the 640x480 panel.
Data.GeneralInfo.Info |= UndertaleGeneralInfo.InfoFlags.Scale;
Data.GeneralInfo.Info &= ~UndertaleGeneralInfo.InfoFlags.ShowCursor;
ScriptMessage("Applied handheld display patch and added a final letterbox mask.");
