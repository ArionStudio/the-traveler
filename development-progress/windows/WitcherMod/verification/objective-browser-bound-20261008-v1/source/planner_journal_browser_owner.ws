// Isolated browser ownership binding. Transient fields only; no save/journal writes.
// GUI-lifetime serial + exact native map/world/journal guards are not a detected save ID.
// GUI recreation durability and actual Flash invocation require native runtime proof.
@addField(CR4GuiManager)
private var travelerJournalBrowserOwnerSerial : int;
@addMethod(CR4GuiManager)
function TravelerJournalBrowserAllocateOwner() : int
{
    if (travelerJournalBrowserOwnerSerial < 0 || travelerJournalBrowserOwnerSerial >= 2147483647) return 0;
    travelerJournalBrowserOwnerSerial += 1;
    return travelerJournalBrowserOwnerSerial;
}

@addField(CR4MapMenu)
private var travelerJournalBrowserOwner : string;
@addField(CR4MapMenu)
private var travelerJournalBrowserGeneration : int;
@addField(CR4MapMenu)
private var travelerJournalBrowserLastRequest : int;
@addField(CR4MapMenu)
private var travelerJournalBrowserActive : bool;
@addField(CR4MapMenu)
private var travelerJournalBrowserRequestActive : bool;
@addField(CR4MapMenu)
private var travelerJournalBrowserWorld : CWorld;
@addField(CR4MapMenu)
private var travelerJournalBrowserJournal : CWitcherJournalManager;
@addField(CR4MapMenu)
private var travelerJournalBrowserGUI : CR4GuiManager;

@addMethod(CR4MapMenu)
function TravelerJournalBrowserContextMatches(context : string) : bool
{
    var prefix, suffix : string;
    if (!travelerJournalBrowserActive || travelerJournalBrowserOwner == "" || StrLen(context) < 1 || StrLen(context) > 128) return false;
    prefix = travelerJournalBrowserOwner + ":e:";
    suffix = ":g:" + travelerJournalBrowserGeneration + ":details";
    if (StrLen(context) <= StrLen(prefix) + StrLen(suffix)) return false;
    return StrMid(context, 0, StrLen(prefix)) == prefix && StrMid(context, StrLen(context) - StrLen(suffix), StrLen(suffix)) == suffix;
}

@addMethod(CR4MapMenu)
function TravelerJournalBrowserBindingCurrent(context : string) : bool
{
    if (!TravelerJournalBrowserContextMatches(context) || !theGame) return false;
    return theGame.GetGuiManager() == travelerJournalBrowserGUI && theGame.GetWorld() == travelerJournalBrowserWorld && theGame.GetJournalManager() == travelerJournalBrowserJournal;
}

@addMethod(CR4MapMenu)
function TravelerJournalBrowserAcceptRequest(requestId : int, context : string) : string
{
    if (!travelerJournalBrowserActive) return "browser_not_bound";
    if (!TravelerJournalBrowserContextMatches(context)) return "foreign_owner";
    if (!TravelerJournalBrowserBindingCurrent(context)) return "owner_changed";
    if (requestId <= 0 || requestId <= travelerJournalBrowserLastRequest) return "stale_request";
    travelerJournalBrowserLastRequest = requestId;
    travelerJournalBrowserRequestActive = true;
    return "";
}

@addMethod(CR4MapMenu)
function TravelerJournalBrowserRequestCurrent(requestId : int, context : string) : bool
{
    return travelerJournalBrowserRequestActive && requestId > 0 && requestId == travelerJournalBrowserLastRequest && TravelerJournalBrowserBindingCurrent(context);
}

@addMethod(CR4MapMenu)
event OnPlannerOpenJournalBrowser(seed : string) : void
{
    var gui : CR4GuiManager;
    var world : CWorld;
    var journal : CWitcherJournalManager;
    var flash : CScriptedFlashSprite;
    var configure : CScriptedFlashFunction;
    var serial : int;
    if (theGame && TravelerDetailTagValid(seed) && travelerJournalBrowserGeneration >= 0 && travelerJournalBrowserGeneration < 2147483647)
    {
        gui = theGame.GetGuiManager();
        world = theGame.GetWorld();
        journal = theGame.GetJournalManager();
        flash = GetMenuFlash();
        if (gui && world && journal && flash && (travelerJournalBrowserOwner == "" || travelerJournalBrowserGUI == gui))
        {
            configure = flash.GetMemberFlashFunction("ConfigureTravelerJournalBrowser");
            if (configure)
            {
                if (travelerJournalBrowserOwner == "")
                {
                    serial = gui.TravelerJournalBrowserAllocateOwner();
                    if (serial > 0) travelerJournalBrowserOwner = "journal-browser:" + serial;
                }
                if (travelerJournalBrowserOwner != "")
                {
                    travelerJournalBrowserGeneration += 1;
                    travelerJournalBrowserLastRequest = 0;
                    travelerJournalBrowserRequestActive = false;
                    travelerJournalBrowserWorld = world;
                    travelerJournalBrowserJournal = journal;
                    travelerJournalBrowserGUI = gui;
                    travelerJournalBrowserActive = true;
                    configure.InvokeSelfThreeArgs(FlashArgString(seed), FlashArgString(travelerJournalBrowserOwner), FlashArgInt(travelerJournalBrowserGeneration));
                }
            }
        }
    }
}

@addMethod(CR4MapMenu)
event OnPlannerCloseJournalBrowser(owner : string, generation : int) : void
{
    if (travelerJournalBrowserActive && owner == travelerJournalBrowserOwner && generation == travelerJournalBrowserGeneration)
    {
        travelerJournalBrowserActive = false;
        travelerJournalBrowserRequestActive = false;
        travelerJournalBrowserWorld = NULL;
        travelerJournalBrowserJournal = NULL;
        // Keep GUI-lifetime owner/generation for same-map selection continuity.
    }
}

@addMethod(CR4MapMenu)
event OnPlannerCancelJournalBrowserRequest(requestId : int, context : string) : void
{
    if (requestId > 0 && requestId >= travelerJournalBrowserLastRequest && TravelerJournalBrowserBindingCurrent(context))
    {
        travelerJournalBrowserLastRequest = requestId;
        travelerJournalBrowserRequestActive = false;
    }
}

@addMethod(CR4MapMenu)
function TravelerJournalBrowserCompleteRequest(requestId : int, context : string) : void
{
    if (requestId > 0 && requestId == travelerJournalBrowserLastRequest && TravelerJournalBrowserContextMatches(context)) travelerJournalBrowserRequestActive = false;
}
