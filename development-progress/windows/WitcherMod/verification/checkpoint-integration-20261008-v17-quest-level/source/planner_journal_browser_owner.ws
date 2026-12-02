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

// Structural diagnostics only. No identities, localized titles or quest prose.
// Context is bounded/redacted; counts=-1 mean this stage has not enumerated rows.
@addMethod(CR4MapMenu)
function TravelerJournalBrowserReceiptContext(value : string) : string
{
    var i : int;
    if (StrLen(value) < 1 || StrLen(value) > 128) return "invalid";
    for (i = 0; i < StrLen(value); i += 1)
        if (StrFindFirst("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.:/-", StrMid(value, i, 1)) < 0) return "redacted";
    return value;
}

@addMethod(CR4MapMenu)
function TravelerJournalBrowserReceipt(stage : string, requestId : int, context : string, reason : string, focusRequested : bool, focusSubmitted : bool, questCount : int, objectiveCount : int) : void
{
    LogChannel('TheTravelerProbe', "TRAVELER_JOURNAL_BROWSER|stage=" + stage + "|schema=1|request=" + requestId + "|context=" + TravelerJournalBrowserReceiptContext(context) + "|owner=" + travelerJournalBrowserOwner + "|generation=" + travelerJournalBrowserGeneration + "|active=" + travelerJournalBrowserActive + "|intent_active=" + travelerJournalBrowserRequestActive + "|reason=" + reason + "|quests=" + questCount + "|objectives=" + objectiveCount + "|focus_requested=" + focusRequested + "|focus_submitted=" + focusSubmitted);
}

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
    TravelerJournalBrowserReceipt("request_attempt", requestId, context, "", false, false, -1, -1);
    if (!travelerJournalBrowserActive) { TravelerJournalBrowserReceipt("request_rejected", requestId, context, "browser_not_bound", false, false, -1, -1); return "browser_not_bound"; }
    if (!TravelerJournalBrowserContextMatches(context)) { TravelerJournalBrowserReceipt("request_rejected", requestId, context, "foreign_owner", false, false, -1, -1); return "foreign_owner"; }
    if (!TravelerJournalBrowserBindingCurrent(context)) { TravelerJournalBrowserReceipt("request_rejected", requestId, context, "owner_changed", false, false, -1, -1); return "owner_changed"; }
    if (requestId <= 0 || requestId <= travelerJournalBrowserLastRequest) { TravelerJournalBrowserReceipt("request_rejected", requestId, context, "stale_request", false, false, -1, -1); return "stale_request"; }
    travelerJournalBrowserLastRequest = requestId;
    travelerJournalBrowserRequestActive = true;
    TravelerJournalBrowserReceipt("request_accepted", requestId, context, "", false, false, -1, -1);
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
    var configureSubmitted : bool;
    var receiptReason : string = "invalid_open";
    TravelerJournalBrowserReceipt("owner_open_attempt", 0, seed, "", false, false, -1, -1);
    if (theGame && TravelerDetailTagValid(seed) && travelerJournalBrowserGeneration >= 0 && travelerJournalBrowserGeneration < 2147483647)
    {
        receiptReason = "missing_native_binding";
        gui = theGame.GetGuiManager();
        world = theGame.GetWorld();
        journal = theGame.GetJournalManager();
        flash = GetMenuFlash();
        if (gui && world && journal && flash && (travelerJournalBrowserOwner == "" || travelerJournalBrowserGUI == gui))
        {
            receiptReason = "missing_flash_configure";
            configure = flash.GetMemberFlashFunction("ConfigureTravelerJournalBrowser");
            if (configure)
            {
                receiptReason = "owner_exhausted";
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
                    configureSubmitted = true;
                    // Invocation submission does not prove the AS driver accepted it.
                    TravelerJournalBrowserReceipt("owner_configure_submitted", 0, seed, "", false, false, -1, -1);
                }
            }
        }
    }
    if (!configureSubmitted) TravelerJournalBrowserReceipt("owner_open_rejected", 0, seed, receiptReason, false, false, -1, -1);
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
        TravelerJournalBrowserReceipt("owner_closed", 0, "", "", false, false, -1, -1);
    }
    else TravelerJournalBrowserReceipt("owner_close_rejected", 0, "", "stale_or_foreign", false, false, -1, -1);
}

@addMethod(CR4MapMenu)
event OnPlannerCancelJournalBrowserRequest(requestId : int, context : string) : void
{
    if (requestId > 0 && requestId >= travelerJournalBrowserLastRequest && TravelerJournalBrowserBindingCurrent(context))
    {
        travelerJournalBrowserLastRequest = requestId;
        travelerJournalBrowserRequestActive = false;
        TravelerJournalBrowserReceipt("request_cancelled", requestId, context, "", false, false, -1, -1);
    }
    else TravelerJournalBrowserReceipt("request_cancel_rejected", requestId, context, "stale_or_foreign", false, false, -1, -1);
}

@addMethod(CR4MapMenu)
function TravelerJournalBrowserCompleteRequest(requestId : int, context : string) : void
{
    if (requestId > 0 && requestId == travelerJournalBrowserLastRequest && TravelerJournalBrowserContextMatches(context))
    {
        travelerJournalBrowserRequestActive = false;
        TravelerJournalBrowserReceipt("request_retired", requestId, context, "", false, false, -1, -1);
    }
    else TravelerJournalBrowserReceipt("request_retire_rejected", requestId, context, "owner_or_request_changed", false, false, -1, -1);
}
