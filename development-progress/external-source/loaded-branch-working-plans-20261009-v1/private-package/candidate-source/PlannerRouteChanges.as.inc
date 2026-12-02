        // Read-only session observations; never route authority or cutoff state.
        private var rcModel:TravelerRouteChanges=new TravelerRouteChanges();
        private var rcScope:Object=null;
        private var rcPending:Object=null;
        private var rcCancellation:Object=null;
        private var rcEpoch:int=0;
        private var rcExpanded:Boolean=false;
        private var rcState:String="changesUnavailable";
        private var rcRefreshButton:MovieClip;
        private var rcExpandButton:MovieClip;
        private function rcInit():void
        {
            dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.route.changes",[rcReceive]));
            addEventListener(Event.ENTER_FRAME,rcFrame,false,0,true);
        }
        private function rcReset():void
        {
            if(rcPending!=null)rcCancellation=rcPending;
            rcPending=null;rcScope=null;rcModel.close();rcExpanded=false;rcState="changesUnavailable";
            if(rcEpoch<2147483647)rcEpoch++;
        }
        private function rcDispose():void {rcReset();removeEventListener(Event.ENTER_FRAME,rcFrame);}
        private function rcCurrent(saved:Object,epoch:int):Boolean
        {
            if(saved==null || saved!==rcScope || saved!==dfSnapshot || rcEpoch!==epoch || dfPending!=null || rsActive || coActive || !wjUsable())return false;
            var current:Boolean=dfCacheCurrent();
            return current && saved===rcScope && saved===dfSnapshot && rcEpoch===epoch && dfPending==null && !rsActive && !coActive && wjUsable();
        }
        public function RequestTravelerRouteChanges():Boolean
        {
            if(rcEpoch==2147483647)return false;
            rcReset();var before:int=rcEpoch;rcScope=dfSnapshot;var saved:Object=rcScope;
            if(!rcCurrent(saved,before))return false;
            if(!rcModel.open(saved.owner,int(saved.generation),int(saved.loadSerial),int(saved.checkpointRevision),int(saved.deferralRevision)))return false;
            var token:int=ndNonce();var now:int=getTimer();var current:Boolean=rcCurrent(saved,before);
            if(!current || rcEpoch!==before || rcScope!==saved || token<=0 || now<0)return false;
            var request:Object=rcModel.begin(token);if(request==null)return false;
            request.started=now;request.dispatched=false;rcPending=request;rcState="changesPending";wjRenderWanted=true;return true;
        }
        private function rcFrame(event:Event):void
        {
            var cancel:Object=rcCancellation;rcCancellation=null;
            if(cancel!=null)dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerCancelRouteChanges",[cancel.requestId,cancel.context]));
            var request:Object=rcPending;var before:int=rcEpoch;var saved:Object=rcScope;
            if(request==null)return;
            var now:int=getTimer();var current:Boolean=rcCurrent(saved,before);
            if(rcPending!==request || rcEpoch!==before || rcScope!==saved)return;
            if(!current || now<request.started || now-request.started>5000)
            {rcCancellation=request;rcPending=null;rcModel.close();rcState="changesUnavailable";wjRenderWanted=true;return;}
            if(request.dispatched)return;
            request.dispatched=true;
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerReadRouteChanges",[request.requestId,request.context,request.owner,request.generation,request.loadSerial,request.checkpointRevision,request.deferralRevision]));
        }
        private function rcReceive(data:Object):void
        {
            var request:Object=rcPending;var saved:Object=rcScope;var before:int=rcEpoch;
            if(request==null || !request.dispatched)return;
            var now:int=getTimer();var current:Boolean=rcCurrent(saved,before);
            if(!current || rcPending!==request || rcEpoch!==before || now<request.started || now-request.started>5000)return;
            var accepted:Boolean=rcModel.receive(data);
            current=rcCurrent(saved,before);
            if(rcPending!==request || rcEpoch!==before || rcScope!==saved)return;
            if(!current){rcReset();wjRenderWanted=true;return;}
            if(accepted){rcPending=null;rcState="";wjRenderWanted=true;}
        }
        public function GetTravelerRouteChanges():Object
        {
            var before:int=rcEpoch;var saved:Object=rcScope;var pending:Object=rcPending;
            var current:Boolean=rcCurrent(saved,before);
            if(!current || rcEpoch!==before || rcScope!==saved || rcPending!==pending)
                return {available:false,latest:null,records:[],routingAuthority:false,cutoffAlertsSuppressed:false,storyCoverageVerified:false};
            return rcModel.view(rcExpanded);
        }
        private function rcReason(reason:String):String
        {
            if(reason=="previous_stop_completed")return "changesCompleted";
            if(reason=="previous_stop_unavailable")return "changesStopUnavailable";
            if(reason=="native_selected_order_reconciled")return "changesOrder";
            if(reason=="fresh_native_geometry")return "changesGeometry";
            if(reason=="choice_required")return "changesChoice";
            if(reason=="no_remaining_destination")return "changesNoDestination";
            if(["no_pin","ambiguous_native_markers","no_visible_native_pin","outside_current_world_or_unresolved","outside_streamed_range","no_path_within_streamed_corridor","endpoint_not_walkable","endpoint_floor_mismatch","endpoint_unavailable","endpoint_changed","search_area_or_invalid_radius","search_area_or_invalid_position","native_pin_identity_mismatch"].indexOf(reason)>=0)return "changesLocation";
            return "changesCoverage";
        }
        private function rcName(questId:String,objectiveId:String):String
        {
            var row:Object=wmKnownPair(questId,objectiveId);
            return row!=null && typeof row.title=="string" && row.title!="" ? wmEscape(row.title.substr(0,64).replace(/[\uD800-\uDBFF]$/,"")+(row.title.length>64?"…":"")) : wmEscape(wpText("changesUnknownStop"));
        }
        private function rcInfo(info:String):String
        {
            if(wmTab!="selected" || rsActive || coActive)return info;
            var saved:Object=rcScope;var before:int=rcEpoch;var pending:Object=rcPending;
            var view:Object=GetTravelerRouteChanges();
            var body:String=wmEscape(wpText("changesTitle"))+": ";
            if(!view.available)body+=wmEscape(wpText("changesUnavailable"));
            else if(rcState!="")body+=wmEscape(wpText(rcState));
            else if(view.latest==null)body+=wmEscape(wpText("changesEmpty"));
            else
            {
                var row:Object=view.latest;body+=wmEscape(wpText(rcReason(row.reason)));
                if(rcExpanded)
                {
                    body+="<br>"+wmEscape(wpText("changesFrom"))+": "+rcName(row.fromQuestId,row.fromObjectiveId);
                    if(row.kind!="guidance_unavailable")body+="<br>"+wmEscape(wpText("changesTo"))+": "+rcName(row.questId,row.objectiveId);
                    body+="<br>"+wmEscape(wpText("changesScope"));
                }
            }
            var current:Boolean=rcCurrent(saved,before);
            if(rcEpoch!==before || rcScope!==saved || rcPending!==pending || !current)
                body=wmEscape(wpText("changesTitle"))+": "+wmEscape(wpText("changesUnavailable"));
            return rcExpanded && current ? body : body+"<br><br>"+info;
        }
        private function rcRefreshClick(event:Event):void {event.stopImmediatePropagation();RequestTravelerRouteChanges();}
        private function rcExpandClick(event:Event):void
        {event.stopImmediatePropagation();rcToggle();}
        private function rcToggle():void
        {if(GetTravelerRouteChanges().latest==null)return;rcExpanded=!rcExpanded;wjRenderWanted=true;}
        private function rcDraw():void
        {
            if(wmActions==null)return;
            if(rcRefreshButton==null)
            {
                rcRefreshButton=ndMakeAction(wmActions,"changesRefresh");rcExpandButton=ndMakeAction(wmActions,"changesShow");
                rcRefreshButton.addEventListener(MouseEvent.CLICK,rcRefreshClick,false,0,true);
                rcExpandButton.addEventListener(MouseEvent.CLICK,rcExpandClick,false,0,true);
            }
            var show:Boolean=wpOpen && wmTab=="selected" && !rsActive && !coActive && wmMove==null && wmQueued==null && wmPendingCommand==null && !wmDiscardConfirm;
            // One automatic read per fresh deferral snapshot. Failure never loops.
            if(show && rcScope!==dfSnapshot && dfSnapshot!=null && dfPending==null)RequestTravelerRouteChanges();
            var view:Object=GetTravelerRouteChanges();
            ndSetAction(rcRefreshButton,"changesRefresh");ndSetAction(rcExpandButton,rcExpanded?"changesHide":"changesShow");
            rcRefreshButton.visible=show && rcPending==null;
            rcExpandButton.visible=show && view.latest!=null && rcPending==null;
        }
