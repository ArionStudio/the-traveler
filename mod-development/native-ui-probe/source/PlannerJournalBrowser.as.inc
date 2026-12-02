        // Isolated journal browse candidate. Existing native drawing/input owns layout.
        // No itinerary additions, dependency inference or route geometry are performed.
        private var wjBrowser:TravelerJournalBrowser = new TravelerJournalBrowser();
        private var wjLive:Boolean = false;
        private var wjOwner:String = "";
        private var wjGeneration:int = 0;
        private var wjSeedCounter:int = 0;
        private var wjPendingSeed:String = "";
        private var wjOwnerWanted:Boolean = false;
        private var wjNonce:int = 0;
        private var wjRefreshWanted:Boolean = false;
        private var wjDetailWanted:Boolean = false;
        private var wjWantFocus:Boolean = false;
        private var wjRenderWanted:Boolean = false;
        private var wjRendering:Boolean = false;
        private var wjRequestStarted:int = -1;
        private var wjLastTick:int = -1;
        private var wjDetailRequest:int = 0;
        private var wjDetailContext:String = "";
        private var wjDetailQuest:String = "";
        private var wjDetailObjective:String = "";
        private var wjFocusIntent:Boolean = false;
        private var wjFocusFeedback:String = "";
        private var wjSelectedQuest:String = "";
        private var wjSelectedObjective:String = "";
        private var wjClockFailed:Boolean = false;
        private var wjDiagnosticRequest:int = 0;
        private var wjDiagnosticSeed:String = "";
        private var wjDiagnosticCount:int = 0;
        private var wjDiagnosticSeen:Object = {};

        private function wjStartDiagnostics(request:int):void
        {
            wjDiagnosticRequest = request;
            wjDiagnosticCount = 0;
            wjDiagnosticSeen = {};
        }

        private function wjDiagnosticCode(value:String):String
        {
            return value == null ? "none" : value.replace(/[^A-Za-z0-9_.:-]/g,"_").substr(0,80);
        }

        // At most sixteen structural receipts per owned request/open. Foreign
        // callbacks cannot reset this allowance. No native tag/prose is logged.
        private function wjReceipt(stageName:String, reason:String, count:int = -1, incoming:int = 0):void
        {
            if(wjDiagnosticCount >= 16) return;
            var transition:String = "$"+stageName+"|"+reason+"|"+count+"|"+incoming+"|"+wjGeneration;
            if(wjDiagnosticSeen[transition] === true) return;
            wjDiagnosticSeen[transition] = true;
            wjDiagnosticCount++;
            trace("TRAVELER_JOURNAL_UI|stage="+wjDiagnosticCode(stageName)+"|request="+wjDiagnosticRequest+"|owner="+wjDiagnosticCode(wjOwner)+"|generation="+wjGeneration+"|seed="+wjDiagnosticCode(wjDiagnosticSeed)+"|reason="+wjDiagnosticCode(reason)+"|count="+count+"|incoming="+incoming);
        }

        private function wjIncomingToken(envelope:Object):int
        {
            return envelope != null && typeof envelope == "object" && !(envelope is Array) && wjInteger(envelope.requestId,1) ? int(envelope.requestId) : 0;
        }

        private function wjInteger(value:Object, minimum:Number):Boolean
        {
            return typeof value == "number" && isFinite(Number(value)) && Number(value) >= minimum && Number(value) <= 2147483647 && Math.floor(Number(value)) == Number(value);
        }

        private function wjUsable():Boolean
        {
            return wjLive && stage != null && wpOpen && wpReady && IsLayer(LAYER_HUB) && !m_loadingState && !m_blockNavigation && !m_userPinPanelShown;
        }

        private function wjInit():void
        {
            if(wjLive) return;
            wjLive = true;
            dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.journal.catalogue",[wjReceiveCatalogue]));
            dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.objective.details",[wjReceiveDetails]));
            addEventListener(Event.ENTER_FRAME,wjFrame,false,0,true);
            addEventListener(Event.REMOVED_FROM_STAGE,wjRemoved,false,0,true);
        }

        private function wjNextNonce():int
        {
            if(wjNonce == 2147483647) return 0;
            wjNonce++;
            return wjNonce;
        }

        private function wjCancelDetail():void
        {
            var nonce:int = wjDetailRequest;
            var requestContext:String = wjDetailContext;
            wjDetailRequest = 0;
            wjDetailContext = wjDetailQuest = wjDetailObjective = "";
            wjFocusIntent = false;
            wjFocusFeedback = "";
            if(nonce > 0)
            {
                wjReceipt("detail_cancel","owned_request",-1,nonce);
                dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerCancelJournalBrowserRequest",[nonce,requestContext]));
            }
        }

        private function wjPrepareOpen():void
        {
            wjCancelDetail();
            wjBrowser.close();
            wjPendingSeed = "";
            wjOwnerWanted = true;
            wjRefreshWanted = wjDetailWanted = wjWantFocus = false;
            wjRequestStarted = wjLastTick = -1;
            wjClockFailed = false;
            wjSelectedQuest = wjSelectedObjective = "";
            wpHasSnapshot = false;
            wpData = [];
            wpQuest = {questName:"",description:"",objectives:[]};
            wpQuestTag = 0;
        }

        // Native InvokeSelf handshake, never a cached owner binding. Primitive
        // checks precede use; owner/generation describe the binding, not a save ID.
        public function ConfigureTravelerJournalBrowser(seed:Object, sourceOwner:Object, bindingGeneration:Object):void
        {
            if(typeof seed != "string" || seed !== wjPendingSeed || wjPendingSeed == "") { wjReceipt("configure_rejected","foreign_seed");return; }
            wjPendingSeed = "";
            if(!wjUsable()) { wjReceipt("configure_rejected","map_unavailable");return; }
            if(typeof sourceOwner != "string" || sourceOwner.length > 80 || !/^journal-browser:[1-9][0-9]*$/.test(String(sourceOwner)) || !wjInteger(bindingGeneration,1)) { wjReceipt("configure_rejected","invalid_owner_generation");return; }
            var result:Object = wjBrowser.open(sourceOwner,bindingGeneration);
            if(result.applied !== true) { wjReceipt("configure_rejected",String(result.reason));return; }
            wjOwner = String(sourceOwner);
            wjGeneration = int(bindingGeneration);
            wjRequestStarted = -1;
            wjRefreshWanted = true;
            wjRenderWanted = true;
            wjReceipt("configure_accepted","owned_binding");
        }

        private function wjClose():void
        {
            var hadContext:Boolean = wjBrowser.getView().phase != "closed" || wjPendingSeed != "" || wjOwnerWanted || wjDetailRequest > 0;
            if(hadContext) wjReceipt("close","owned_context");
            wjCancelDetail();
            var oldOwner:String = wjOwner;
            var oldGeneration:int = wjGeneration;
            wjBrowser.close();
            wjPendingSeed = "";
            wjOwnerWanted = wjRefreshWanted = wjDetailWanted = wjWantFocus = wjRenderWanted = false;
            wjRequestStarted = -1;
            if(oldOwner != "" && oldGeneration > 0)
                dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerCloseJournalBrowser",[oldOwner,oldGeneration]));
        }

        private function wjInvalidate(reason:String = "map_context_changed"):void
        {
            wjReceipt("context_invalidated",reason);
            wjClose();
            wpHasSnapshot = false;
            wpData = [];
            wpQuest = {questName:"",description:"",objectives:[]};
            wpRequestFailed = wpOpen;
            wjRenderWanted = wpOpen;
        }

        private function wjDestroy():void
        {
            if(!wjLive) return;
            wjClose();
            wjLive = false;
            removeEventListener(Event.ENTER_FRAME,wjFrame);
            removeEventListener(Event.REMOVED_FROM_STAGE,wjRemoved);
        }

        private function wjRemoved(event:Event):void
        {
            wjDestroy();
        }

        private function wjReceiveCatalogue(envelope:Object):void
        {
            var incoming:int = wjIncomingToken(envelope);
            wjReceipt("catalogue_receive","callback",-1,incoming);
            if(!wjUsable()) { wjReceipt("catalogue_rejected","map_unavailable",-1,incoming);return; }
            var result:Object = wjBrowser.acceptSnapshot(envelope);
            wjReceipt(result.applied === true ? "catalogue_accepted" : "catalogue_rejected",result.applied === true ? "complete_snapshot" : String(result.reason),result.applied === true ? int(wjBrowser.getView().count) : -1,incoming);
            if(result.applied === true)
            {
                wpRequestFailed = false;
                wpRequestAttempts = 0;
                wjRequestStarted = -1;
                wjRenderWanted = true;
            }
            else if(wjBrowser.getView().phase == "failed")
            {
                wpRequestFailed = true;
                wjRequestStarted = -1;
                wjRenderWanted = true;
            }
        }

        private function wjReceiveDetails(envelope:Object):void
        {
            var incoming:int = wjIncomingToken(envelope);
            wjReceipt("details_receive","callback",-1,incoming);
            if(!wjUsable()) { wjReceipt("details_rejected","map_unavailable",-1,incoming);return; }
            var result:Object = wjBrowser.acceptDetails(envelope);
            wjReceipt(result.applied === true ? "details_accepted" : "details_rejected",result.applied === true ? "native_prose" : String(result.reason),-1,incoming);
            if(result.applied === true || wjBrowser.getView().detailsPhase == "failed" || wjBrowser.getView().phase == "failed")
            {
                if(result.applied === true) wpRequestFailed=false;
                wjRequestStarted = -1;
                wjRenderWanted = true;
                if(wjBrowser.getView().phase == "failed")
                {
                    wjCancelDetail();
                    wpRequestFailed = true;
                }
                if(wjBrowser.getView().detailsPhase == "failed")
                {
                    wjDetailWanted = wjWantFocus = false;
                    wpRequestFailed = true;
                    if(wjBrowser.getView().detailsNativeReason == "no_pin") wjFocusFeedback = "noPin";
                }
            }
        }

        // Explicit reads only. Large catalogue latency has not been measured
        // natively, so elapsed time cannot schedule another whole-journal query.
        public function RefreshTravelerJournalBrowser(sourceOwner:Object, bindingGeneration:Object):void
        {
            if(!wjUsable() || wjClockFailed || wjOwnerWanted || wjPendingSeed != "" || typeof sourceOwner != "string" || sourceOwner !== wjOwner || wjOwner == "" || !wjInteger(bindingGeneration,1) || bindingGeneration !== wjGeneration) { wjReceipt("refresh_rejected","stale_or_invalid");return; }
            wjReceipt("refresh_accepted","owned_binding");
            wjClose();
            wjPrepareOpen();
            wpDrawPreservingScroll();
        }

        private function wjJournalChanged():void
        {
            if(!wjUsable()) return;
            wjInvalidate("native_quest_notification");
            wpDrawPreservingScroll();
        }

        private function wjFrame(event:Event):void
        {
            if(!wjUsable() || wjClockFailed) return;
            var now:int = getTimer();
            if(now < 0 || (wjLastTick >= 0 && now < wjLastTick))
            {
                wjReceipt("request_failed","invalid_clock");
                wjClose();
                wjClockFailed = true;
                wpHasSnapshot = false;
                wpRequestFailed = true;
                wpData = [];
                wpDrawPreservingScroll();
                return;
            }
            wjLastTick = now;
            if(wjRequestStarted >= 0 && now-wjRequestStarted >= 3000)
            {
                wjReceipt("request_failed","timeout");
                var timed:Object = wjBrowser.getView();
                if(timed.phase == "refreshing") wjBrowser.failRefresh(timed.requestId,timed.context);
                if(timed.detailsPhase == "pending") wjBrowser.failDetailsRefresh(wjDetailRequest,wjDetailContext);
                wjCancelDetail();
                wjPendingSeed = "";
                wjRequestStarted = -1;
                wpRequestFailed = true;
                wjRenderWanted = true;
            }
            if(wjRenderWanted)
            {
                wjRenderWanted = false;
                wjPublishRows();
            }
            if(wjOwnerWanted && wjPendingSeed == "")
            {
                if(wjSeedCounter == 2147483647) return;
                wjOwnerWanted = false;
                wjSeedCounter++;
                wjPendingSeed = "open:" + wjSeedCounter;
                wjDiagnosticSeed = wjPendingSeed;
                wjStartDiagnostics(0);
                wjReceipt("open_dispatch","owned_seed");
                wjRequestStarted = now;
                dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerOpenJournalBrowser",[wjPendingSeed]));
                return;
            }
            if(wjRefreshWanted && wjOwner != "" && wjPendingSeed == "" && !(wjDetailWanted && wjBrowser.getView().fresh === true))
            {
                var nonce:int = wjNextNonce();
                if(nonce == 0) return;
                wjCancelDetail();
                var request:Object = wjBrowser.beginRefresh(nonce);
                if(request.applied !== true) { wjRefreshWanted = false; return; }
                wjRefreshWanted = false;
                wjDetailWanted = wjWantFocus = false;
                wjRequestStarted = now;
                wpHasSnapshot = false;
                wpData = [];
                wjRenderWanted = true;
                wjStartDiagnostics(nonce);
                wjReceipt("catalogue_dispatch","explicit_read");
                dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerRequestJournalCatalogue",[request.requestId,request.context]));
                return;
            }
            if(wjDetailWanted && wjBrowser.getView().fresh === true)
            {
                var detailNonce:int = wjNextNonce();
                if(detailNonce == 0) return;
                var detailsRequest:Object = wjBrowser.beginDetails(detailNonce);
                wjDetailWanted = false;
                if(detailsRequest.applied !== true) return;
                wjCancelDetail();
                wjDetailRequest = detailsRequest.requestId;
                wjDetailContext = detailsRequest.context;
                wjDetailQuest = detailsRequest.questId;
                wjDetailObjective = detailsRequest.objectiveId;
                wjFocusIntent = wjWantFocus;
                wjWantFocus = false;
                wjRequestStarted = now;
                wjStartDiagnostics(detailNonce);
                wjReceipt(wjFocusIntent ? "focus_dispatch" : "details_dispatch","explicit_read");
                dispatchEvent(new GameEvent(GameEvent.CALL,wjFocusIntent ? "OnPlannerFocusCatalogueObjective" : "OnPlannerRequestObjectiveDetails",[wjDetailQuest,wjDetailObjective,wjDetailRequest,wjDetailContext]));
            }
        }

        private function wjPublishRows():void
        {
            var view:Object = wjBrowser.getView();
            wpData = [];
            wpHasSnapshot = view.fresh === true;
            if(wpHasSnapshot)
            {
                for(var offset:int=0;offset<view.count;offset+=16)
                {
                    var page:Object = wjBrowser.getPage(offset,16);
                    if(page.applied !== true) { wpData=[];wpHasSnapshot=false;break; }
                    wpData = wpData.concat(page.rows);
                }
                wpIndex = 0;
                for(var i:int=0;i<wpData.length;i++)
                    if(wpData[i].id === view.selectedId && wpData[i].questId === view.selectedQuestId) { wpIndex=i;break; }
            }
            if(!wpHasSnapshot) wpQuest = {questName:"",description:"",objectives:[]};
            if(wpPanel) wpDrawPreservingScroll();
            wjReceipt("draw_rows",wpHasSnapshot ? "native_draw_commands_issued" : "no_fresh_rows",wpData.length);
        }

        private function wjSelectCurrent():void
        {
            if(wjRendering || !wjUsable() || wpData.length == 0 || wjBrowser.getView().fresh !== true) return;
            wjRendering = true;
            var item:Object = wpData[wpIndex];
            // Native names can contain any delimiter. Keep qualified identities
            // separate so another parent/objective pair cannot reuse its prose.
            if(item.questId !== wjSelectedQuest || item.id !== wjSelectedObjective || wjBrowser.getView().detailsPhase == "unrequested")
            {
                wjCancelDetail();
                wjBrowser.select(item.questId,item.id);
                wjSelectedQuest = item.questId;
                wjSelectedObjective = item.id;
                wjDetailWanted = true;
                wjWantFocus = false;
                wpFocusMessage = "";
            }
            var view:Object = wjBrowser.getView();
            var related:Array = [];
            for(var i:int=0;i<wpData.length;i++)
                if(wpData[i].questId === item.questId) related.push(wpData[i]);
            wpQuest = {questName:item.questTitle,description:view.details != null ? view.details.description : "",objectives:related};
            wpFocusMessage = wjFocusFeedback;
            wjRendering = false;
        }

        private function wjRequestSelected():void
        {
            if(!wjUsable() || wpData.length == 0 || wjBrowser.getView().fresh !== true) return;
            wjSelectCurrent();
            var item:Object = wpData[wpIndex];
            wjDetailWanted = true;
            // Pin existence is only a request precondition. Stock lookup and
            // centering are separately observed; no path or guidance is claimed.
            wjWantFocus = item.available === true && item.hasPin === true;
        }

        private function wjOwnFocusCurrent(data:Object):Boolean
        {
            if(!wjUsable() || !wjFocusIntent || wjDetailRequest <= 0 || data == null || typeof data != "object" || data is Array || !wjInteger(data.travelerDetailRequestId,1) || data.travelerDetailRequestId !== wjDetailRequest || data.travelerDetailContext !== wjDetailContext || data.travelerDetailQuestId !== wjDetailQuest || data.travelerDetailObjectiveId !== wjDetailObjective || !(data.array is Array) || data.array.length < 1 || data.array.length > 128) return false;
            var view:Object = wjBrowser.getView();
            if(view.fresh !== true || view.detailsPhase != "pending" || view.selectedId !== wjDetailObjective || view.selectedQuestId !== wjDetailQuest || view.selected == null || view.selected.available !== true || view.selected.hasPin !== true) return false;
            for(var i:int=0;i<data.array.length;i++)
                if(typeof data.array[i] != "number" || !isFinite(Number(data.array[i])) || Number(data.array[i]) < -2147483648 || Number(data.array[i]) > 2147483647 || Math.floor(Number(data.array[i])) != Number(data.array[i])) return false;
            return true;
        }

        private function wjFocusResult(data:Object,located:Boolean):void
        {
            if(!wjOwnFocusCurrent(data)) return;
            wjReceipt("focus_ack",located ? "stock_pin_found" : "stock_pin_absent",-1,wjDetailRequest);
            wjFocusIntent = false;
            wjFocusFeedback = located ? "focusShown" : "pinOutsideRegion";
            wjRenderWanted = true;
        }

        private function wjDetailBody(selected:Object):String
        {
            var info:String = wpQuest.description ? String(wpQuest.description) : "";
            var related:Array = wpQuest.objectives as Array;
            if(related)
                for(var i:int=0;i<related.length;i++)
                {
                    var item:Object = related[i];
                    if(item.id === selected.id && item.questId === selected.questId) continue;
                    info += (info!="" ? "<br><br>" : "")+"· "+item.title+" · "+wpStatus(item);
                }
            return info;
        }
