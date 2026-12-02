// One reviewed article subject only. Loaded resource is read, never activated.
// Exact resource GUID must match the already-revealed current native quest.
// Resource load cost and final screen behavior require a native trial.
@addMethod(CR4MapMenu)
function TravelerCitationSubjectMatches(nativeQuest : CJournalQuest) : bool
{
    var resource : CJournalResource;
    var subject : CJournalBase;
    if (!nativeQuest) return false;
    resource = (CJournalResource)LoadResource("gameplay\journal\quests\q002healingwoman.journal", true);
    if (!resource) return false;
    subject = resource.GetEntry();
    return subject && subject.guid == nativeQuest.guid;
}

@addMethod(CR4MapMenu)
function TravelerCitationPublish(envelope : CScriptedFlashObject) : void
{
    var source : CScriptedFlashObject;
    var sources, claims : CScriptedFlashArray;
    source = GetMenuFlashValueStorage().CreateTempFlashObject();
    sources = GetMenuFlashValueStorage().CreateTempFlashArray();
    claims = GetMenuFlashValueStorage().CreateTempFlashArray();
    source.SetMemberFlashString("claimId", "lena-boundary");
    source.SetMemberFlashString("title", "On Death's Bed");
    source.SetMemberFlashString("canonicalHttps", "https://witcher.fandom.com/wiki/On_Death%27s_Bed");
    source.SetMemberFlashString("sourceKind", "community-wiki");
    source.SetMemberFlashString("verificationState", "source-conflict");
    source.SetMemberFlashString("checkedAtUtc", "2026-10-06T17:28:27.231306+00:00");
    source.SetMemberFlashString("coverage", "Search-index excerpt only. Article revision and game 5.00c rule not verified.");
    claims.PushBackFlashString("lena-boundary");
    sources.PushBackFlashObject(source);
    envelope.SetMemberFlashArray("visibleClaimIds", claims);
    envelope.SetMemberFlashArray("claimSources", sources);
}
