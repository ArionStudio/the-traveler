// Verification diagnostics only. Native row indices remain opaque observations.
// At most32 rows per observation; counts inspect the already bounded256 rows.
@addMethod(CR4Game)
function TravelerPersistenceObserveRows(stage : string, token : int, saves : array<SSavegameInfo>) : void
{
    var count, i, limit : int;
    var filename : string;
    count = saves.Size(); limit = count;
    if (limit > 32) limit = 32;
    if (count > 256) limit = 0;
    LogChannel('TheTravelerProbe', "TRAVELER_PERSISTENCE_LIST_ROWS|schema=1|request=" + token + "|stage=" + stage + "|phase=" + travelerPersistencePhase + "|count=" + count + "|logged=" + limit + "|omitted=" + (count - limit));
    for (i = 0; i < limit; i += 1)
    {
        filename = "invalid_redacted";
        if (traveler_persistence_ascii(saves[i].filename, "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.-", 1, 128)) filename = saves[i].filename;
        LogChannel('TheTravelerProbe', "TRAVELER_PERSISTENCE_LIST_ROW|schema=1|request=" + token + "|stage=" + stage + "|ordinal=" + i + "|filename=" + filename + "|slot_type=" + saves[i].slotType + "|slot_index=" + saves[i].slotIndex);
    }
}
@addMethod(CR4Game)
function TravelerPersistenceObserveDelta(token : int, saves : array<SSavegameInfo>) : void
{
    var i, j, baselineCount, currentCount, exactMatches, missingNames, typeChanges, indexChanges, newNames : int;
    var nameFound, typeFound, exactFound, known : bool;
    baselineCount = travelerPersistenceBaseline.Size(); currentCount = saves.Size();
    if (baselineCount > 256 || currentCount > 256)
    {
        LogChannel('TheTravelerProbe', "TRAVELER_PERSISTENCE_LIST_DELTA|schema=1|request=" + token + "|reason=diagnostic_bound"); return;
    }
    for (i = 0; i < baselineCount; i += 1)
    {
        nameFound = false; typeFound = false; exactFound = false;
        for (j = 0; j < currentCount; j += 1)
        {
            if (saves[j].filename == travelerPersistenceBaseline[i].filename)
            {
                nameFound = true;
                if (saves[j].slotType == travelerPersistenceBaseline[i].slotType)
                {
                    typeFound = true;
                    if (saves[j].slotIndex == travelerPersistenceBaseline[i].slotIndex) exactFound = true;
                }
            }
        }
        if (!nameFound) missingNames += 1;
        else if (!typeFound) typeChanges += 1;
        else if (!exactFound) indexChanges += 1;
        if (exactFound) exactMatches += 1;
    }
    for (i = 0; i < currentCount; i += 1)
    {
        known = false;
        for (j = 0; j < baselineCount; j += 1)
            if (saves[i].filename == travelerPersistenceBaseline[j].filename) known = true;
        if (!known) newNames += 1;
    }
    LogChannel('TheTravelerProbe', "TRAVELER_PERSISTENCE_LIST_DELTA|schema=1|request=" + token + "|baseline_count=" + baselineCount + "|manual_count=" + currentCount + "|baseline_exact=" + exactMatches + "|missing_names=" + missingNames + "|type_changes=" + typeChanges + "|index_changes=" + indexChanges + "|new_names=" + newNames + "|count_equal=" + (currentCount == baselineCount) + "|count_plus_one=" + (currentCount == baselineCount + 1) + "|exact_baseline=" + (exactMatches == baselineCount) + "|one_new_name=" + (newNames == 1));
    TravelerPersistenceObserveRows("completed_baseline", token, travelerPersistenceBaseline);
    TravelerPersistenceObserveRows("completed_manual", token, saves);
}
