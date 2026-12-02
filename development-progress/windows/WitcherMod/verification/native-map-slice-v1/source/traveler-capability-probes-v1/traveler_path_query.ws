// Explicit, read-only native navigation capability probe. Isolated build only.
// GetPath is a VOLUMETRIC candidate, not certified Geralt/horse ground routing.
// Output stays in a diagnostic channel. No route, HUD, marker or world rendering.

exec function traveler_probe_position()
{
    var world : CWorld;
    var position : Vector;

    if (!theGame || !thePlayer)
    {
        LogChannel('TheTravelerProbe', "POSITION|status=no_session");
        return;
    }
    world = theGame.GetWorld();
    if (!world)
    {
        LogChannel('TheTravelerProbe', "POSITION|status=no_world");
        return;
    }
    position = thePlayer.GetWorldPosition();
    LogChannel('TheTravelerProbe', "POSITION|world=" + world.GetDepotPath() + "|x=" + position.X + "|y=" + position.Y + "|z=" + position.Z);
}

exec function traveler_probe_path(targetWorld : string, x : float, y : float, z : float)
{
    var world : CWorld;
    var manager : CVolumePathManager;
    var start, target, point : Vector;
    var points : array<Vector>;
    var queryOk, directSegment, segment : bool;
    var started, elapsed, span, segmentLength, candidateLength : float;
    var i : int;

    if (!theGame || !thePlayer)
    {
        LogChannel('TheTravelerProbe', "PATH|status=no_session|ground_verified=false");
        return;
    }
    world = theGame.GetWorld();
    if (!world)
    {
        LogChannel('TheTravelerProbe', "PATH|status=no_world|ground_verified=false");
        return;
    }
    if (targetWorld != world.GetDepotPath())
    {
        LogChannel('TheTravelerProbe', "PATH|status=world_mismatch|ground_verified=false");
        return;
    }
    if (x != x || y != y || z != z || AbsF(x) > 1000000.f || AbsF(y) > 1000000.f || AbsF(z) > 1000000.f)
    {
        LogChannel('TheTravelerProbe', "PATH|status=invalid_target|ground_verified=false");
        return;
    }
    start = thePlayer.GetWorldPosition();
    target = Vector(x, y, z);
    span = VecDistance(start, target);
    if (span < 0.1f || span > 30.f)
    {
        LogChannel('TheTravelerProbe', "PATH|status=span_rejected|span=" + span + "|ground_verified=false");
        return;
    }
    manager = theGame.GetVolumePathManager();
    if (!manager)
    {
        LogChannel('TheTravelerProbe', "PATH|status=no_volume_manager|ground_verified=false");
        return;
    }

    started = theGame.GetEngineTimeAsSeconds();
    directSegment = world.NavigationLineTest(start, target, 0.4f);
    queryOk = manager.GetPath(start, target, points);
    elapsed = theGame.GetEngineTimeAsSeconds() - started;
    LogChannel('TheTravelerProbe', "PATH|status=query_returned|world=" + world.GetDepotPath() + "|span=" + span + "|direct_segment=" + directSegment + "|volume_success=" + queryOk + "|point_count=" + points.Size() + "|seconds=" + elapsed + "|ground_verified=false");

    // Failure/empty/oversized results are retained as unknown. Never invent links.
    if (!queryOk || points.Size() < 2 || points.Size() > 64)
    {
        LogChannel('TheTravelerProbe', "PATH|status=no_usable_candidate|ground_verified=false");
        return;
    }
    // Keep diagnostic line queries local even if the native candidate wanders.
    for (i = 0; i < points.Size(); i += 1)
    {
        point = points[i];
        if (point.X != point.X || point.Y != point.Y || point.Z != point.Z || AbsF(point.X) > 1000000.f || AbsF(point.Y) > 1000000.f || AbsF(point.Z) > 1000000.f || VecDistance(start, point) > 60.f)
        {
            LogChannel('TheTravelerProbe', "PATH|status=candidate_out_of_bounds|ground_verified=false");
            return;
        }
    }
    candidateLength = 0.f;
    for (i = 0; i < points.Size(); i += 1)
    {
        point = points[i];
        LogChannel('TheTravelerProbe', "POINT|index=" + i + "|x=" + point.X + "|y=" + point.Y + "|z=" + point.Z);
        if (i > 0)
        {
            segmentLength = VecDistance(points[i - 1], point);
            candidateLength += segmentLength;
            segment = world.NavigationLineTest(points[i - 1], point, 0.4f);
            LogChannel('TheTravelerProbe', "SEGMENT|index=" + i + "|nav_line=" + segment + "|length=" + segmentLength);
        }
    }
    LogChannel('TheTravelerProbe', "PATH|status=candidate_logged|length=" + candidateLength + "|start_gap=" + VecDistance(start, points[0]) + "|end_gap=" + VecDistance(target, points[points.Size() - 1]) + "|ground_verified=false");
}
