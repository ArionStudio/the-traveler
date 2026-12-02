        // Product actions inside the existing Planner scope: ordered next goal,
        // original endpoints, and separately authenticated explicit native Follow.
        private var ndSelector:TravelerNextDestination;
        private var ndFlow:Object = null;
        private var ndFollow:Object = null;
        private var ndSerial:int = 0;
        private var ndFollowNonce:int = 0;
        private var ndMessage:String = "";
        private var ndMessageQuest:String = "";
        private var ndMessageId:String = "";
        private var ndReceipts:int = 0;
        private var ndNextButton:MovieClip;
        private var ndFollowButton:MovieClip;

        private function ndReceipt(stageName:String,reason:String):void
        {
            if(ndReceipts>=12) return;
            ndReceipts++;
            trace("TRAVELER_DESTINATION_UI|stage="+wjDiagnosticCode(stageName)+"|intent="+ndSerial+"|reason="+wjDiagnosticCode(reason)+"|navigation=false");
        }
        private function ndInit():void
        {
            if(ndSelector==null) ndSelector=new TravelerNextDestination();
            dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.objective.follow",[ndReceiveFollow]));
        }
        private function ndCancel():void
        {
            var old:Object=ndFollow;
            ndFlow=ndFollow=null;
            removeEventListener(Event.ENTER_FRAME,ndFrame);
            if(old!=null) dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerCancelObjectiveFollow",[old.token,old.context]));
        }
        private function ndReset():void
        {
            ndMessage=ndMessageQuest=ndMessageId="";
            ndCancel();
        }
        private function ndNonce():int
        {
            var floor:Number=Math.max(wjNonce,rpLastToken,epLastToken,ndFollowNonce);
            if(floor>=2147483647) return 0;
            wjNonce=int(floor)+1;
            return wjNonce;
        }
        private function ndCapture(serial:int):Object
        {
            if(!wjUsable() || wmMove!=null || wmDiscardConfirm || wmQueued!=null || wmPendingCommand!=null || wpData.length==0) return null;
            var view:Object=wmAdapter.getView();
            if(view.known.fresh!==true || (wmTab=="selected" && view.selectedFresh!==true)) return null;
            var row:Object=wpData[wpIndex];
            return {serial:serial,owner:view.owner,generation:view.bindingGeneration,bindingEpoch:view.bindingEpoch,tab:wmTab,details:wpDetails,
                questId:row.questId,id:row.id,runtimeEpoch:view.runtimeEpoch,revision:view.revision,catalogueRequest:view.known.requestId,
                catalogueContext:view.known.context,started:getTimer()};
        }
        private function ndCurrent(intent:Object):Boolean
        {
            if(intent==null || ndSerial!==intent.serial || !wjUsable() || wmTab!==intent.tab || wpDetails!==intent.details || wmMove!=null || wmDiscardConfirm || wmQueued!=null || wmPendingCommand!=null || wpIndex<0 || wpIndex>=wpData.length) return false;
            var row:Object=wpData[wpIndex];
            if(row.questId!==intent.questId || row.id!==intent.id) return false;
            var view:Object=wmAdapter.getView();
            return view.owner===intent.owner && view.bindingGeneration===intent.generation && view.bindingEpoch===intent.bindingEpoch &&
                view.known.fresh===true && view.known.requestId===intent.catalogueRequest && view.known.context===intent.catalogueContext &&
                (intent.tab!="selected" || (view.runtimeEpoch===intent.runtimeEpoch && view.revision===intent.revision)) && ndSerial===intent.serial && wjUsable() &&
                wpIndex>=0 && wpIndex<wpData.length && wpData[wpIndex].questId===intent.questId && wpData[wpIndex].id===intent.id;
        }
        private function ndRefreshCurrent(intent:Object):Boolean
        {
            if(intent==null || ndSerial!==intent.serial || !wjUsable() || wmTab!==intent.tab || wpDetails!==intent.details || wmMove!=null || wmDiscardConfirm || wmQueued!=null ||
                (wmPendingCommand!=null && wmPendingCommand.event!=="OnPlannerReadManualSelection")) return false;
            var view:Object=wmAdapter.getView();
            return view.owner===intent.owner && view.bindingGeneration===intent.generation && view.bindingEpoch===intent.bindingEpoch &&
                (intent.tab!="selected" || (view.runtimeEpoch===intent.runtimeEpoch && view.revision===intent.revision)) && ndSerial===intent.serial && wjUsable();
        }
        private function ndEnd(intent:Object,key:String,reason:String,nativeReply:Boolean=false):void
        {
            if(ndFlow!==intent && ndFollow!==intent) return;
            ndMessage=key;ndMessageQuest=intent.questId;ndMessageId=intent.id;
            // The native publisher retires a matching Follow intent after its
            // SetFlashObject call. Never call WS again inside that callback.
            if(nativeReply && ndFollow===intent) ndFollow=null;
            ndReceipt("finished",reason);ndCancel();wjRenderWanted=true;
        }
        public function RequestTravelerNextDestination():Boolean
        {
            if(ndSerial==2147483647) return false;
            var serial:int=++ndSerial;
            ndCancel();
            if(ndSerial!==serial || ndFlow!=null || ndFollow!=null) return false;
            var intent:Object=ndCapture(serial);
            if(intent==null || intent.started<0 || ndSerial!==serial || ndFlow!=null || ndFollow!=null) return false;
            intent.phase="refresh";
            ndFlow=intent;ndMessage="destinationPending";ndReceipts=0;
            wjCancelDetail();
            // Cancelling the older native detail request is a callback boundary.
            // A newer action owns its flags, listeners and pending request.
            if(ndFlow!==intent || ndSerial!==serial || !ndCurrent(intent)) return false;
            wjDetailWanted=wjWantFocus=false;
            wjRefreshWanted=true;
            if(intent.tab=="selected") wmReadWanted=true;
            addEventListener(Event.ENTER_FRAME,ndFrame,false,0,true);
            ndReceipt("next_requested","explicit_refresh");wjRenderWanted=true;
            return true;
        }
        private function ndFrame(event:Event):void
        {
            var intent:Object=ndFlow!=null?ndFlow:ndFollow;
            if(intent==null) return;
            var now:int=getTimer();
            var refreshing:Boolean=intent===ndFlow && intent.phase=="refresh";
            if(now<intent.started || now-intent.started>6000 || !(refreshing?ndRefreshCurrent(intent):ndCurrent(intent))) {ndEnd(intent,"destinationBlocked","context_or_timeout");return;}
            // Both native reads temporarily hide rows. The clock/binding/CAS
            // guard still runs before waiting, and no changed revision is adopted.
            if(refreshing && wmPendingCommand!=null) return;
            if(ndFollow===intent)
            {
                if(intent.queued===true && intent.dispatched!==true)
                {
                    var view:Object=wmAdapter.getView();
                    if(view.known.fresh!==true || view.known.requestId!==intent.catalogueRequest || view.known.context!==intent.catalogueContext) {ndEnd(intent,"destinationFollowFailed","catalogue_changed");return;}
                    intent.queued=false;intent.dispatched=true;
                    if(ndFollow!==intent || !ndCurrent(intent)) return;
                    ndReceipt("follow_dispatch","explicit_follow");
                    dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerRequestObjectiveFollow",[intent.token,intent.context,intent.owner,intent.generation,intent.loadSerial,intent.savedRevision]));
                }
                return;
            }
            if(intent.phase=="refresh")
            {
                var current:Object=wmAdapter.getView();
                if(current.known.fresh!==true || current.known.requestId<=intent.catalogueRequest || wjRefreshWanted || (intent.tab=="selected" && current.selectedFresh!==true)) return;
                intent.catalogueRequest=current.known.requestId;intent.catalogueContext=current.known.context;
                if(wpData.length==0) {ndEnd(intent,"destinationNone","no_remaining_candidate");return;}
                intent.questId=wpData[wpIndex].questId;intent.id=wpData[wpIndex].id;
                var token:int=ndNonce();
                if(token==0 || ndFlow!==intent) {ndEnd(intent,"destinationBlocked","nonce_exhausted");return;}
                intent.policyToken=token;intent.phase="policy";
                if(!RequestTravelerRouteCandidatePolicy(token,intent.tab=="selected")) ndEnd(intent,"destinationBlocked","policy_unavailable");
                return;
            }
            if(intent.phase=="policy")
            {
                if(rpLastToken!==intent.policyToken) {ndEnd(intent,"destinationBlocked","policy_superseded");return;}
                if(rpPending!=null) return;
                if(rpProjection==null) {ndEnd(intent,"destinationBlocked","policy_failed");return;}
                var chosen:Object=ndSelector.select(rpProjection);
                if(ndFlow!==intent || !ndCurrent(intent)) return;
                if(chosen.applied!==true || chosen.destination==null)
                {ndEnd(intent,chosen.reason=="choice_required"?"destinationChoice":chosen.reason=="no_remaining_candidate"?"destinationNone":"destinationBlocked",String(chosen.reason));return;}
                var index:int=-1;
                for(var i:int=0;i<wpData.length;i++) if(wpData[i].questId===chosen.destination.questId && wpData[i].id===chosen.destination.id) index=i;
                if(index<0) {ndEnd(intent,"destinationBlocked","pair_not_in_current_rows");return;}
                wpIndex=index;
                if(!wmSelectAllowed(wpData[index])) {ndEnd(intent,"destinationBlocked","selected_goal_unresolved");return;}
                intent.questId=chosen.destination.questId;intent.id=chosen.destination.id;intent.details=true;intent.phase="endpoints";
                wpConfirm();
                var endpointToken:int=ndNonce();
                if(ndFlow!==intent || !ndCurrent(intent)) return;
                if(endpointToken==0 || !RequestTravelerObjectiveEndpoints(endpointToken)) {ndEnd(intent,"destinationBlocked","endpoint_request_unavailable");return;}
                if(ndFlow!==intent) return;
                intent.endpointToken=endpointToken;
                ndReceipt("destination_selected","ordered_candidate");return;
            }
            if(intent.phase=="endpoints")
            {
                if(epLastToken!==intent.endpointToken) {ndEnd(intent,"destinationBlocked","endpoint_superseded");return;}
                if(epPending!=null) return;
                var location:Object=GetTravelerObjectiveEndpoints();
                if(ndFlow!==intent || !ndCurrent(intent)) return;
                if(location.applied!==true || location.questId!==intent.questId || location.objectiveId!==intent.id) {ndEnd(intent,"destinationBlocked","endpoint_failed");return;}
                var key:String=location.kind=="no_pin"?"noPin":(location.kind=="outside_current_world" || location.kind=="no_visible_native_pin")?"pinOutsideRegion":location.kind=="inactive_objective"?"destinationBlocked":"";
                ndEnd(intent,key,"native_endpoint_accepted");
            }
        }
        public function RequestTravelerObjectiveFollow():Boolean
        {
            if(!wpDetails || ndSerial==2147483647) return false;
            var serial:int=++ndSerial;
            ndCancel();
            if(ndSerial!==serial || ndFlow!=null || ndFollow!=null) return false;
            var intent:Object=ndCapture(serial);
            var known:Object=intent!=null?wmKnownPair(intent.questId,intent.id):null;
            if(intent==null || intent.started<0 || known==null || known.available!==true || known.state!="active" || known.questState!="active") return false;
            var token:int=ndNonce();
            if(token==0 || ndSerial!==serial || ndFlow!=null || ndFollow!=null) return false;
            intent.token=token;intent.context=intent.owner+":g:"+intent.generation+":follow";intent.queued=false;intent.dispatched=false;
            ndFollowNonce=token;ndFollow=intent;ndMessage="destinationPending";ndReceipts=0;
            addEventListener(Event.ENTER_FRAME,ndFrame,false,0,true);
            ndReceipt("follow_begin","explicit_follow");wjRenderWanted=true;
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerBeginObjectiveFollow",[token,intent.questId,intent.id,intent.owner,intent.generation,intent.catalogueRequest,intent.catalogueContext]));
            return true;
        }
        public function ConfigureTravelerObjectiveFollow(token:Object,loadSerial:Object,savedRevision:Object):Boolean
        {
            var intent:Object=ndFollow;
            if(intent==null || token!==intent.token || intent.queued===true || intent.dispatched===true || !ndCurrent(intent) ||
                !epInt(loadSerial,1,2147483647) || !epInt(savedRevision,0,2147483647)) return false;
            intent.loadSerial=int(loadSerial);intent.savedRevision=int(savedRevision);intent.queued=true;
            ndReceipt("follow_queued","checkpoint_configured");return true;
        }
        private function ndReceiveFollow(data:Object):void
        {
            var intent:Object=ndFollow;
            if(intent==null || intent.dispatched!==true || data==null || data is Array || data.requestId!==intent.token || data.context!==intent.context || data.owner!==intent.owner || data.bindingGeneration!==intent.generation || data.questId!==intent.questId || data.objectiveId!==intent.id) return;
            var now:int=getTimer();
            if(now<intent.started || now-intent.started>6000 || !ndCurrent(intent) || data.schemaVersion!==1 || data.catalogueRequestId!==intent.catalogueRequest || data.catalogueContext!==intent.catalogueContext || data.checkpointLoadSerial!==intent.loadSerial || data.checkpointRevision!==intent.savedRevision ||
                typeof data.success!="boolean" || typeof data.reason!="string" || data.reason.length>128 || typeof data.trackSubmitted!="boolean" || typeof data.highlightSubmitted!="boolean" || typeof data.highlightAccepted!="boolean" || typeof data.trackObserved!="boolean" || typeof data.highlightObserved!="boolean" ||
                (data.trackObserved && !data.trackSubmitted) || (data.highlightObserved && !data.highlightSubmitted) || (data.highlightAccepted && !data.highlightSubmitted))
            {ndEnd(intent,"destinationFollowFailed","invalid_follow_outcome",true);return;}
            var success:Boolean=data.success===true && data.reason=="" && data.trackSubmitted===true && data.highlightSubmitted===true && data.highlightAccepted===true && data.trackObserved===true && data.highlightObserved===true;
            now=getTimer();
            if(ndFollow!==intent) return;
            if(now<intent.started || now-intent.started>6000 || !ndCurrent(intent)) {ndEnd(intent,"destinationFollowFailed","stale_follow_outcome",true);return;}
            ndEnd(intent,success?"destinationFollowed":"destinationFollowFailed",success?"native_follow_observed":"follow_unconfirmed",true);
            // Read updated native prose/tracking separately. This never calls Follow.
            if(ndSerial===intent.serial && ndFlow==null && ndFollow==null && ndCurrent(intent)) {wjDetailWanted=true;wjWantFocus=false;}
        }
        // Click-only actions reuse the shipped native row/font. No feedback
        // binding data or native shortcut registration is created.
        private function ndMakeAction(parent:MovieClip,label:String):MovieClip
        {
            var row:MovieClip=wpMakeRow();
            parent.addChild(row);row.validateNow();
            row["ndPlainAction"]=true;
            row.mouseEnabled=true;row.mouseChildren=false;
            parent.mouseEnabled=parent.mouseChildren=true;
            ndSetAction(row,label);
            return row;
        }
        private function ndSetAction(row:MovieClip,label:String):void
        {
            wpSetText(row,wmEscape(wpText(label)),false,false,388,18,-1,90);
            var width:Number=Math.min(388,Math.max(88,Number(row["tfObjective"].textWidth)+32));
            row["mcBackground"].x=width;
            wpSetText(row,wmEscape(wpText(label)),false,false,width,18,-1,90);
            row["ndActionWidth"]=width;
            if(row["mcPinIcon"]!=null) row["mcPinIcon"].visible=false;
            if(row["mcTrackIndicator"]!=null) row["mcTrackIndicator"].visible=false;
            if(row["mcSelection"]!=null) row["mcSelection"].visible=false;
        }
        private function ndLayoutActions(buttons:Array,row:MovieClip):void
        {
            var left:Number=row["mcBackground"].x-420+16;
            var cursor:Number=left;
            var top:Number=0;
            var lineHeight:Number=36;
            for(var i:int=0;i<buttons.length;i++)
            {
                var button:MovieClip=buttons[i] as MovieClip;
                var plain:Boolean=button["ndPlainAction"]===true;
                var hint:InputFeedbackButton=plain?null:button as InputFeedbackButton;
                if(hint!=null)
                {
                    hint.updateDataFromStage();
                    if((hint==wmUpButton || hint==wmDownButton) && InputManager.getInstance().isGamepad()) wmHideShortcut(hint);
                }
                if(!button.visible) continue;
                var width:Number=plain?Number(button["ndActionWidth"]):hint.getViewWidth()*hint.scaleX;
                var height:Number=plain?Number(button["mcBackground"].height):36;
                if(cursor>left && cursor+width>left+388) {cursor=left;top+=lineHeight+6;lineHeight=36;}
                button.x=cursor;button.y=plain?top:top+18;
                lineHeight=Math.max(lineHeight,height);cursor+=width+12;
            }
            row["mcBackground"].height=top+lineHeight;
            row["mcBackground"].y=row["mcBackground"].height/2;
        }
        private function ndEnsureControls():void
        {
            if(ndNextButton!=null || wmActions==null) return;
            ndNextButton=ndMakeAction(wmActions,"destinationNext");
            ndFollowButton=ndMakeAction(wmActions,"destinationFollow");
            ndNextButton.addEventListener(MouseEvent.CLICK,ndNextClick,false,0,true);
            ndFollowButton.addEventListener(MouseEvent.CLICK,ndFollowClick,false,0,true);
        }
        private function ndNextClick(event:Event):void {event.stopImmediatePropagation();RequestTravelerNextDestination();}
        private function ndFollowClick(event:Event):void {event.stopImmediatePropagation();RequestTravelerObjectiveFollow();}
        private function ndDrawControls():void
        {
            if(ndNextButton==null) return;
            var view:Object=wmAdapter.getView();
            var idle:Boolean=ndFlow==null && ndFollow==null && wmMove==null && wmQueued==null && wmPendingCommand==null && !wmDiscardConfirm;
            ndSetAction(ndNextButton,"destinationNext");ndSetAction(ndFollowButton,"destinationFollow");
            ndNextButton.visible=idle && wpOpen && wpData.length>0 && view.known.fresh===true && (wmTab!="selected" || view.selectedFresh===true);
            var row:Object=wpData.length>0?wmKnownPair(wpData[wpIndex].questId,wpData[wpIndex].id):null;
            ndFollowButton.visible=idle && wpDetails && row!=null && row.available===true && row.state=="active" && row.questState=="active";
        }
        private function ndDrawDetails():void
        {
            ndDrawControls();
            wmMemberButton.visible=wmBeginButton.visible=wmUpButton.visible=wmDownButton.visible=false;
            ndLayoutActions([ndNextButton,ndFollowButton],wmActions);
            wmActions.y=wpFooter.y+wpFooter["mcBackground"].height+6;
            wmActions.visible=ndNextButton.visible || ndFollowButton.visible;
        }
        private function ndHandleInput(event:InputEvent):Boolean
        {
            if(!wjUsable() || event.handled || wmMove!=null || wmDiscardConfirm) return false;
            // There are no Next/Follow key or trigger bindings. User navigation
            // cancels the old intent and continues to the native map handler.
            var d:InputDetails=event.details;
            if((ndFlow!=null || ndFollow!=null) && (d.value==InputValue.KEY_DOWN || d.value==InputValue.KEY_UP)) ndCancel();
            return false;
        }
        private function ndInfo(info:String):String
        {
            var shown:Boolean=ndMessage=="destinationPending" && (ndFlow!=null || ndFollow!=null);
            if(!shown && ndMessage!="" && wpData.length>0) shown=wpData[wpIndex].questId===ndMessageQuest && wpData[wpIndex].id===ndMessageId;
            return shown?wpText(ndMessage)+"<br><br>"+info:info;
        }
        private function ndPointerCancel(event:Event):void
        {
            if(ndFlow!=null || ndFollow!=null) ndCancel();
        }
        private function ndRefreshHints():void
        {
            if(ndNextButton==null) return;
            ndSetAction(ndNextButton,"destinationNext");ndSetAction(ndFollowButton,"destinationFollow");
        }
