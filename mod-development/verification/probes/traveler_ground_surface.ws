// Explicit local navigation-surface diagnostics. Isolated build only.
// Nine sample queries maximum; at most 9 Z + 9 circle + 8 line native calls.
// No route construction, world rendering, actor/quest state or save changes.

function traveler_surface_budget_ok(started : float, index : int, stage : string) : bool
{
    var now, elapsed : float;
    now = theGame.GetEngineTimeAsSeconds();
    elapsed = now - started;
    if (now != now || elapsed != elapsed || elapsed < 0.f || elapsed > 0.025f)
    {
        LogChannel('TheTravelerProbe', "SURFACE|status=time_budget|index=" + index + "|stage=" + stage + "|seconds=" + elapsed + "|ground_verified=false");
        return false;
    }
    return true;
}

exec function traveler_probe_ground_surface()
{
    var world : CWorld;
    var origin, center, sample : Vector;
    var offsets : array<Vector>;
    var started, zMin, zMax, nativeZ : float;
    var zOk, circleOk, lineOk : bool;
    var i : int;
    var prefix : string;

    if (!theGame || !thePlayer)
    {
        LogChannel('TheTravelerProbe', "SURFACE|status=no_session|ground_verified=false");
        return;
    }
    world = theGame.GetWorld();
    if (!world)
    {
        LogChannel('TheTravelerProbe', "SURFACE|status=no_world|ground_verified=false");
        return;
    }
    origin = thePlayer.GetWorldPosition();
    if (origin.X != origin.X || origin.Y != origin.Y || origin.Z != origin.Z || AbsF(origin.X) > 1000000.f || AbsF(origin.Y) > 1000000.f || AbsF(origin.Z) > 1000000.f)
    {
        LogChannel('TheTravelerProbe', "SURFACE|status=invalid_position|ground_verified=false");
        return;
    }
    LogChannel('TheTravelerProbe', "SURFACE_POSITION|world=" + world.GetDepotPath() + "|x=" + origin.X + "|y=" + origin.Y + "|z=" + origin.Z + "|ground_verified=false");
    zMin = origin.Z - 1.f;
    zMax = origin.Z + 1.f;
    offsets.PushBack(Vector(0.f, 0.f, 0.f));
    offsets.PushBack(Vector(2.f, 0.f, 0.f));
    offsets.PushBack(Vector(-2.f, 0.f, 0.f));
    offsets.PushBack(Vector(0.f, 2.f, 0.f));
    offsets.PushBack(Vector(0.f, -2.f, 0.f));
    offsets.PushBack(Vector(2.f, 2.f, 0.f));
    offsets.PushBack(Vector(2.f, -2.f, 0.f));
    offsets.PushBack(Vector(-2.f, 2.f, 0.f));
    offsets.PushBack(Vector(-2.f, -2.f, 0.f));
    started = theGame.GetEngineTimeAsSeconds();

    for (i = 0; i < 9; i += 1)
    {
        sample = origin + offsets[i];
        prefix = "SURFACE_NODE|index=" + i + "|x=" + sample.X + "|y=" + sample.Y;
        if (!traveler_surface_budget_ok(started, i, "before_z"))
        {
            return;
        }
        zOk = world.NavigationComputeZ(sample, zMin, zMax, nativeZ);
        if (!traveler_surface_budget_ok(started, i, "after_z"))
        {
            LogChannel('TheTravelerProbe', prefix + "|status=budget_after_z|z_return=" + zOk + "|circle_tested=false|line_tested=false|ground_verified=false");
            return;
        }
        if (!zOk)
        {
            LogChannel('TheTravelerProbe', prefix + "|status=z_unavailable|z_return=false|circle_tested=false|line_tested=false|ground_verified=false");
            if (i == 0)
            {
                return;
            }
            continue;
        }
        if (nativeZ != nativeZ || AbsF(nativeZ) > 1000000.f || nativeZ < zMin || nativeZ > zMax)
        {
            LogChannel('TheTravelerProbe', prefix + "|status=invalid_native_z|z_return=true|circle_tested=false|line_tested=false|ground_verified=false");
            if (i == 0)
            {
                return;
            }
            continue;
        }
        sample.Z = nativeZ;
        if (!traveler_surface_budget_ok(started, i, "before_circle"))
        {
            return;
        }
        circleOk = world.NavigationCircleTest(sample, 0.4f, false);
        if (!traveler_surface_budget_ok(started, i, "after_circle"))
        {
            LogChannel('TheTravelerProbe', prefix + "|status=budget_after_circle|z_return=true|circle_tested=true|circle_return=" + circleOk + "|line_tested=false|ground_verified=false");
            return;
        }
        if (!circleOk)
        {
            LogChannel('TheTravelerProbe', prefix + "|z=" + nativeZ + "|status=circle_blocked|z_return=true|circle_tested=true|circle_return=false|line_tested=false|ground_verified=false");
            if (i == 0)
            {
                return;
            }
            continue;
        }
        if (i == 0)
        {
            center = sample;
            LogChannel('TheTravelerProbe', prefix + "|z=" + nativeZ + "|status=center_clear|z_return=true|circle_tested=true|circle_return=true|line_tested=false|ground_verified=false");
            continue;
        }
        if (!traveler_surface_budget_ok(started, i, "before_line"))
        {
            return;
        }
        lineOk = world.NavigationLineTest(center, sample, 0.4f, false, false, false);
        if (!traveler_surface_budget_ok(started, i, "after_line"))
        {
            LogChannel('TheTravelerProbe', prefix + "|status=budget_after_line|z_return=true|circle_tested=true|circle_return=true|line_tested=true|line_return=" + lineOk + "|ground_verified=false");
            return;
        }
        if (!lineOk)
        {
            LogChannel('TheTravelerProbe', prefix + "|z=" + nativeZ + "|status=line_blocked|z_return=true|circle_tested=true|circle_return=true|line_tested=true|line_return=false|ground_verified=false");
            continue;
        }
        LogChannel('TheTravelerProbe', prefix + "|z=" + nativeZ + "|status=sample_clear|z_return=true|circle_tested=true|circle_return=true|line_tested=true|line_return=true|ground_verified=false");
    }
    LogChannel('TheTravelerProbe', "SURFACE|status=complete|sample_count=9|ground_verified=false");
}
