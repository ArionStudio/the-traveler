// Product activation is only the authenticated first remaining Selected stop.
// Unknown prerequisites remain unknown. No itinerary/global geometry claim.
@wrapMethod(CR4Game)
function OnTick()
{
    wrappedMethod();
    TravelerWorldTrailTick(true);
}
