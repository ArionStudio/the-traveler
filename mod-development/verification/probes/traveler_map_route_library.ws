// Result-returning version of the bounded owned local solver. No autoexecution.
// The graph/navigation/budget decisions match traveler_local_route.ws.
// Result geometry stays empty until the entire solve and both clocks validate.
struct TravelerMapRouteResult
{
    var status, stage : string;
    var points : array<Vector>;
    var nativeCalls, localMilliseconds : int;
    var engineSeconds, length : float;
}

function traveler_map_route_budget_ok(started : float, localStarted : int, calls : int, requireCapacity : bool, stage : string, out result : TravelerMapRouteResult) : bool
{
    var now, elapsed : float;
    var localNow, localElapsed : int;
    result.nativeCalls = calls;
    result.stage = stage;
    if (calls < 0 || calls > 130 || (requireCapacity && calls >= 130))
    {
        result.status = "call_cap";
        return false;
    }
    now = theGame.GetEngineTimeAsSeconds();
    localNow = theGame.GetLocalTimeAsMilliseconds();
    // Check ordering/sign before subtracting signed millisecond counters.
    if (localStarted < 0 || localNow < localStarted || now != now || AbsF(now) > 1000000000.f || started != started || AbsF(started) > 1000000000.f || now < started)
    {
        result.status = "invalid_clock";
        return false;
    }
    elapsed = now - started;
    localElapsed = localNow - localStarted;
    result.engineSeconds = elapsed;
    result.localMilliseconds = localElapsed;
    if (elapsed > 0.025f || localElapsed > 25)
    {
        result.status = "time_budget";
        return false;
    }
    return true;
}

function traveler_map_route_solve_local(dx : int, dy : int) : TravelerMapRouteResult
{
    var result : TravelerMapRouteResult;
    var world : CWorld;
    var origin, sample : Vector;
    var points, route : array<Vector>;
    var clear, settled, visited, edgeTested, edgeAllowed : array<bool>;
    var columns, parents, reverseRoute : array<int>;
    var distances, edgeCosts : array<float>;
    var zOk, circleOk, lineOk, adjacent, reconstructed : bool;
    var started, zMin, zMax, nativeZ, bestDistance, candidate, edgeLength, elapsed, finished : float;
    var row, column, i, j, iteration, best, target, edge, current, predecessor, step, calls, localStarted, localFinished, localElapsed : int;

    result.status = "not_complete";
    if (!theGame || !thePlayer)
    {
        result.status = "no_session";
        result.nativeCalls = calls;
        return result;
    }
    world = theGame.GetWorld();
    if (!world)
    {
        result.status = "no_world";
        result.nativeCalls = calls;
        return result;
    }
    if (dx < -2 || dx > 2 || dy < -2 || dy > 2 || (dx == 0 && dy == 0))
    {
        result.status = "invalid_target";
        result.nativeCalls = calls;
        return result;
    }
    origin = thePlayer.GetWorldPosition();
    if (origin.X != origin.X || origin.Y != origin.Y || origin.Z != origin.Z || AbsF(origin.X) > 1000000.f || AbsF(origin.Y) > 1000000.f || AbsF(origin.Z) > 1000000.f)
    {
        result.status = "invalid_position";
        result.nativeCalls = calls;
        return result;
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
                result.status = "invalid_sample_position";
                result.nativeCalls = calls;
                return result;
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
        if (!traveler_map_route_budget_ok(started, localStarted, calls, true, "before_z", result))
        {
            return result;
        }
        zOk = world.NavigationComputeZ(sample, zMin, zMax, nativeZ);
        calls += 1;
        if (!traveler_map_route_budget_ok(started, localStarted, calls, false, "after_z", result))
        {
            return result;
        }
        if (!zOk || nativeZ != nativeZ || AbsF(nativeZ) > 1000000.f || nativeZ < zMin || nativeZ > zMax)
        {
            continue;
        }
        sample.Z = nativeZ;
        if (!traveler_map_route_budget_ok(started, localStarted, calls, true, "before_circle", result))
        {
            return result;
        }
        circleOk = world.NavigationCircleTest(sample, 0.4f, false);
        calls += 1;
        if (!traveler_map_route_budget_ok(started, localStarted, calls, false, "after_circle", result))
        {
            return result;
        }
        points[i] = sample;
        clear[i] = circleOk;
    }
    if (!clear[12])
    {
        result.status = "center_unavailable";
        result.nativeCalls = calls;
        return result;
    }
    if (!clear[target])
    {
        result.status = "target_unavailable";
        result.nativeCalls = calls;
        return result;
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
            if (!traveler_map_route_budget_ok(started, localStarted, calls, true, "before_line", result))
            {
                return result;
            }
            lineOk = world.NavigationLineTest(points[i], points[j], 0.4f, false, false, false);
            calls += 1;
            if (!traveler_map_route_budget_ok(started, localStarted, calls, false, "after_line", result))
            {
                return result;
            }
            edge = i * 25 + j;
            edgeTested[edge] = true;
            edgeAllowed[edge] = lineOk;
            if (lineOk)
            {
                edgeLength = VecDistance(points[i], points[j]);
                if (edgeLength != edgeLength || edgeLength <= 0.f || edgeLength > 3.f)
                {
                    result.status = "invalid_edge_cost";
                    result.nativeCalls = calls;
                    return result;
                }
                edgeCosts[edge] = edgeLength;
            }
        }
    }

    distances[12] = 0.f;
    // Strict comparisons + ascending node indices make equal-cost ties stable.
    for (iteration = 0; iteration < 25; iteration += 1)
    {
        if (!traveler_map_route_budget_ok(started, localStarted, calls, false, "dijkstra", result))
        {
            return result;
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
        result.status = "disconnected";
        result.nativeCalls = calls;
        return result;
    }

    current = target;
    reconstructed = false;
    for (step = 0; step < 25; step += 1)
    {
        if (!traveler_map_route_budget_ok(started, localStarted, calls, false, "reconstruct", result))
        {
            return result;
        }
        if (current < 0 || current >= 25 || !clear[current] || visited[current])
        {
            result.status = "invalid_reconstruction";
            result.nativeCalls = calls;
            return result;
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
            result.status = "invalid_reconstruction";
            result.nativeCalls = calls;
            return result;
        }
        edge = predecessor * 25 + current;
        if (!edgeTested[edge] || !edgeAllowed[edge])
        {
            result.status = "invalid_reconstruction";
            result.nativeCalls = calls;
            return result;
        }
        current = predecessor;
    }
    if (!reconstructed || reverseRoute.Size() < 2 || reverseRoute.Size() > 25)
    {
        result.status = "invalid_reconstruction";
        result.nativeCalls = calls;
        return result;
    }
    for (i = 0; i < reverseRoute.Size(); i += 1)
    {
        route.PushBack(points[reverseRoute[reverseRoute.Size() - 1 - i]]);
    }
    if (!traveler_map_route_budget_ok(started, localStarted, calls, false, "before_publish", result))
    {
        return result;
    }
    result.stage = "publish_measurement";
    finished = theGame.GetEngineTimeAsSeconds();
    localFinished = theGame.GetLocalTimeAsMilliseconds();
    if (localStarted < 0 || localFinished < localStarted || finished != finished || AbsF(finished) > 1000000000.f || finished < started)
    {
        result.status = "invalid_clock";
        result.nativeCalls = calls;
        return result;
    }
    elapsed = finished - started;
    localElapsed = localFinished - localStarted;
    result.engineSeconds = elapsed;
    result.localMilliseconds = localElapsed;
    if (elapsed > 0.025f || localElapsed > 25)
    {
        result.status = "time_budget";
        result.nativeCalls = calls;
        return result;
    }

    // Return only the fully cached, complete route. No partial geometry escapes.
    result.status = "complete";
    result.points = route;
    result.nativeCalls = calls;
    result.engineSeconds = elapsed;
    result.localMilliseconds = localElapsed;
    result.length = distances[target];
    return result;
}
