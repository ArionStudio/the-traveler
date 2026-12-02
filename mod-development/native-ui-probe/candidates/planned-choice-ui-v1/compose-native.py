"""Append save-owned intents to the reviewed checkpoint and branch-plan paths."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
def replace(s,a,b):
 if s.count(a)!=1:raise ValueError('Exact native seam: '+a[:90])
 return s.replace(a,b,1)
def compose(source):
 files={p.name:p.read_text()for p in source.glob('*.ws')}
 cp=files['planner_checkpoint_state.ws']
 cp=replace(cp,'    TravelerPlannerGroupReset();','    TravelerPlannerGroupReset();\n    travelerPlannerChoiceIntents.Clear();')
 cp=replace(cp,'    if (travelerPlannerCheckpointSchema == 0) return "uninitialized";','    if (!TravelerPlannerChoiceIntentsValid(travelerPlannerChoiceIntents)) return "invalid_choice_intents";\n    if (travelerPlannerCheckpointSchema == 0) return "uninitialized";')
 files['planner_checkpoint_state.ws']=cp
 policy=files['planner_route_policy.ws']
 policy=replace(policy,'    envelope.SetMemberFlashInt("checkpointRevision", checkpoint.revision);','    envelope.SetMemberFlashInt("checkpointRevision", checkpoint.revision);\n    envelope.SetMemberFlashString("choiceIntentPayload", game.TravelerPlannerChoiceIntentsRead());')
 files['planner_route_policy.ws']=policy
 verification=files['traveler_isolated_persistence.ws']
 verification=replace(verification,'private var travelerPersistenceBefore : TravelerPlannerCheckpointState;','private var travelerPersistenceBefore : TravelerPlannerCheckpointState;\n@addField(CR4Game)\nprivate var travelerPersistenceBeforeChoices : string;')
 verification=replace(verification,'        travelerPersistenceBefore = checkpoint;','        travelerPersistenceBefore = checkpoint;\n        travelerPersistenceBeforeChoices = TravelerPlannerChoiceIntentsRead();')
 verification=replace(verification,'    if (reason == "" && !traveler_persistence_preferences_equal(checkpoint.preferences, travelerPersistenceBefore.preferences)) reason = "restored_preferences_mismatch";','    if (reason == "" && !traveler_persistence_preferences_equal(checkpoint.preferences, travelerPersistenceBefore.preferences)) reason = "restored_preferences_mismatch";\n    if (reason == "" && !traveler_persistence_choices_equal(TravelerPlannerChoiceIntentsRead(), travelerPersistenceBeforeChoices)) reason = "restored_choices_mismatch";')
 verification+='\nfunction traveler_persistence_choices_equal(current : string, before : string) : bool\n{\n    var parsed : TravelerPlannerChoiceIntentParse;\n    parsed = TravelerPlannerChoiceIntentsParse(current);\n    return parsed.valid && current == before;\n}\n'
 files['traveler_isolated_persistence.ws']=verification

 plans=files['planner_branch_plans.ws']
 plans=replace(plans,'    var deferrals : array<TravelerPlannerDeferredRecord>;','    var deferrals : array<TravelerPlannerDeferredRecord>;\n    var choiceIntents : array<TravelerPlannerChoiceIntent>;')
 plans=replace(plans,'    if (!traveler_planner_run_preferences_valid(plan.preferences))','    if (!TravelerPlannerChoiceIntentsValid(plan.choiceIntents)) return "invalid_choice_intents";\n    if (!traveler_planner_run_preferences_valid(plan.preferences))')
 plans=replace(plans,'    return result;\n}\nfunction TravelerBranchPlanTakeInt','    result += TravelerLibraryPack(TravelerPlannerChoiceIntentsPack(plan.choiceIntents));\n    return result;\n}\nfunction TravelerBranchPlanTakeInt')
 plans=replace(plans,'    var parsed : TravelerPlannerPreferencesParse;','    var parsed : TravelerPlannerPreferencesParse;\n    var choices : TravelerPlannerChoiceIntentParse;')
 plans=replace(plans,'    plan.stops.Clear(); plan.deferrals.Clear();','    plan.stops.Clear(); plan.deferrals.Clear(); plan.choiceIntents.Clear();')
 plans=replace(plans,'    return text == "" && TravelerBranchPlanValid(plan) == "";','    // Legacy version-1 records ended after deferrals. An optional appended\n    // field carries only planner intent; unknown extra tails still fail.\n    if (text != "")\n    {\n        if (!TravelerLibraryTake(text, 9000, field)) return false;\n        choices = TravelerPlannerChoiceIntentsParse(field);\n        if (!choices.valid) return false;\n        plan.choiceIntents = choices.intents;\n    }\n    return text == "" && TravelerBranchPlanValid(plan) == "";')
 plans=replace(plans,'    result.deferrals = travelerPlannerDeferredRecords;','    result.deferrals = travelerPlannerDeferredRecords;\n    result.choiceIntents = travelerPlannerChoiceIntents;')
 plans=replace(plans,'travelerPlannerCheckpointPreferences = plan.preferences;','    travelerPlannerCheckpointPreferences = plan.preferences;\n    travelerPlannerChoiceIntents = plan.choiceIntents;')
 plans=plans.replace('game facts, decisions, notes, save identity, runtime epoch or GUID refs.', 'game facts, actual decisions, notes, save identity, runtime epoch or GUID refs.')
 plans=plans.replace('Missing goals/planned-choice modules are UNKNOWN, not an empty complete plan.','Missing goals remain UNKNOWN. Planned intent is distinct from actual history.')
 files['planner_branch_plans.ws']=plans
 bridge=files['planner_run_preferences_bridge.ws'];bridge=bridge[bridge.index('@addField(CR4MapMenu)'):]
 bridge=bridge.replace('RunPreferences','ChoiceIntents').replace('run.preferences','choice.intents').replace('RUN_PREFERENCES','CHOICE_INTENTS')
 start=bridge.index('    if (reason == "" && checkpoint.success)\n    {');end=bridge.index('    if (!TravelerChoiceIntentsNativeCurrent',start)
 bridge=bridge[:start]+'''    if (reason == "" && checkpoint.success)
        envelope.SetMemberFlashString("payload", game.TravelerPlannerChoiceIntentsRead());
'''+bridge[end:]
 start=bridge.index('// Map-scoped counterpart');end=bridge.index('@addMethod(CR4MapMenu)\nevent OnPlannerApplyChoiceIntents',start)
 bridge=bridge[:start]+bridge[end:]
 bridge=bridge.replace('TravelerPlannerPreferencesParse','TravelerPlannerChoiceIntentParse').replace('traveler_planner_preferences_parse','TravelerPlannerChoiceIntentsParse').replace('parsed.preferences','parsed.intents').replace('CheckpointApplyPreferencesFromMap','CheckpointApplyChoiceIntentsFromMap').replace('invalid_preferences','invalid_choice_intents')
 files['planner_choice_intents.ws']=(HERE/'planner_choice_intents.ws').read_text()+'\n'+bridge
 return files
