// Private compile-only type feasibility. Never deployed/executed; no native writes.
function traveler_guid_string_cast_probe(value : CGUID) : string
{
    return (string)value;
}
function traveler_guid_from_string_cast_probe(value : string) : CGUID
{
    return (CGUID)value;
}
