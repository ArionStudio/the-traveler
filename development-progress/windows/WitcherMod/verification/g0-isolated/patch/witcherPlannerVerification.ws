// Compile-only fixture. Not installed, no write APIs and no runtime invocation.
class CR4MapMenu extends CR4MenuBase
{
    public function WitcherPlannerVerificationToken() : int
    {
        return 50000;
    }
}

@wrapMethod(CCommonGame)
function AreSavesLocked() : bool
{
    return wrappedMethod();
}

@wrapMethod(CR4Game)
function OnSaveCompleted(type : ESaveGameType, succeeded : bool)
{
    wrappedMethod(type, succeeded);
}