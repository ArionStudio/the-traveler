// Bounded streamed FOOT frontier. Exact destination, no partial-success geometry.
// <=2048m forward, +/-6m lateral, 4m forward/2m lateral cells, <=3591 nodes.
// Height grows from verified neighbours (+/-3m), not a guessed global floor.
// Four nav calls and512 bounded pure operations per Step;25ms after each read.
struct TravelerStreamedGroundSearch
{
    var status : string;
    var origin, target : Vector;
    var points, raw, route : array<Vector>;
    var known, settled : array<bool>;
    var parents, heap, trace : array<int>;
    var distances, scores : array<float>;
    var columns, phase, current, direction, neighbour, calls, steps, anchor, shortcut, settledCount, traceCursor : int;
    var length : float;
}
function traveler_streamed_score(work : TravelerStreamedGroundSearch, node : int) : float
{ return work.distances[node] + VecDistance2D(work.points[node], work.target); }
function traveler_streamed_push(work : TravelerStreamedGroundSearch, node : int) : TravelerStreamedGroundSearch
{
    var index, parentIndex, other : int;
    var score, otherScore : float;
    if (work.heap.Size() >= 16384) { work.status = "frontier_cap";return work; }
    score = traveler_streamed_score(work, node);work.heap.PushBack(node);work.scores.PushBack(score);index = work.heap.Size()-1;
    while (index > 0)
    {
        parentIndex = (index-1)/2;
        if (work.scores[parentIndex] <= score) break;
        other = work.heap[parentIndex];otherScore = work.scores[parentIndex];work.heap[parentIndex] = node;work.scores[parentIndex] = score;
        work.heap[index] = other;work.scores[index] = otherScore;index = parentIndex;
    }
    return work;
}
function traveler_streamed_pop(work : TravelerStreamedGroundSearch) : TravelerStreamedGroundSearch
{
    var size, index, childIndex, last, node : int;
    var score : float;
    size = work.heap.Size();
    if (size == 0) { work.status = "no_path_within_streamed_corridor";return work; }
    work.current = work.heap[0];last = work.heap[size-1];score = work.scores[size-1];
    work.heap.Erase(size-1);work.scores.Erase(size-1);size -= 1;index = 0;
    if (size == 0) return work;
    work.heap[0] = last;work.scores[0] = score;
    while (index*2+1 < size)
    {
        childIndex = index*2+1;
        if (childIndex+1 < size && work.scores[childIndex+1] < work.scores[childIndex]) childIndex += 1;
        if (work.scores[childIndex] >= score) break;
        node = work.heap[childIndex];work.heap[index] = node;work.scores[index] = work.scores[childIndex];
        work.heap[childIndex] = last;work.scores[childIndex] = score;index = childIndex;
    }
    return work;
}
function traveler_streamed_ground_begin(origin : Vector, target : Vector) : TravelerStreamedGroundSearch
{
    var work : TravelerStreamedGroundSearch;
    var sample : Vector;
    var distance, forwardX, forwardY, spacing, lateral : float;
    var column, row : int;
    work.status = "invalid_position";
    if (!traveler_ground_position(origin) || !traveler_ground_position(target)) return work;
    work.origin = origin;work.target = target;distance = VecDistance2D(origin, target);
    if (distance < 0.1f || distance > 2048.f) { work.status = "outside_streamed_range";return work; }
    work.columns = 2;
    while (work.columns < 513 && (work.columns-1)*4.f < distance) work.columns += 1;
    spacing = distance/(work.columns-1);forwardX = (target.X-origin.X)/distance;forwardY = (target.Y-origin.Y)/distance;
    for (column = 0; column < work.columns; column += 1)
        for (row = 0; row < 7; row += 1)
        {
            lateral = (row-3)*2.f;sample.X = origin.X+forwardX*column*spacing-forwardY*lateral;sample.Y = origin.Y+forwardY*column*spacing+forwardX*lateral;sample.Z = origin.Z;
            work.points.PushBack(sample);work.known.PushBack(false);work.settled.PushBack(false);work.parents.PushBack(-1);work.distances.PushBack(1000000.f);
        }
    sample = target;work.points[work.points.Size()-4] = sample;
    work.current = 3;work.neighbour = 3;work.phase = 2;work.status = "pending";
    return work;
}
function traveler_streamed_ground_step(work : TravelerStreamedGroundSearch, world : CWorld, game : CR4Game, menu : CR4MapMenu, requestId : int, context : string) : TravelerStreamedGroundSearch
{
    var started, queries, operations, count, row, other, i, cursor, previous : int;
    var sample : Vector;
    var nativeZ, cost, floorZ : float;
    var allowed : bool;
    var reverse : array<int>;
    if (work.status != "pending") return work;
    count = work.points.Size();
    if (!world || !game || theGame != game || !menu || !menu.TravelerGroundIntent(requestId, context) || game.GetWorld() != world) { work.status = "context_changed";return work; }
    if (work.columns < 2 || work.columns > 513 || count != work.columns*7 || count > 3591 || work.known.Size() != count || work.settled.Size() != count || work.parents.Size() != count || work.distances.Size() != count ||
        work.heap.Size() != work.scores.Size() || work.heap.Size() > 16384 || work.raw.Size() > 3591 || work.trace.Size() > 3591 || work.route.Size() > 64 || work.phase < 0 || work.phase > 7 || work.current < 0 || work.current >= count ||
        work.neighbour < 0 || work.neighbour >= count || work.direction < 0 || work.direction > 4 || work.calls < 0 || work.calls > 24000 || work.steps < 0 || work.steps >= 8192 || work.settledCount > count ||
        !traveler_ground_position(work.origin) || !traveler_ground_position(work.target)) { work.status = "invalid_work_or_cap";return work; }
    work.steps += 1;started = game.GetLocalTimeAsMilliseconds();
    while (queries < 4 && operations < 512 && work.status == "pending")
    {
        operations += 1;
        if (!traveler_ground_frame_budget(game, started) || game.GetWorld() != world || theGame != game || !menu.TravelerGroundIntent(requestId, context)) { work.route.Clear();work.status = "frame_budget_or_context";return work; }
        if (work.phase == 0)
        {
            work = traveler_streamed_pop(work);if (work.status != "pending") return work;
            if (work.current < 0 || work.current >= count) { work.status = "invalid_work_or_cap";return work; }
            if (work.settled[work.current]) continue;
            work.settled[work.current] = true;work.settledCount += 1;
            if (work.current == count-4) { work.phase = 5;work.traceCursor = count-4;continue; }
            work.direction = 0;work.phase = 1;
        }
        else if (work.phase == 1)
        {
            if (work.direction == 4) { work.phase = 0;continue; }
            row = work.current % 7;other = -1;
            if (work.direction == 0 && row < 6) other = work.current+1;
            if (work.direction == 1 && row > 0) other = work.current-1;
            if (work.direction == 2 && work.current+7 < count) other = work.current+7;
            if (work.direction == 3 && work.current >= 7) other = work.current-7;
            work.direction += 1;
            if (other < 0 || work.settled[other]) continue;
            work.neighbour = other;
            if (work.known[other]) work.phase = 4;else work.phase = 2;
        }
        else if (work.phase >= 2 && work.phase <= 4)
        {
            if (work.calls >= 24000) { work.status = "call_cap";return work; }
            if (work.phase == 2)
            {
                sample = work.points[work.neighbour];floorZ = work.points[work.current].Z;sample.Z = floorZ;nativeZ = 0.f;
                allowed = world.NavigationComputeZ(sample, floorZ-3.f, floorZ+3.f, nativeZ);
                if (allowed && traveler_ground_scalar(nativeZ) && nativeZ >= floorZ-3.f && nativeZ <= floorZ+3.f)
                { sample.Z = nativeZ;work.points[work.neighbour] = sample;work.phase = 3; }
                else { if (work.neighbour == 3) work.status = "endpoint_not_walkable";else work.phase = 1; }
            }
            else if (work.phase == 3)
            {
                allowed = world.NavigationCircleTest(work.points[work.neighbour], 0.4f, false);
                if (allowed && ((work.neighbour != 3 && work.neighbour != count-4) || AbsF(work.points[work.neighbour].Z-(work.neighbour == 3 ? work.origin.Z : work.target.Z)) <= 0.6f))
                {
                    work.known[work.neighbour] = true;
                    if (work.neighbour == 3 && work.settledCount == 0) { work.distances[3] = 0.f;work = traveler_streamed_push(work, 3);work.phase = 0; }
                    else work.phase = 4;
                }
                else { if (work.neighbour == 3) work.status = "endpoint_not_walkable";else work.phase = 1; }
            }
            else
            {
                allowed = world.NavigationLineTest(work.points[work.current], work.points[work.neighbour], 0.4f, false, false, false);
                if (allowed)
                {
                    cost = work.distances[work.current]+VecDistance(work.points[work.current], work.points[work.neighbour]);
                    if (cost < work.distances[work.neighbour]) { work.distances[work.neighbour] = cost;work.parents[work.neighbour] = work.current;work = traveler_streamed_push(work, work.neighbour); }
                }
                work.phase = 1;
            }
            queries += 1;work.calls += 1;
            if (!traveler_ground_frame_budget(game, started) || game.GetWorld() != world || theGame != game || !menu.TravelerGroundIntent(requestId, context)) { work.route.Clear();work.status = "frame_budget_or_context";return work; }
        }
        else if (work.phase == 5)
        {
            cursor = work.traceCursor;
            if (cursor < 0 || cursor >= count || work.trace.Size() >= count) { work.status = "invalid_parent_chain";return work; }
            work.trace.PushBack(cursor);
            if (cursor == 3) { work.phase = 7;work.traceCursor = work.trace.Size()-1;work.length = work.distances[count-4]; }
            else
            {
                previous = work.parents[cursor];if (previous < 0 || previous >= count || previous == cursor) { work.status = "invalid_parent_chain";return work; }
                work.traceCursor = previous;
            }
        }
        else if (work.phase == 7)
        {
            if (work.traceCursor < 0)
            {
                if (work.raw.Size() < 2) { work.status = "invalid_parent_chain";return work; }
                work.route.PushBack(work.raw[0]);work.anchor = 0;work.shortcut = work.raw.Size()-1;work.phase = 6;
            }
            else
            {
                work.raw.PushBack(work.points[work.trace[work.traceCursor]]);work.traceCursor -= 1;
            }
        }
        else
        {
            if (work.raw.Size() < 2 || work.anchor < 0 || work.anchor >= work.raw.Size()) { work.status = "invalid_parent_chain";return work; }
            if (work.anchor == work.raw.Size()-1) { work.status = "complete";continue; }
            if (work.shortcut <= work.anchor || work.shortcut >= work.raw.Size()) { work.status = "invalid_parent_chain";return work; }
            if (VecDistance(work.raw[work.anchor], work.raw[work.shortcut]) > 64.f) { work.shortcut -= 1;continue; }
            if (work.calls >= 24000) { work.route.Clear();work.status = "call_cap";return work; }
            allowed = world.NavigationLineTest(work.raw[work.anchor], work.raw[work.shortcut], 0.4f, false, false, false);queries += 1;work.calls += 1;
            if (!traveler_ground_frame_budget(game, started) || game.GetWorld() != world || theGame != game || !menu.TravelerGroundIntent(requestId, context)) { work.route.Clear();work.status = "frame_budget_or_context";return work; }
            if (allowed)
            {
                work.route.PushBack(work.raw[work.shortcut]);work.anchor = work.shortcut;work.shortcut = work.raw.Size()-1;
                if (work.route.Size() > 64) { work.route.Clear();work.status = "route_point_bound";return work; }
            }
            else { work.shortcut -= 1;if (work.shortcut <= work.anchor) { work.route.Clear();work.status = "corridor_changed";return work; } }
        }
    }
    if (!traveler_ground_frame_budget(game, started) || !menu.TravelerGroundIntent(requestId, context)) { work.route.Clear();work.status = "frame_budget_or_context"; }
    return work;
}
