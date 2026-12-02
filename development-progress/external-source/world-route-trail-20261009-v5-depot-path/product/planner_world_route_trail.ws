// Display-only local ground corridor. No content-visit/itinerary certification.
// Product wrapper requires the independently validated Selected-Next role.
// The separate protected verification probe can exercise these REAL entities.
// The two fixed templates contain only the named owned visual components.
// No clue, interaction, gameplay tags, native pins or debug drawing are used.
// Script-side handle wrapper; the resource root is native CEntity, not this class.
class TravelerWorldRouteFootprint extends IScriptable
{
    public var visualEntity : CEntity;
    function TravelerTrailComponents(out decal : CComponent, out mist : CComponent) : bool
    {
        if (!visualEntity) return false;
        decal = visualEntity.GetComponent("traveler_route_decal");
        mist = visualEntity.GetComponent("traveler_route_mist");
        return decal && mist && decal.GetEntity() == visualEntity && mist.GetEntity() == visualEntity &&
            !visualEntity.GetComponentByClassName('CInteractionComponent') && !visualEntity.GetComponentByClassName('CTriggerComponent');
    }
    function TravelerTrailHide() : void
    {
        var decal, mist : CComponent;
        var visualDecal : CDecalComponent;
        var visualMist : CParticleComponent;
        if (TravelerTrailComponents(decal, mist))
        {
            visualDecal = (CDecalComponent)decal;visualMist = (CParticleComponent)mist;
            if (visualDecal) visualDecal.SetVisible(false);
            if (visualMist) visualMist.SetVisible(false);
            decal.SetEnabled(false);mist.SetEnabled(false);
        }
        if (visualEntity) visualEntity.StopAllEffects();
    }
    function TravelerTrailPrepare() : bool
    {
        var decal, mist : CComponent;
        var visualDecal : CDecalComponent;
        var visualMist : CParticleComponent;
        if (!TravelerTrailComponents(decal, mist)) return false;
        visualDecal = (CDecalComponent)decal;visualMist = (CParticleComponent)mist;
        // Native drawableFlags omit DF_IsVisible in BOTH generated components.
        // Visibility and enabled/simulation state are distinct native contracts.
        if (!visualDecal || !visualMist || visualDecal.IsVisible() || visualMist.IsVisible() ||
            !visualDecal.diffuseTexture || !visualMist.particleSystem || visualMist.particleSystem.visibleThroughWalls) return false;
        decal.SetShouldSave(false);mist.SetShouldSave(false);
        decal.SetEnabled(false);mist.SetEnabled(false);
        return true;
    }
    function TravelerTrailShow(game : CR4Game, snapshot : TravelerGroundGuidance, epoch : int, started : int, optional requireNextContent : bool) : bool
    {
        var decal, mist : CComponent;
        var visualDecal : CDecalComponent;
        var visualMist : CParticleComponent;
        if (!TravelerTrailComponents(decal, mist) || !game.TravelerWorldTrailCurrent(snapshot, epoch, started, requireNextContent)) return false;
        visualDecal = (CDecalComponent)decal;visualMist = (CParticleComponent)mist;
        if (!visualDecal || !visualMist) return false;
        decal.SetEnabled(true);
        if (!game.TravelerWorldTrailCurrent(snapshot, epoch, started, requireNextContent)) { TravelerTrailHide();return false; }
        visualDecal.SetVisible(true);
        if (!game.TravelerWorldTrailCurrent(snapshot, epoch, started, requireNextContent)) { TravelerTrailHide();return false; }
        mist.SetEnabled(true);
        if (!game.TravelerWorldTrailCurrent(snapshot, epoch, started, requireNextContent)) { TravelerTrailHide();return false; }
        visualMist.SetVisible(true);
        if (!game.TravelerWorldTrailCurrent(snapshot, epoch, started, requireNextContent)) { TravelerTrailHide();return false; }
        return true;
    }
    function TeleportWithRotation(position : Vector, rotation : EulerAngles) : void
    {
        if (visualEntity) visualEntity.TeleportWithRotation(position, rotation);
    }
    function Destroy() : void
    {
        var owned : CEntity;
        owned = visualEntity;visualEntity = NULL;
        if (owned) owned.Destroy();
    }
}

struct TravelerWorldTrailSample
{
    var valid : bool;
    var position, tangent : Vector;
}

// Eight discrete steps starting ahead of the nearest point on the ORIGINAL
// bounded 3D polyline. A short/degenerate route ends the trail, never extends it.
function traveler_world_trail_sample(points : array<Vector>, playerPosition : Vector, index : int) : TravelerWorldTrailSample
{
    var result : TravelerWorldTrailSample;
    var i, nearestSegment : int;
    var nearest, distance, length, t, denominator, remaining : float;
    var a, b, delta, projected : Vector;
    if (points.Size() < 2 || points.Size() > 64 || index < 0 || index >= 8 || !traveler_ground_position(playerPosition)) return result;
    nearest = 1000000.f;
    for (i = 0; i < points.Size()-1; i += 1)
    {
        a = points[i];b = points[i+1];
        if (!traveler_ground_position(a) || !traveler_ground_position(b)) return result;
        delta = b-a;denominator = VecDot(delta, delta);
        if (denominator <= 0.000001f) continue;
        t = VecDot(playerPosition-a, delta) / denominator;
        if (t < 0.f) t = 0.f;if (t > 1.f) t = 1.f;
        projected = a+delta*t;distance = VecDistance(playerPosition, projected);
        if (distance < nearest) { nearest = distance;nearestSegment = i;result.position = projected; }
    }
    if (nearest > 0.75f) return result;
    remaining = 0.6f + (float)index*1.2f;
    a = result.position;
    for (i = nearestSegment; i < points.Size()-1; i += 1)
    {
        b = points[i+1];delta = b-a;length = VecLength(delta);
        if (length > 0.000001f && remaining <= length)
        {
            if (delta.X*delta.X + delta.Y*delta.Y <= 0.000001f) return result;
            result.position = a+delta*(remaining/length);result.tangent = VecNormalize(delta);
            result.valid = true;return result;
        }
        remaining -= length;a = b;
    }
    return result;
}

@addField(CR4Game)
private var travelerWorldTrailEntities : array<TravelerWorldRouteFootprint>;
@addField(CR4Game)
private var travelerWorldTrailEpoch : int;
@addField(CR4Game)
private var travelerWorldTrailSerial : int;
@addField(CR4Game)
private var travelerWorldTrailElapsed : int;
@addField(CR4Game)
private var travelerWorldTrailBusy : bool;
@addField(CR4Game)
private var travelerWorldTrailSaving : bool;
@addField(CR4Game)
private var travelerWorldTrailAssetsMissing : bool;

@addMethod(CR4Game)
function TravelerWorldTrailClear() : void
{
    var old : array<TravelerWorldRouteFootprint>;
    var i : int;
    old = travelerWorldTrailEntities;
    travelerWorldTrailEntities.Clear();travelerWorldTrailSerial = 0;
    if (travelerWorldTrailEpoch < 2147483647) travelerWorldTrailEpoch += 1;
    // Detach before native destruction. Reentrant newer state is never cleared.
    for (i = 0; i < old.Size(); i += 1) if (old[i]) { old[i].TravelerTrailHide();old[i].Destroy(); }
}

@addMethod(CR4Game)
function TravelerWorldTrailCurrent(snapshot : TravelerGroundGuidance, epoch : int, started : int, optional requireNextContent : bool) : bool
{
    var mode : TravelerSharedPreferenceRead;
    var actor : CActor;
    var gui : CR4GuiManager;
    var now : int;
    var visible : bool;
    if (theGame != this || travelerWorldTrailEpoch != epoch || travelerWorldTrailSaving || !snapshot.active ||
        (requireNextContent && !snapshot.nextContentVerified) || snapshot.scope != "verified_local_corridor" || snapshot.status != "complete" || !snapshot.player ||
        snapshot.player != thePlayer || snapshot.world != GetWorld()) return false;
    actor = (CActor)snapshot.player;
    if (!actor || !actor.IsAlive() || thePlayer.IsInCombat()) return false;
    gui = GetGuiManager();if (!gui || gui.IsAnyMenu()) return false;
    mode = TravelerReadSharedPreference("world_route_mode");
    visible = mode.available && mode.reason != "invalid_stored_value" &&
        (mode.value == "always" || (mode.value == "witcher_senses" && IsFocusModeActive()));
    now = GetLocalTimeAsMilliseconds();
    if (!visible || now < started || now-started > 25 || GetWorld() != snapshot.world) return false;
    // Last pure fence follows ALL native getters, including senses, GUI and time.
    return theGame == this && travelerWorldTrailEpoch == epoch && !travelerWorldTrailSaving &&
        snapshot.player == thePlayer && TravelerGroundGuidanceIntent(snapshot.serial) &&
        (!requireNextContent || (snapshot.nextContentVerified && TravelerGroundGuidanceNextContentIntent(snapshot.serial)));
}

@addMethod(CR4Game)
function TravelerWorldTrailReject(epoch : int) : bool
{
    if (travelerWorldTrailEpoch == epoch) TravelerWorldTrailClear();
    return false;
}

@addMethod(CR4Game)
function TravelerWorldTrailRenderCurrent(optional requireNextContent : bool) : bool
{
    var snapshot : TravelerGroundGuidance;
    var sample : TravelerWorldTrailSample;
    var footprint : TravelerWorldRouteFootprint;
    var entityTemplate : CEntityTemplate;
    var created : CEntity;
    var position, hit, normal, forward, right, traceA, traceB : Vector;
    var rotation : EulerAngles;
    var i, epoch, started, newCount : int;
    var valid : bool;
    epoch = travelerWorldTrailEpoch;snapshot = TravelerGroundGuidanceRead();
    started = GetLocalTimeAsMilliseconds();
    if (!TravelerWorldTrailCurrent(snapshot, epoch, started, requireNextContent)) return TravelerWorldTrailReject(epoch);
    if (travelerWorldTrailSerial != snapshot.serial)
    {
        epoch += 1;TravelerWorldTrailClear();
        if (!TravelerWorldTrailCurrent(snapshot, epoch, started, requireNextContent)) return TravelerWorldTrailReject(epoch);
        travelerWorldTrailSerial = snapshot.serial;
    }
    position = snapshot.player.GetWorldPosition();
    if (!TravelerWorldTrailCurrent(snapshot, epoch, started, requireNextContent)) return TravelerWorldTrailReject(epoch);
    for (i = 0; i < 8; i += 1)
    {
        sample = traveler_world_trail_sample(snapshot.points, position, i);
        footprint = NULL;if (i < travelerWorldTrailEntities.Size()) footprint = travelerWorldTrailEntities[i];
        if (!sample.valid) { if (footprint) footprint.TravelerTrailHide();continue; }
        // Only a narrow trace around the producer's original Z. No arbitrary
        // highest/lowest-floor projection, no fallback onto another floor.
        traceA = sample.position;traceB = sample.position;traceA.Z += 0.35f;traceB.Z -= 0.35f;
        valid = snapshot.world.StaticTrace(traceA, traceB, hit, normal);
        if (!TravelerWorldTrailCurrent(snapshot, epoch, started, requireNextContent)) return TravelerWorldTrailReject(epoch);
        if (!valid || !traveler_ground_position(hit) || !traveler_ground_position(normal) ||
            VecDistance(hit, sample.position) > 0.2f || normal.Z < 0.8f || AbsF(VecLength(normal)-1.f) > 0.1f)
        { if (footprint) footprint.TravelerTrailHide();continue; }
        rotation.Yaw = VecHeading(sample.tangent);rotation.Pitch = 0.f;rotation.Roll = 0.f;
        forward = RotForward(rotation);right = RotRight(rotation);
        rotation.Pitch = -Rad2Deg(AtanF(VecDot(normal, forward), normal.Z));
        rotation.Roll = Rad2Deg(AtanF(VecDot(normal, right), normal.Z));
        if (!footprint)
        {
            if (newCount >= 4) continue;
            if (i % 2 == 0) entityTemplate = (CEntityTemplate)LoadResource("gameplay/the_traveler/world_route/traveler_route_left.w2ent", true);
            else entityTemplate = (CEntityTemplate)LoadResource("gameplay/the_traveler/world_route/traveler_route_right.w2ent", true);
            if (!entityTemplate) { travelerWorldTrailAssetsMissing = true;return TravelerWorldTrailReject(epoch); }
            if (!TravelerWorldTrailCurrent(snapshot, epoch, started, requireNextContent)) return TravelerWorldTrailReject(epoch);
            created = CreateEntity(entityTemplate, hit, rotation, false, false, true, PM_DontPersist);
            newCount += 1;
            footprint = NULL;
            if (created) { footprint = new TravelerWorldRouteFootprint;footprint.visualEntity = created; }
            if (!footprint || !TravelerWorldTrailCurrent(snapshot, epoch, started, requireNextContent))
            { if (created) created.Destroy();return TravelerWorldTrailReject(epoch); }
            if (!footprint.TravelerTrailPrepare() || !TravelerWorldTrailCurrent(snapshot, epoch, started, requireNextContent))
            { footprint.Destroy();return TravelerWorldTrailReject(epoch); }
            // Native templates start invisible; no custom asset class is required.
            while (travelerWorldTrailEntities.Size() <= i) travelerWorldTrailEntities.PushBack(NULL);
            travelerWorldTrailEntities[i] = footprint;
        }
        footprint.TeleportWithRotation(hit, rotation);
        if (!TravelerWorldTrailCurrent(snapshot, epoch, started, requireNextContent)) return TravelerWorldTrailReject(epoch);
        if (!footprint.TravelerTrailShow(this, snapshot, epoch, started, requireNextContent) || !TravelerWorldTrailCurrent(snapshot, epoch, started, requireNextContent)) return TravelerWorldTrailReject(epoch);
    }
    if (!TravelerWorldTrailCurrent(snapshot, epoch, started, requireNextContent)) return TravelerWorldTrailReject(epoch);
    return true;
}

@addMethod(CR4Game)
function TravelerWorldTrailTick(optional requireNextContent : bool) : void
{
    var now : int;
    if (travelerWorldTrailBusy || travelerWorldTrailAssetsMissing || theGame != this || travelerWorldTrailEpoch == 2147483647) return;
    now = GetLocalTimeAsMilliseconds();
    if (now >= travelerWorldTrailElapsed && now-travelerWorldTrailElapsed < 250) return;
    travelerWorldTrailElapsed = now;travelerWorldTrailBusy = true;
    TravelerWorldTrailRenderCurrent(requireNextContent);
    travelerWorldTrailBusy = false;
}

@wrapMethod(CR4Game)
function OnSaveStarted(type : ESaveGameType)
{
    travelerWorldTrailSaving = true;TravelerWorldTrailClear();
    wrappedMethod(type);
}
@wrapMethod(CR4Game)
function OnSaveCompleted(type : ESaveGameType, succeeded : bool)
{
    wrappedMethod(type, succeeded);
    travelerWorldTrailSaving = false;
}
@wrapMethod(CR4Game)
function OnGameEnded()
{
    travelerWorldTrailSaving = true;TravelerWorldTrailClear();
    wrappedMethod();
}
@wrapMethod(CR4Game)
function OnGameStarted(restored : bool)
{
    wrappedMethod(restored);
    TravelerWorldTrailClear();travelerWorldTrailSaving = false;travelerWorldTrailAssetsMissing = false;
}
