// Explicit read-only LOCAL route candidate, isolated build only.
// Fixed 5x5 grid, original Z band, native directed cardinal links; no fallback.
// At most 25 Z + 25 circle + 80 directed line calls. No actor/UI/save writes.

function traveler_local_route_budget_ok(started : float, localStarted : int, calls : int, requireCapacity : bool, stage : string) : bool
{
    var now, elapsed : float;
    var localNow, localElapsed : int;
    if (calls < 0 || calls > 130 || (requireCapacity && calls >= 130))
    {
        LogChannel('TheTravelerProbe', "LOCAL_ROUTE|status=call_cap|stage=" + stage + "|native_calls=" + calls + "|local_only=true|read_only=true|ground_verified=false");
        return false;
    }
    now = theGame.GetEngineTimeAsSeconds();
    localNow = theGame.GetLocalTimeAsMilliseconds();
    // Check ordering/sign before subtracting signed millisecond counters.
    if (localStarted < 0 || localNow < localStarted || now != now || AbsF(now) > 1000000000.f || started != started || AbsF(started) > 1000000000.f || now < started)
    {
        LogChannel('TheTravelerProbe', "LOCAL_ROUTE|status=invalid_clock|stage=" + stage + "|local_start=" + localStarted + "|local_now=" + localNow + "|native_calls=" + calls + "|local_only=true|read_only=true|ground_verified=false");
        return false;
    }
    elapsed = now - started;
    localElapsed = localNow - localStarted;
    if (elapsed > 0.025f || localElapsed > 25)
    {
        LogChannel('TheTravelerProbe', "LOCAL_ROUTE|status=time_budget|stage=" + stage + "|engine_seconds=" + elapsed + "|local_ms=" + localElapsed + "|native_calls=" + calls + "|local_only=true|read_only=true|ground_verified=false");
        return false;
    }
    return true;
}

exec function traveler_probe_local_route(dx : int, dy : int)
{
    var world : CWorld;
    var origin, sample : Vector;
    var points, route : array<Vector>;
    var clear, settled, visited, edgeTested, edgeAllowed : array<bool>;
    var columns, parents, reverseRoute : array<int>;
    var distances, edgeCosts : array<float>;
    var zOk, circleOk, lineOk, adjacent, reconstructed : bool;
    var started, zMin, zMax, nativeZ, bestDistance, candidate, edgeLength, elapsed, finished : float;
    var row, column, i, j, iteration, best, target, edge, current, predecessor, step, calls, localStarted, localFinished, localElapsed : int;

    if (!theGame || !thePlayer)
    {
        LogChannel('TheTravelerProbe', "LOCAL_ROUTE|status=no_session|local_only=true|read_only=true|ground_verified=false");
        return;
    }
    world = theGame.GetWorld();
    if (!world)
    {
        LogChannel('TheTravelerProbe', "LOCAL_ROUTE|status=no_world|local_only=true|read_only=true|ground_verified=false");
        return;
    }
    if (dx < -2 || dx > 2 || dy < -2 || dy > 2 || (dx == 0 && dy == 0))
    {
        LogChannel('TheTravelerProbe', "LOCAL_ROUTE|status=invalid_target|local_only=true|read_only=true|ground_verified=false");
        return;
    }
    origin = thePlayer.GetWorldPosition();
    if (origin.X != origin.X || origin.Y != origin.Y || origin.Z != origin.Z || AbsF(origin.X) > 1000000.f || AbsF(origin.Y) > 1000000.f || AbsF(origin.Z) > 1000000.f)
    {
        LogChannel('TheTravelerProbe', "LOCAL_ROUTE|status=invalid_position|local_only=true|read_only=true|ground_verified=false");
        return;
    }
    started = theGame.GetEngineTimeAsSeconds();
    localStarted = theGame.GetLocalTimeAsMilliseconds();
    calls = 0;
    target = (dy + 2) * 5 + dx + 2;
    zMin = origin.Z - 1.f;
    zMax = origin.Z + 1.f;

    // Unvalidated XY samples remain clear=false and cannot become route points.
    for (row = 0; row < 5; row += 1)
    {
        for (column = 0; column < 5; column += 1)
        {
            sample = origin + Vector((column - 2) * 2.f, (row - 2) * 2.f, 0.f);
            if (sample.X != sample.X || sample.Y != sample.Y || sample.Z != sample.Z || AbsF(sample.X) > 1000000.f || AbsF(sample.Y) > 1000000.f || AbsF(sample.Z) > 1000000.f)
            {
                LogChannel('TheTravelerProbe', "LOCAL_ROUTE|status=invalid_sample_position|local_only=true|read_only=true|ground_verified=false");
                return;
            }
            points.PushBack(sample);
            columns.PushBack(column);
            clear.PushBack(false);
            settled.PushBack(false);
            visited.PushBack(false);
            parents.PushBack(-1);
            distances.PushBack(1000000.f);
        }
    }
    for (i = 0; i < 625; i += 1)
    {
        edgeTested.PushBack(false);
        edgeAllowed.PushBack(false);
        edgeCosts.PushBack(0.f);
    }

    for (i = 0; i < 25; i += 1)
    {
        sample = points[i];
        if (!traveler_local_route_budget_ok(started, localStarted, calls, true, "before_z"))
        {
            return;
        }
        zOk = world.NavigationComputeZ(sample, zMin, zMax, nativeZ);
        calls += 1;
        if (!traveler_local_route_budget_ok(started, localStarted, calls, false, "after_z"))
        {
            return;
        }
        if (!zOk || nativeZ != nativeZ || AbsF(nativeZ) > 1000000.f || nativeZ < zMin || nativeZ > zMax)
        {
            continue;
        }
        sample.Z = nativeZ;
        if (!traveler_local_route_budget_ok(started, localStarted, calls, true, "before_circle"))
        {
            return;
        }
        circleOk = world.NavigationCircleTest(sample, 0.4f, false);
        calls += 1;
        if (!traveler_local_route_budget_ok(started, localStarted, calls, false, "after_circle"))
        {
            return;
        }
        points[i] = sample;
        clear[i] = circleOk;
    }
    if (!clear[12])
    {
        LogChannel('TheTravelerProbe', "LOCAL_ROUTE|status=center_unavailable|native_calls=" + calls + "|local_only=true|read_only=true|ground_verified=false");
        return;
    }
    if (!clear[target])
    {
        LogChannel('TheTravelerProbe', "LOCAL_ROUTE|status=target_unavailable|native_calls=" + calls + "|local_only=true|read_only=true|ground_verified=false");
        return;
    }

    for (i = 0; i < 25; i += 1)
    {
        for (j = 0; j < 25; j += 1)
        {
            adjacent = (j == i + 1 && columns[i] < 4) || (j == i - 1 && columns[i] > 0) || j == i + 5 || j == i - 5;
            if (!adjacent || !clear[i] || !clear[j])
            {
                continue;
            }
            if (AbsF(points[i].Z - points[j].Z) > 0.6f)
            {
                continue;
            }
            if (!traveler_local_route_budget_ok(started, localStarted, calls, true, "before_line"))
            {
                return;
            }
            lineOk = world.NavigationLineTest(points[i], points[j], 0.4f, false, false, false);
            calls += 1;
            if (!traveler_local_route_budget_ok(started, localStarted, calls, false, "after_line"))
            {
                return;
            }
            edge = i * 25 + j;
            edgeTested[edge] = true;
            edgeAllowed[edge] = lineOk;
            if (lineOk)
            {
                edgeLength = VecDistance(points[i], points[j]);
                if (edgeLength != edgeLength || edgeLength <= 0.f || edgeLength > 3.f)
                {
                    LogChannel('TheTravelerProbe', "LOCAL_ROUTE|status=invalid_edge_cost|local_only=true|read_only=true|ground_verified=false");
                    return;
                }
                edgeCosts[edge] = edgeLength;
            }
        }
    }

    distances[12] = 0.f;
    // Strict comparisons + ascending node indices make equal-cost ties stable.
    for (iteration = 0; iteration < 25; iteration += 1)
    {
        if (!traveler_local_route_budget_ok(started, localStarted, calls, false, "dijkstra"))
        {
            return;
        }
        best = -1;
        bestDistance = 1000000.f;
        for (i = 0; i < 25; i += 1)
        {
            if (clear[i] && !settled[i] && distances[i] < bestDistance)
            {
                best = i;
                bestDistance = distances[i];
            }
        }
        if (best < 0)
        {
            break;
        }
        settled[best] = true;
        if (best == target)
        {
            break;
        }
        for (j = 0; j < 25; j += 1)
        {
            edge = best * 25 + j;
            if (clear[j] && !settled[j] && edgeTested[edge] && edgeAllowed[edge])
            {
                candidate = bestDistance + edgeCosts[edge];
                if (candidate < distances[j])
                {
                    distances[j] = candidate;
                    parents[j] = best;
                }
            }
        }
    }
    if (!settled[target])
    {
        LogChannel('TheTravelerProbe', "LOCAL_ROUTE|status=disconnected|native_calls=" + calls + "|local_only=true|read_only=true|ground_verified=false");
        return;
    }

    current = target;
    reconstructed = false;
    for (step = 0; step < 25; step += 1)
    {
        if (!traveler_local_route_budget_ok(started, localStarted, calls, false, "reconstruct"))
        {
            return;
        }
        if (current < 0 || current >= 25 || !clear[current] || visited[current])
        {
            LogChannel('TheTravelerProbe', "LOCAL_ROUTE|status=invalid_reconstruction|local_only=true|read_only=true|ground_verified=false");
            return;
        }
        visited[current] = true;
        reverseRoute.PushBack(current);
        if (current == 12)
        {
            reconstructed = true;
            break;
        }
        predecessor = parents[current];
        if (predecessor < 0 || predecessor >= 25)
        {
            LogChannel('TheTravelerProbe', "LOCAL_ROUTE|status=invalid_reconstruction|local_only=true|read_only=true|ground_verified=false");
            return;
        }
        edge = predecessor * 25 + current;
        if (!edgeTested[edge] || !edgeAllowed[edge])
        {
            LogChannel('TheTravelerProbe', "LOCAL_ROUTE|status=invalid_reconstruction|local_only=true|read_only=true|ground_verified=false");
            return;
        }
        current = predecessor;
    }
    if (!reconstructed || reverseRoute.Size() < 2 || reverseRoute.Size() > 25)
    {
        LogChannel('TheTravelerProbe', "LOCAL_ROUTE|status=invalid_reconstruction|local_only=true|read_only=true|ground_verified=false");
        return;
    }
    for (i = 0; i < reverseRoute.Size(); i += 1)
    {
        route.PushBack(points[reverseRoute[reverseRoute.Size() - 1 - i]]);
    }
    if (!traveler_local_route_budget_ok(started, localStarted, calls, false, "before_publish"))
    {
        return;
    }
    finished = theGame.GetEngineTimeAsSeconds();
    localFinished = theGame.GetLocalTimeAsMilliseconds();
    if (localStarted < 0 || localFinished < localStarted || finished != finished || AbsF(finished) > 1000000000.f || finished < started)
    {
        LogChannel('TheTravelerProbe', "LOCAL_ROUTE|status=invalid_clock|stage=publish_measurement|local_only=true|read_only=true|ground_verified=false");
        return;
    }
    elapsed = finished - started;
    localElapsed = localFinished - localStarted;
    if (elapsed > 0.025f || localElapsed > 25)
    {
        LogChannel('TheTravelerProbe', "LOCAL_ROUTE|status=time_budget|stage=publish_measurement|native_calls=" + calls + "|local_only=true|read_only=true|ground_verified=false");
        return;
    }

    // Publish only the fully cached route, with no further queries or budget aborts.
    LogChannel('TheTravelerProbe', "LOCAL_ROUTE|status=validated|world=" + world.GetDepotPath() + "|dx=" + dx + "|dy=" + dy + "|point_count=" + route.Size() + "|length=" + distances[target] + "|native_calls=" + calls + "|engine_seconds=" + elapsed + "|local_ms=" + localElapsed + "|local_only=true|read_only=true|ground_verified=false");
    for (i = 0; i < route.Size(); i += 1)
    {
        sample = route[i];
        LogChannel('TheTravelerProbe', "LOCAL_ROUTE_POINT|index=" + i + "|node=" + reverseRoute[reverseRoute.Size() - 1 - i] + "|x=" + sample.X + "|y=" + sample.Y + "|z=" + sample.Z + "|local_only=true|read_only=true|ground_verified=false");
    }
    LogChannel('TheTravelerProbe', "LOCAL_ROUTE|status=complete|local_only=true|read_only=true|ground_verified=false");
}
