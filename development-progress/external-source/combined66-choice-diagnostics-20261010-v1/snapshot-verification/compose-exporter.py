"""Extend only opt-in snapshot export; requires reviewed choice-intent script."""
def compose(text):
    def once(old,new):
        nonlocal text
        if text.count(old)!=1:raise ValueError('Exact snapshot seam: '+old)
        text=text.replace(old,new,1)
    once('    var checkpoint : TravelerPlannerCheckpointState;','    var checkpoint : TravelerPlannerCheckpointState;\n    var intents : TravelerPlannerChoiceIntentParse;')
    once('                fields.PushBack("1"); fields.PushBack(IntToString(checkpoint.schema));','                fields.PushBack("2"); fields.PushBack(IntToString(checkpoint.schema));')
    once('                if (fields.Size() > 1100) reason = "chunk_bound";',
         '                intents = TravelerPlannerChoiceIntentsParse(TravelerPlannerChoiceIntentsRead());\n'
         '                if (!intents.valid) reason = "invalid_choice_intents";\n'
         '                fields.PushBack(IntToString(intents.intents.Size()));\n'
         '                for (i = 0; i < intents.intents.Size(); i += 1) { fields.PushBack(intents.intents[i].decisionId); fields.PushBack(intents.intents[i].optionId); }\n'
         '                if (fields.Size() > 1200) reason = "chunk_bound";')
    return text
