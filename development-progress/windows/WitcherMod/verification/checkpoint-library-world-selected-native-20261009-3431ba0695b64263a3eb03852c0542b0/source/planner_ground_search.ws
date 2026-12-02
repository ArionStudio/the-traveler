// Incremental directed FOOT corridor, using shipped CWorld navigation primitives.
// Caller owns current world/player/objective identity and must fence every Step.
// Local fast path <=32m; farther endpoints delegate to the bounded streamed frontier.
// Local width +/-4m, original +/-1m Z band, radius0.4m.
// <=85 nodes/296 directed edges, <=4 native queries per explicit step.
// No actor/tracking/save writes, duration model, horse or global-route claim.
struct TravelerGroundSearch
{
    var status : string;
    var isStreamed : bool;
    var streamed : TravelerStreamedGroundSearch;
    var points, route : array<Vector>;
    var clear, settled : array<bool>;
    var parents, edgeFrom, edgeTo : array<int>;
    var distances, edgeLength : array<float>;
    var origin, target : Vector;
    var columns, phase, cursor, direction, calls, steps, originIndex, targetIndex : int;
    var length : float;
}
function traveler_ground_scalar(value : float) : bool
{ return value == value && AbsF(value) <= 1000000.f; }
function traveler_ground_position(value : Vector) : bool
{ return traveler_ground_scalar(value.X) && traveler_ground_scalar(value.Y) && traveler_ground_scalar(value.Z); }
function traveler_ground_begin(origin : Vector, target : Vector) : TravelerGroundSearch
{
    var work : TravelerGroundSearch;
    var sample : Vector;
    var distance, forwardX, forwardY, spacing, lateral : float;
    var column, row : int;
    work.status = "invalid_position";
    if (!traveler_ground_position(origin) || !traveler_ground_position(target)) return work;
    work.origin = origin; work.target = target;
    distance = VecDistance2D(origin, target);
    if (!traveler_ground_scalar(distance) || distance < 0.1f) { work.status = "already_near_marker"; return work; }
    if (distance > 32.f)
    {
        work.isStreamed = true;work.streamed = traveler_streamed_ground_begin(origin, target);work.status = work.streamed.status;
        return work;
    }
    if (AbsF(target.Z - origin.Z) > 1.f) { work.status = "outside_original_z_band"; return work; }
    work.columns = 2;
    while (work.columns < 17 && (work.columns - 1) * 2.f < distance) work.columns += 1;
    spacing = distance / (work.columns - 1);
    forwardX = (target.X - origin.X) / distance;
    forwardY = (target.Y - origin.Y) / distance;
    for (column = 0; column < work.columns; column += 1)
    {
        for (row = 0; row < 5; row += 1)
        {
            lateral = (row - 2) * 2.f;
            sample.X = origin.X + forwardX * column * spacing - forwardY * lateral;
            sample.Y = origin.Y + forwardY * column * spacing + forwardX * lateral;
            sample.Z = origin.Z;
            if (!traveler_ground_position(sample)) { work.status = "invalid_position"; return work; }
            work.points.PushBack(sample);work.clear.PushBack(false);work.settled.PushBack(false);
            work.parents.PushBack(-1);work.distances.PushBack(1000000.f);
        }
    }
    work.originIndex = 2;work.targetIndex = work.points.Size() - 3;
    // Preserve original exact marker XY rather than grid arithmetic rounding.
    sample = work.points[work.targetIndex];sample.X = target.X;sample.Y = target.Y;work.points[work.targetIndex] = sample;
    work.status = "pending";
    return work;
}
function traveler_ground_frame_budget(game : CR4Game, started : int) : bool
{
    var now : int;
    if (!game || theGame != game || started < 0) return false;
    now = game.GetLocalTimeAsMilliseconds();
    return theGame == game && now >= started && now - started <= 25;
}
function traveler_ground_step(work : TravelerGroundSearch, world : CWorld, game : CR4Game, menu : CR4MapMenu, requestId : int, context : string) : TravelerGroundSearch
{
    var sample : Vector;
    var nativeZ, edgeLength, bestDistance, candidate : float;
    var started, queries, scans, count, other, row, i, best, cursor, previous : int;
    var allowed : bool;
    var reverse : array<int>;
    if (work.status != "pending") return work;
    if (work.isStreamed)
    {
        work.streamed = traveler_streamed_ground_step(work.streamed, world, game, menu, requestId, context);
        work.status = work.streamed.status;work.calls = work.streamed.calls;work.steps = work.streamed.steps;work.length = work.streamed.length;
        if (work.status == "complete") work.route = work.streamed.route;else work.route.Clear();
        return work;
    }
    if (!menu || !menu.TravelerGroundIntent(requestId, context) || !world || !game || theGame != game || game.GetWorld() != world) { work.status = "context_changed"; return work; }
    count = work.points.Size();
    if (count < 10 || count > 85 || work.columns < 2 || work.columns > 17 || count != work.columns * 5 ||
        work.originIndex != 2 || work.targetIndex != count - 3 || !traveler_ground_position(work.origin) || !traveler_ground_position(work.target) || work.route.Size() > 64 ||
        work.clear.Size() != count || work.settled.Size() != count || work.parents.Size() != count || work.distances.Size() != count ||
        work.edgeFrom.Size() != work.edgeTo.Size() || work.edgeFrom.Size() != work.edgeLength.Size() || work.edgeFrom.Size() > 296 ||
        work.calls < 0 || work.calls > 466 || work.steps < 0 || work.steps >= 256 || work.phase < 0 || work.phase > 3 || work.cursor < 0 || work.cursor > count || work.direction < 0 || work.direction > 3)
    { work.status = "invalid_work_or_cap"; return work; }
    work.steps += 1;
    started = game.GetLocalTimeAsMilliseconds();
    if (!traveler_ground_frame_budget(game, started)) { work.status = "invalid_clock"; return work; }
    while (queries < 4 && scans < 512 && work.phase < 3)
    {
        scans += 1;
        if (!traveler_ground_frame_budget(game, started) || game.GetWorld() != world || theGame != game || !menu.TravelerGroundIntent(requestId, context))
        { work.status = "frame_budget_or_context"; return work; }
        if (work.phase < 2 && work.cursor == count)
        {
            if (!work.clear[work.originIndex] || !work.clear[work.targetIndex]) { work.status = "endpoint_not_walkable"; return work; }
            if (AbsF(work.points[work.originIndex].Z - work.origin.Z) > 0.6f || AbsF(work.points[work.targetIndex].Z - work.target.Z) > 0.6f)
            { work.status = "endpoint_floor_mismatch"; return work; }
            work.phase = 2;work.cursor = 0;
        }
        if (work.phase == 0)
        {
            sample = work.points[work.cursor];nativeZ = 0.f;
            if (work.calls >= 466) { work.status = "call_cap"; return work; }
            allowed = world.NavigationComputeZ(sample, work.origin.Z - 1.f, work.origin.Z + 1.f, nativeZ);
            queries += 1;work.calls += 1;
            if (!traveler_ground_frame_budget(game, started) || game.GetWorld() != world || theGame != game || !menu.TravelerGroundIntent(requestId, context))
            { work.status = "frame_budget_or_context"; return work; }
            if (allowed && traveler_ground_scalar(nativeZ) && nativeZ >= work.origin.Z - 1.f && nativeZ <= work.origin.Z + 1.f)
            { sample.Z = nativeZ;work.points[work.cursor] = sample;work.phase = 1; }
            else work.cursor += 1;
        }
        else if (work.phase == 1)
        {
            if (work.calls >= 466) { work.status = "call_cap"; return work; }
            allowed = world.NavigationCircleTest(work.points[work.cursor], 0.4f, false);
            queries += 1;work.calls += 1;
            if (!traveler_ground_frame_budget(game, started) || game.GetWorld() != world || theGame != game || !menu.TravelerGroundIntent(requestId, context))
            { work.status = "frame_budget_or_context"; return work; }
            work.clear[work.cursor] = allowed;work.cursor += 1;work.phase = 0;
        }
        else if (work.phase == 2)
        {
            if (work.cursor == count) { work.phase = 3;work.distances[work.originIndex] = 0.f;break; }
            row = work.cursor % 5;other = -1;
            if (work.direction == 0 && row < 4) other = work.cursor + 1;
            if (work.direction == 1 && row > 0) other = work.cursor - 1;
            if (work.direction == 2 && work.cursor + 5 < count) other = work.cursor + 5;
            if (work.direction == 3 && work.cursor >= 5) other = work.cursor - 5;
            if (other >= 0 && work.clear[work.cursor] && work.clear[other] && AbsF(work.points[work.cursor].Z - work.points[other].Z) <= 0.6f)
            {
                if (work.calls >= 466) { work.status = "call_cap"; return work; }
            allowed = world.NavigationLineTest(work.points[work.cursor], work.points[other], 0.4f, false, false, false);
                queries += 1;work.calls += 1;
                if (!traveler_ground_frame_budget(game, started) || game.GetWorld() != world || theGame != game || !menu.TravelerGroundIntent(requestId, context))
                { work.status = "frame_budget_or_context"; return work; }
                if (allowed)
                {
                    edgeLength = VecDistance(work.points[work.cursor], work.points[other]);
                    if (!traveler_ground_scalar(edgeLength) || edgeLength <= 0.f || edgeLength > 3.f) { work.status = "invalid_edge_length"; return work; }
                    work.edgeFrom.PushBack(work.cursor);work.edgeTo.PushBack(other);work.edgeLength.PushBack(edgeLength);
                }
            }
            work.direction += 1;
            if (work.direction == 4) { work.direction = 0;work.cursor += 1; }
        }
    }
    if (work.phase == 3)
    {
        best = -1;bestDistance = 1000000.f;
        for (i = 0; i < count; i += 1)
            if (work.clear[i] && !work.settled[i] && work.distances[i] < bestDistance) { best = i;bestDistance = work.distances[i]; }
        if (best < 0) { work.status = "no_path_within_local_corridor"; return work; }
        work.settled[best] = true;
        if (best == work.targetIndex)
        {
            cursor = best;
            for (i = 0; i < count; i += 1)
            {
                reverse.PushBack(cursor);
                if (cursor == work.originIndex) break;
                previous = work.parents[cursor];
                if (previous < 0 || previous >= count || previous == cursor) { work.status = "invalid_parent_chain"; return work; }
                cursor = previous;
            }
            if (cursor != work.originIndex || reverse.Size() < 2 || reverse.Size() > 64) { work.status = "route_point_bound"; return work; }
            work.length = bestDistance;
            for (i = reverse.Size() - 1; i >= 0; i -= 1) work.route.PushBack(work.points[reverse[i]]);
            if (!traveler_ground_frame_budget(game, started) || game.GetWorld() != world || theGame != game || !menu.TravelerGroundIntent(requestId, context))
            { work.route.Clear();work.status = "frame_budget_or_context";return work; }
            work.status = "complete";
        }
        else
        {
            for (i = 0; i < work.edgeFrom.Size(); i += 1)
            {
                other = work.edgeTo[i];
                if (work.edgeFrom[i] != best || work.settled[other]) continue;
                candidate = bestDistance + work.edgeLength[i];
                if (candidate < work.distances[other]) { work.distances[other] = candidate;work.parents[other] = best; }
            }
        }
    }
    if (!traveler_ground_frame_budget(game, started) || !menu.TravelerGroundIntent(requestId, context)) { work.route.Clear();work.status = "frame_budget_or_context"; }
    return work;
}
