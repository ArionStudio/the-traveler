// Publish the contiguous verified prefix of the saved-stop window.
// Unknown legs stop the overlay. No inferred geometry, ETA or membership writes.
@addField(CR4HudModuleMinimap2)
private var travelerMinimapWindowSignature : string;

@addMethod(CR4HudModuleMinimap2)
function TravelerPublishMinimapLookahead(game : CR4Game, anchor : TravelerGroundGuidance) : int
{
    var view : TravelerGroundLookaheadSnapshot;
    var preference : TravelerSharedPreferenceRead;
    var hud : CR4ScriptedHud;
    var storage : CScriptedFlashValueStorage;
    var envelope, leg, point : CScriptedFlashObject;
    var legs, points : CScriptedFlashArray;
    var world : CWorld;
    var position : Vector;
    var epoch, index, count, i, j, total, emitted, revision, generation, limit : int;
    var signature : string;
    if (!game || theGame != game || !anchor.active || anchor.world != travelerMinimapWorld) return -1;
    epoch = game.TravelerJourneyWindowEpoch();
    index = game.TravelerJourneyWindowIndex();
    view = game.TravelerGroundLookaheadRead();
    preference = TravelerReadSharedPreference("minimap_lookahead_visits");
    limit = 5;
    if (preference.available && preference.reason != "invalid_stored_value" && TravelerSharedPreferenceValueValid("minimap_lookahead_visits", preference.value)) limit = StringToInt(preference.value);
    if (!view.success || view.serial != anchor.serial || view.loadSerial != anchor.loadSerial || view.revision != anchor.revision || !view.windowOnly ||
        view.travelTimeVerified || view.globalRouteVerified || view.legs.Size() < 1 || view.legs.Size() > 20 || limit < 1 || limit > 20)
    {
        // Make the existing local publisher replace a formerly wider window.
        if (theGame != game || anchor.world != travelerMinimapWorld || !game.TravelerGroundGuidanceIntent(anchor.serial) ||
            game.TravelerJourneyWindowEpoch() != epoch || game.TravelerJourneyWindowIndex() != index) return -1;
        if (travelerMinimapWindowSignature != "") travelerMinimapDisplayed = false;
        travelerMinimapWindowSignature = "";
        return 0;
    }
    world = anchor.world;generation = travelerMinimapGeneration;
    revision = travelerMinimapRevision + 1;
    if (generation <= 0 || travelerMinimapRevision == 2147483647) return -1;
    hud = (CR4ScriptedHud)game.GetHud();
    if (!hud || (CR4HudModuleMinimap2)hud.GetHudModule("Minimap2Module") != this || game.GetWorld() != world || GetModuleFlash() != travelerMinimapFlash) return -1;
    if (!game.TravelerJourneyWindowIntent(epoch, index, view.serial, view.observedAt, view.loadSerial, view.revision, view.deferralRevision)) return -1;
    signature = "" + generation + ":" + epoch + ":" + index + ":" + view.observedAt + ":" + limit;
    if (signature == travelerMinimapWindowSignature && travelerMinimapDisplayed && travelerMinimapGroundSerial == anchor.serial) return 2;
    storage = GetModuleFlashValueStorage();
    if (!storage) return -1;
    envelope = storage.CreateTempFlashObject();legs = storage.CreateTempFlashArray();
    count = view.legs.Size();total = 0;emitted = 0;
    for (i = 0; i < count && i < limit; i += 1)
    {
        if (view.legs[i].coverage != "verified_directed_corridor") break;
        if (view.legs[i].points.Size() < 2 || view.legs[i].points.Size() > 64 || total + view.legs[i].points.Size() > 256) return -1;
        if (i == 0 && (view.legs[i].questId != anchor.questId || view.legs[i].objectiveId != anchor.objectiveId)) return -1;
        if (i > 0 && (view.legs[i].fromQuestId != view.legs[i-1].questId || view.legs[i].fromObjectiveId != view.legs[i-1].objectiveId ||
            view.legs[i].fromOrdinal != view.legs[i-1].ordinal || view.legs[i].ordinal <= view.legs[i-1].ordinal)) return -1;
        points = storage.CreateTempFlashArray();
        for (j = 0; j < view.legs[i].points.Size(); j += 1)
        {
            position = view.legs[i].points[j];
            if (!traveler_ground_position(position)) return -1;
            point = storage.CreateTempFlashObject();
            point.SetMemberFlashNumber("x", position.X);point.SetMemberFlashNumber("y", position.Y);point.SetMemberFlashNumber("z", position.Z);
            points.PushBackFlashObject(point);
        }
        leg = storage.CreateTempFlashObject();
        // Saved ordinal distinguishes a later return visit to the same subject.
        leg.SetMemberFlashString("visitId", "selected:" + view.loadSerial + ":" + view.revision + ":" + view.legs[i].ordinal);
        leg.SetMemberFlashBool("content", true);leg.SetMemberFlashBool("completed", false);leg.SetMemberFlashArray("points", points);
        legs.PushBackFlashObject(leg);total += view.legs[i].points.Size();emitted += 1;
    }
    if (emitted < 1) return -1;
    envelope.SetMemberFlashInt("schemaVersion", 1);envelope.SetMemberFlashInt("token", revision);envelope.SetMemberFlashInt("generation", generation);
    envelope.SetMemberFlashString("worldName", travelerMinimapWorldName);envelope.SetMemberFlashString("scope", "verified_itinerary_geometry");
    envelope.SetMemberFlashInt("lookahead", limit);envelope.SetMemberFlashBool("complete", true);envelope.SetMemberFlashArray("legs", legs);
    if (game.GetHud() != hud || (CR4HudModuleMinimap2)hud.GetHudModule("Minimap2Module") != this || GetModuleFlash() != travelerMinimapFlash || game.GetWorld() != world) return -1;
    if (theGame != game || generation != travelerMinimapGeneration || world != travelerMinimapWorld || revision != travelerMinimapRevision + 1 || !travelerMinimapGuidanceEnabled) return -1;
    if (!game.TravelerJourneyWindowIntent(epoch, index, view.serial, view.observedAt, view.loadSerial, view.revision, view.deferralRevision) || !game.TravelerGroundGuidanceIntent(anchor.serial)) return -1;
    travelerMinimapWindowSignature = signature;travelerMinimapRevision = revision;travelerMinimapGroundSerial = anchor.serial;travelerMinimapDisplayed = true;
    storage.SetFlashObject("hud.minimap.traveler.route", envelope);
    return 1;
}
