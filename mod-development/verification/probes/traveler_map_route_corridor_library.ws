// Bounded center/target-only rejection evidence. native_z is valid only when
// z_return=true; the out variable is reset before every native height query.
function traveler_map_route_corridor_log_rejection(hx : int, hy : int, index : int, sample : Vector, zMin : float, zMax : float, zOk : bool, nativeZ : float, circleRejected : bool)
{
    var nodeLabel, reason, nativeZText, circleResult : string;
    nodeLabel = "target";
    if (index == 8)
    {
        nodeLabel = "center";
    }
    nativeZText = "unavailable";
    if (zOk)
    {
        nativeZText = "" + nativeZ;
    }
    circleResult = "unavailable";
    if (circleRejected)
    {
        circleResult = "false";
    }
    reason = "circle_rejected";
    if (!circleRejected)
    {
        reason = "compute_z_false";
        if (zOk)
        {
            reason = "z_out_of_band";
            if (nativeZ != nativeZ || AbsF(nativeZ) > 1000000.f)
            {
                reason = "invalid_native_z";
            }
        }
    }
    LogChannel('TheTravelerProbe', "CORRIDOR_NODE|hx=" + hx + "|hy=" + hy + "|node=" + nodeLabel + "|reason=" + reason + "|requested_x=" + sample.X + "|requested_y=" + sample.Y + "|z_min=" + zMin + "|z_max=" + zMax + "|z_return=" + zOk + "|native_z=" + nativeZText + "|circle_tested=" + circleRejected + "|circle_result=" + circleResult + "|ground_verified=false");
}

function traveler_map_route_solve_corridor(hx : int, hy : int) : TravelerMapRouteResult
{
    var result : TravelerMapRouteResult;
    var started : float;
    var localStarted : int;
    if (!theGame || !thePlayer)
    {
        result.status = "no_session";
        return result;
    }
    started = theGame.GetEngineTimeAsSeconds();
    localStarted = theGame.GetLocalTimeAsMilliseconds();
    return traveler_map_route_solve_corridor_budgeted(hx, hy, started, localStarted);
}

// One explicit four-heading batch shares the original 25ms wall deadline.
// No native query can start after a failed guard. Each heading remains <=122
// native calls under the original per-corridor 130-call budget helper.
function traveler_map_route_solve_corridor_scan() : TravelerMapRouteResult
{
    var result, attempt, guard : TravelerMapRouteResult;
    var started : float;
    var localStarted, direction, hx, hy, aggregateCalls : int;
    if (!theGame || !thePlayer)
    {
        result.status = "no_session";
        return result;
    }
    started = theGame.GetEngineTimeAsSeconds();
    localStarted = theGame.GetLocalTimeAsMilliseconds();
    for (direction = 0; direction < 4; direction += 1)
    {
        if (!theGame || !thePlayer)
        {
            result.status = "no_session";
            result.nativeCalls = aggregateCalls;
            result.engineSeconds = guard.engineSeconds;
            result.localMilliseconds = guard.localMilliseconds;
            return result;
        }
        if (!traveler_map_route_budget_ok(started, localStarted, 0, false, "scan_before_heading", guard))
        {
            guard.nativeCalls = aggregateCalls;
            return guard;
        }
        hx = 1;
        hy = 0;
        if (direction == 1)
        {
            hx = 0;
            hy = 1;
        }
        if (direction == 2)
        {
            hx = -1;
            hy = 0;
        }
        if (direction == 3)
        {
            hx = 0;
            hy = -1;
        }
        attempt = traveler_map_route_solve_corridor_budgeted(hx, hy, started, localStarted);
        if (attempt.nativeCalls < 0 || attempt.nativeCalls > 122 || aggregateCalls > 488 - attempt.nativeCalls)
        {
            result.status = "call_cap";
            result.nativeCalls = aggregateCalls;
            return result;
        }
        aggregateCalls += attempt.nativeCalls;
        LogChannel('TheTravelerProbe', "CORRIDOR_SCAN|hx=" + hx + "|hy=" + hy + "|status=" + attempt.status + "|calls=" + attempt.nativeCalls + "|aggregate_calls=" + aggregateCalls + "|candidate_complete=" + (attempt.status == "complete") + "|ground_verified=false");
        if (!theGame || !thePlayer)
        {
            result.status = "no_session";
            result.nativeCalls = aggregateCalls;
            result.engineSeconds = attempt.engineSeconds;
            result.localMilliseconds = attempt.localMilliseconds;
            return result;
        }
        if (!traveler_map_route_budget_ok(started, localStarted, 0, false, "scan_after_heading", guard))
        {
            guard.nativeCalls = aggregateCalls;
            return guard;
        }
        attempt.engineSeconds = guard.engineSeconds;
        attempt.localMilliseconds = guard.localMilliseconds;
        if (attempt.status == "complete" || attempt.status == "time_budget" || attempt.status == "invalid_clock" || attempt.status == "call_cap" || attempt.status == "no_session" || attempt.status == "no_world" || attempt.status == "invalid_position" || attempt.status == "invalid_sample_position")
        {
            attempt.nativeCalls = aggregateCalls;
            return attempt;
        }
    }
    if (!theGame || !thePlayer)
    {
        result.status = "no_session";
        result.nativeCalls = aggregateCalls;
        result.engineSeconds = guard.engineSeconds;
        result.localMilliseconds = guard.localMilliseconds;
        return result;
    }
    if (!traveler_map_route_budget_ok(started, localStarted, 0, false, "scan_before_publish", result))
    {
        result.nativeCalls = aggregateCalls;
        return result;
    }
    result.status = "no_corridor_available";
    result.nativeCalls = aggregateCalls;
    return result;
}

// Explicit 14m native-navigation corridor. Shares TravelerMapRouteResult and
// traveler_map_route_budget_ok with the unchanged short-route library.
// Eight forward columns by three lateral rows, original 2m samples only.
// At most 24 Z + 24 circle + 74 directed cardinal line queries = 122 calls.
// No autoexecution, actor/tracking/save writes, smoothing or partial geometry.
function traveler_map_route_solve_corridor_budgeted(hx : int, hy : int, started : float, localStarted : int) : TravelerMapRouteResult
{
    var result : TravelerMapRouteResult;
    var world : CWorld;
    var origin, sample : Vector;
    var points, route : array<Vector>;
    var clear, settled, visited, edgeTested, edgeAllowed : array<bool>;
    var columns, parents, reverseRoute : array<int>;
    var distances, edgeCosts : array<float>;
    var zOk, circleOk, lineOk, adjacent, reconstructed : bool;
    var zMin, zMax, nativeZ, bestDistance, candidate, edgeLength, elapsed, finished : float;
    var row, column, i, j, iteration, best, target, edge, current, predecessor, step, calls, localFinished, localElapsed : int;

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
    if (!((hx == 1 && hy == 0) || (hx == -1 && hy == 0) || (hx == 0 && hy == 1) || (hx == 0 && hy == -1)))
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
    calls = 0;
    target = 15;
    zMin = origin.Z - 1.f;
    zMax = origin.Z + 1.f;

    // Unvalidated XY samples remain clear=false and cannot become route points.
    for (row = 0; row < 3; row += 1)
    {
        for (column = 0; column < 8; column += 1)
        {
            sample = origin + Vector(hx * column * 2.f - hy * (row - 1) * 2.f, hy * column * 2.f + hx * (row - 1) * 2.f, 0.f);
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
    for (i = 0; i < 576; i += 1)
    {
        edgeTested.PushBack(false);
        edgeAllowed.PushBack(false);
        edgeCosts.PushBack(0.f);
    }

    for (i = 0; i < 24; i += 1)
    {
        sample = points[i];
        if (!traveler_map_route_budget_ok(started, localStarted, calls, true, "before_z", result))
        {
            return result;
        }
        nativeZ = 0.f;
        zOk = world.NavigationComputeZ(sample, zMin, zMax, nativeZ);
        calls += 1;
        if (!traveler_map_route_budget_ok(started, localStarted, calls, false, "after_z", result))
        {
            return result;
        }
        if (!zOk || nativeZ != nativeZ || AbsF(nativeZ) > 1000000.f || nativeZ < zMin || nativeZ > zMax)
        {
            if (i == 8 || i == target)
            {
                traveler_map_route_corridor_log_rejection(hx, hy, i, sample, zMin, zMax, zOk, nativeZ, false);
            }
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
        if (!circleOk && (i == 8 || i == target))
        {
            traveler_map_route_corridor_log_rejection(hx, hy, i, sample, zMin, zMax, zOk, nativeZ, true);
        }
    }
    if (!clear[8])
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

    for (i = 0; i < 24; i += 1)
    {
        for (j = 0; j < 24; j += 1)
        {
            adjacent = (j == i + 1 && columns[i] < 7) || (j == i - 1 && columns[i] > 0) || j == i + 8 || j == i - 8;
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
            edge = i * 24 + j;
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

    distances[8] = 0.f;
    // Strict comparisons + ascending node indices make equal-cost ties stable.
    for (iteration = 0; iteration < 24; iteration += 1)
    {
        if (!traveler_map_route_budget_ok(started, localStarted, calls, false, "dijkstra", result))
        {
            return result;
        }
        best = -1;
        bestDistance = 1000000.f;
        for (i = 0; i < 24; i += 1)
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
        for (j = 0; j < 24; j += 1)
        {
            edge = best * 24 + j;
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
    for (step = 0; step < 24; step += 1)
    {
        if (!traveler_map_route_budget_ok(started, localStarted, calls, false, "reconstruct", result))
        {
            return result;
        }
        if (current < 0 || current >= 24 || !clear[current] || visited[current])
        {
            result.status = "invalid_reconstruction";
            result.nativeCalls = calls;
            return result;
        }
        visited[current] = true;
        reverseRoute.PushBack(current);
        if (current == 8)
        {
            reconstructed = true;
            break;
        }
        predecessor = parents[current];
        if (predecessor < 0 || predecessor >= 24)
        {
            result.status = "invalid_reconstruction";
            result.nativeCalls = calls;
            return result;
        }
        edge = predecessor * 24 + current;
        if (!edgeTested[edge] || !edgeAllowed[edge])
        {
            result.status = "invalid_reconstruction";
            result.nativeCalls = calls;
            return result;
        }
        current = predecessor;
    }
    if (!reconstructed || reverseRoute.Size() < 2 || reverseRoute.Size() > 24)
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
