from pathlib import Path
import argparse

p = argparse.ArgumentParser(description="Compose our additions into a privately extracted, compile-compatible native MapMenu source.")
p.add_argument("--base", required=True, type=Path)
p.add_argument("--out", required=True, type=Path)
a = p.parse_args()
root=Path(__file__).resolve().parent
s=a.base.read_text()
s=s.replace('\timport red.core.CoreMenu;', '\timport red.core.CoreMenu;\n\timport red.core.CoreComponent;')
s=s.replace('\timport flash.text.TextField;', '\timport flash.text.TextField;\n\timport flash.text.TextFormat;')
s=s.replace('\timport flash.utils.Dictionary;', '\timport flash.utils.Dictionary;\n\timport flash.utils.getDefinitionByName;')
s=s.replace('\timport flash.utils.getDefinitionByName;', '\timport flash.utils.getDefinitionByName;\n\timport flash.utils.getTimer;')
s=s.replace('\t\t// Compile-only isolated probe. Not invoked by the native UI.\n\t\tpublic function WitcherPlannerVerificationToken():int { return 50000; }\n','')
marker='\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;'
assert marker in s
s=s.replace(marker,(root/'source/PlannerMapLocalization.as.inc').read_text()+'\n'+(root/'source/PlannerMapSlice.as.inc').read_text()+'\n'+marker)
s=s.replace('\t\t\tinitializeQTButtons();','\t\t\tinitializeQTButtons();\n            wpInit();')
s=s.replace('\t\t\tmcHubMapQuestTracker.setCurrentQuest( value );','\t\t\tmcHubMapQuestTracker.setCurrentQuest( value );\n            wpNativeQuestChanged(value);')
s=s.replace('\t\t\tmcHubMapQuestTracker.setCurrentObjectives( value as Array );','\t\t\tmcHubMapQuestTracker.setCurrentObjectives( value as Array );\n            wpObjectives = value ? (value as Array).concat() : [];\n            wpRebuildData();')
s=s.replace('\t\t\tif ( m_userPinPanelShown )\n', '\t\t\tCommonUtils.fixupKeyCode(event.details);\n            if(wpHandleInput(event)) return;\n\t\t\tif ( m_userPinPanelShown )\n',1)
s=s.replace('\t\t\tdispatchEvent( new GameEvent( GameEvent.CALL, \'OnCloseMenu\' ) );','\t\t\twpClose();\n            removeEventListener(Event.ENTER_FRAME,wpUpdatePlacement);\n\t\t\tdispatchEvent( new GameEvent( GameEvent.CALL, \'OnCloseMenu\' ) );')
start=s.index('\t\tprivate function updateQTButtons() : void')
end=s.index('\t\tprivate function initializeKeyboardButtons()',start)
s=s[:start]+(root/'source/PlannerMapActionBar.as.inc').read_text()+s[end:]
marker='\t\t\t\tmcHubMap.hideOnlyTooltip();\n\t\t\t}\n\t\t}'
assert marker in s
s=s.replace(marker,'\t\t\t\tmcHubMap.hideOnlyTooltip();\n\t\t\t}\n            wpFocusResult(data,pinArray.length>0);\n\t\t}',1)
a.out.write_text(s)
print('Composed native MapMenu source:',a.out)
