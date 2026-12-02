// Explicit read-only authored geometry probe. Isolated build only.
// Native indexed points stay unchanged; extraction does not prove ground routing.

exec function traveler_probe_authored_path(tag : name, targetWorld : string)
{
    var world : CWorld;
    var entity : CEntity;
    var path : CPathComponent;
    var entities : array<CEntity>;
    var paths : array<CPathComponent>;
    var counts : array<int>;
    var points : array<Vector>;
    var origin, first, point, previous : Vector;
    var tagText, character : string;
    var i, j, count, offset : int;
    var length : float;

    if (!theGame || !thePlayer)
    {
        LogChannel('TheTravelerProbe', "AUTHORED|status=no_session|ground_verified=false");
        return;
    }
    world = theGame.GetWorld();
    if (!world)
    {
        LogChannel('TheTravelerProbe', "AUTHORED|status=no_world|ground_verified=false");
        return;
    }
    if (targetWorld != world.GetDepotPath())
    {
        LogChannel('TheTravelerProbe', "AUTHORED|status=world_mismatch|ground_verified=false");
        return;
    }
    tagText = NameToString(tag);
    if (StrLen(tagText) < 1 || StrLen(tagText) > 128)
    {
        LogChannel('TheTravelerProbe', "AUTHORED|status=invalid_tag|ground_verified=false");
        return;
    }
    for (i = 0; i < StrLen(tagText); i += 1)
    {
        character = StrMid(tagText, i, 1);
        if (StrFindFirst("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.:-", character) < 0)
        {
            LogChannel('TheTravelerProbe', "AUTHORED|status=invalid_tag|ground_verified=false");
            return;
        }
    }
    origin = thePlayer.GetWorldPosition();
    if (origin.X != origin.X || origin.Y != origin.Y || origin.Z != origin.Z || AbsF(origin.X) > 1000000.f || AbsF(origin.Y) > 1000000.f || AbsF(origin.Z) > 1000000.f)
    {
        LogChannel('TheTravelerProbe', "AUTHORED|status=invalid_origin|ground_verified=false");
        return;
    }
    theGame.GetEntitiesByTag(tag, entities);
    if (entities.Size() < 1 || entities.Size() > 8)
    {
        LogChannel('TheTravelerProbe', "AUTHORED|status=entity_count_rejected|ground_verified=false");
        return;
    }

    // Cache and validate every candidate before emitting any geometry.
    for (i = 0; i < entities.Size(); i += 1)
    {
        entity = entities[i];
        if (!entity)
        {
            LogChannel('TheTravelerProbe', "AUTHORED|status=missing_entity|ground_verified=false");
            return;
        }
        for (j = 0; j < i; j += 1)
        {
            if (entity == entities[j])
            {
                LogChannel('TheTravelerProbe', "AUTHORED|status=duplicate_entity|ground_verified=false");
                return;
            }
        }
        path = (CPathComponent)entity.GetComponentByClassName('CPathComponent');
        if (!path)
        {
            LogChannel('TheTravelerProbe', "AUTHORED|status=missing_path|ground_verified=false");
            return;
        }
        for (j = 0; j < paths.Size(); j += 1)
        {
            if (path == paths[j])
            {
                LogChannel('TheTravelerProbe', "AUTHORED|status=duplicate_path|ground_verified=false");
                return;
            }
        }
        count = path.GetPointsCount();
        if (count < 2 || count > 64)
        {
            LogChannel('TheTravelerProbe', "AUTHORED|status=point_count_rejected|ground_verified=false");
            return;
        }
        length = 0.f;
        for (j = 0; j < count; j += 1)
        {
            point = path.GetWorldPoint(j);
            if (point.X != point.X || point.Y != point.Y || point.Z != point.Z || AbsF(point.X) > 1000000.f || AbsF(point.Y) > 1000000.f || AbsF(point.Z) > 1000000.f)
            {
                LogChannel('TheTravelerProbe', "AUTHORED|status=invalid_point|ground_verified=false");
                return;
            }
            if (j == 0)
            {
                first = point;
            }
            if (VecDistance(origin, point) > 256.f || VecDistance(first, point) > 128.f)
            {
                LogChannel('TheTravelerProbe', "AUTHORED|status=extent_rejected|ground_verified=false");
                return;
            }
            if (j > 0)
            {
                length += VecDistance(previous, point);
            }
            if (length > 512.f)
            {
                LogChannel('TheTravelerProbe', "AUTHORED|status=length_rejected|ground_verified=false");
                return;
            }
            points.PushBack(point);
            previous = point;
        }
        paths.PushBack(path);
        counts.PushBack(count);
    }

    LogChannel('TheTravelerProbe', "AUTHORED|status=validated|world=" + world.GetDepotPath() + "|tag=" + tagText + "|path_count=" + paths.Size() + "|point_count=" + points.Size() + "|ground_verified=false");
    offset = 0;
    for (i = 0; i < paths.Size(); i += 1)
    {
        for (j = 0; j < counts[i]; j += 1)
        {
            point = points[offset];
            LogChannel('TheTravelerProbe', "AUTHORED_POINT|path_index=" + i + "|index=" + j + "|x=" + point.X + "|y=" + point.Y + "|z=" + point.Z);
            offset += 1;
        }
    }
    LogChannel('TheTravelerProbe', "AUTHORED|status=complete|ground_verified=false");
}
