        // Activity-only planner metadata. No completion, tracking, route geometry,
        // region-visit inference or automatic native mutation. Reads/actions run
        // on a later owned frame; callbacks only validate and cache primitives.
        private var dfPending:Object = null;
        private var dfCancellation:Object = null;
        private var dfSnapshot:Object = null;
        private var dfSerial:int = 0;
        private var dfSeenRequest:int = 0;
        private var dfResultToken:int = 0;
        private var dfMessage:String = "";
        private var dfReceipts:int = 0;
        private var dfManualButton:MovieClip;
        private var dfLevelButton:MovieClip;
        private var dfRegionButton:MovieClip;
        private var dfRestoreButton:MovieClip;
        private var dfRefreshButton:MovieClip;

        private function dfReceipt(stageName:String,reason:String):void
        {
            if(dfReceipts>=16) return;
            dfReceipts++;
            trace("TRAVELER_DEFERRAL_UI|stage="+wjDiagnosticCode(stageName)+"|request="+(dfPending!=null?dfPending.token:dfResultToken)+"|reason="+wjDiagnosticCode(reason)+"|count="+(dfSnapshot!=null?dfSnapshot.records.length:0)+"|navigation=false|metadata_only=true");
        }
        private function dfInit():void
        {
            dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.deferrals",[dfReceive]));
            addEventListener(Event.ENTER_FRAME,dfFrame,false,0,true);
        }
        private function dfRetire(cancel:Boolean=true):void
        {
            var old:Object=dfPending;
            dfPending=null;
            if(cancel && old!=null) dfCancellation={token:old.token,context:old.context};
        }
        private function dfReset():void
        {
            dfRetire();dfSnapshot=null;dfSeenRequest=dfResultToken=0;dfMessage="";
            if(dfSerial<2147483647) dfSerial++;
            if(dfManualButton!=null) dfManualButton.visible=dfLevelButton.visible=dfRegionButton.visible=dfRestoreButton.visible=dfRefreshButton.visible=false;
        }
        private function dfDispose():void
        {
            dfReset();removeEventListener(Event.ENTER_FRAME,dfFrame);
        }
        private function dfAbortNext():void
        {
            if(dfPending!=null && dfPending.purpose=="next") dfRetire();
        }
        private function dfBinding(intent:Object):Boolean
        {
            if(intent==null || !wjUsable() || rsActive || intent.serial!==dfSerial) return false;
            var view:Object=wmAdapter.getView();
            return view.owner===intent.owner && view.bindingGeneration===intent.generation && view.known.fresh===true &&
                view.known.requestId===intent.catalogueRequest && view.known.context===intent.catalogueContext &&
                intent.serial===dfSerial && wjUsable();
        }
        private function dfCurrent(intent:Object):Boolean
        {
            if(!dfBinding(intent)) return false;
            if(intent.purpose=="next") return ndFlow===intent.destination && ndCurrent(intent.destination) && rpProjection!=null &&
                rpProjection.checkpointLoadSerial===intent.load && rpProjection.checkpointRevision===intent.revision;
            if(intent.kind=="apply")
            {
                var view:Object=wmAdapter.getView();
                return wmTab=="selected" && view.selectedFresh===true && view.runtimeEpoch===intent.epoch && view.revision===intent.membershipRevision &&
                    wpIndex>=0 && wpIndex<wpData.length && wpData[wpIndex].questId===intent.questId && wpData[wpIndex].id===intent.id &&
                    wmMove==null && wmQueued==null && wmPendingCommand==null && !wmDiscardConfirm;
            }
            return true;
        }
        private function dfCacheCurrent():Boolean
        {
            if(dfSnapshot==null || !wjUsable() || rsActive) return false;
            var view:Object=wmAdapter.getView();
            return view.owner===dfSnapshot.owner && view.bindingGeneration===dfSnapshot.generation && view.known.fresh===true &&
                view.known.requestId===dfSnapshot.catalogueRequest && view.known.context===dfSnapshot.catalogueContext;
        }
        private function dfRequestRead(purpose:String="ui",destination:Object=null,token:int=0):Boolean
        {
            if(!wjUsable() || rsActive || (dfPending!=null && dfPending.kind=="apply") || dfSerial==2147483647) return false;
            var before:int=dfSerial;var previous:Object=dfPending;
            var view:Object=wmAdapter.getView();
            if(view.known.fresh!==true || (purpose!="ui" && purpose!="next")) return false;
            if(purpose=="next" && (destination==null || ndFlow!==destination || rpProjection==null)) return false;
            if(token==0) token=ndNonce();
            var started:int=getTimer();
            if(token<=0 || started<0 || dfSerial!==before || dfPending!==previous || !wjUsable() || rsActive) return false;
            dfRetire();dfSerial++;
            dfSnapshot=null;dfResultToken=0;dfSeenRequest=view.known.requestId;dfMessage="deferralPending";dfReceipts=0;
            dfPending={kind:"read",purpose:purpose,token:token,serial:dfSerial,owner:view.owner,generation:view.bindingGeneration,
                catalogueRequest:view.known.requestId,catalogueContext:view.known.context,context:view.owner+":g:"+view.bindingGeneration+":deferrals",
                started:started,dispatched:false,destination:destination,load:purpose=="next"?rpProjection.checkpointLoadSerial:0,
                revision:purpose=="next"?rpProjection.checkpointRevision:0,questId:"",id:""};
            dfReceipt("queued","read");wjRenderWanted=true;return true;
        }
        private function dfApply(action:String):Boolean
        {
            if(action!="manual" && action!="next_level" && action!="next_region_visit" && action!="restore") return false;
            var saved:Object=dfSnapshot;var before:int=dfSerial;var current:Boolean=dfCacheCurrent();
            if(dfSnapshot!==saved || dfSerial!==before) return false;
            if(dfPending!=null || !current || dfSnapshot.readRequest<=0 || dfSerial==2147483647 || wmTab!="selected" || wpIndex<0 || wpIndex>=wpData.length ||
                ndFlow!=null || ndFollow!=null || wmMove!=null || wmQueued!=null || wmPendingCommand!=null || wmDiscardConfirm) return false;
            if(action=="next_region_visit" && dfSnapshot.regionProducerVerified!==true) return false;
            var view:Object=wmAdapter.getView();
            var row:Object=wpData[wpIndex];
            if(view.selectedFresh!==true || (action!="restore" && (row.resolved!==true || row.available!==true || row.completed===true))) return false;
            var record:Object=dfRecord(row);
            if(action=="restore" ? record==null : record!=null) return false;
            var token:int=ndNonce();var started:int=getTimer();
            if(token<=0 || started<0 || dfSerial!==before || dfPending!=null || dfSnapshot!==saved || !wjUsable() || rsActive || wpIndex<0 || wpIndex>=wpData.length || wpData[wpIndex]!==row) return false;
            dfSerial++;
            dfPending={kind:"apply",purpose:"ui",action:action,token:token,serial:dfSerial,owner:view.owner,generation:view.bindingGeneration,
                catalogueRequest:view.known.requestId,catalogueContext:view.known.context,context:view.owner+":g:"+view.bindingGeneration+":deferrals",
                started:started,dispatched:false,readRequest:dfSnapshot.readRequest,load:dfSnapshot.loadSerial,revision:dfSnapshot.checkpointRevision,
                deferralRevision:dfSnapshot.deferralRevision,questId:row.questId,id:row.id,epoch:view.runtimeEpoch,membershipRevision:view.revision};
            dfSnapshot=null;dfResultToken=0;dfMessage="deferralPending";dfReceipts=0;
            dfReceipt("queued",action);wjRenderWanted=true;return true;
        }
        private function dfFrame(event:Event):void
        {
            var cancel:Object=dfCancellation;dfCancellation=null;
            if(cancel!=null) dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerCancelDeferralRequest",[cancel.token,cancel.context]));
            var intent:Object=dfPending;
            if(intent==null) return;
            var now:int=getTimer();
            var current:Boolean=dfCurrent(intent);
            if(dfPending!==intent) return;
            if(now<intent.started || now-intent.started>5000 || !current)
            {dfMessage="deferralFailed";dfSnapshot=null;dfResultToken=intent.token;dfReceipt("rejected","context_or_timeout");dfRetire();wjRenderWanted=true;return;}
            if(intent.dispatched===true) return;
            // Clean older detail intent on this frame, never in a native callback.
            if(intent.kind=="apply")
            {
                wjCancelDetail();
                if(dfPending!==intent || !dfCurrent(intent)) return;
                wjDetailWanted=wjWantFocus=false;
                rpCancel();if(dfPending!==intent || !dfCurrent(intent)) return;
                epCancel();if(dfPending!==intent || !dfCurrent(intent)) return;
            }
            intent.dispatched=true;dfReceipt("dispatch",intent.kind);
            if(intent.kind=="read") dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerReadDeferrals",[intent.token,intent.context,intent.owner,intent.generation,intent.catalogueRequest,intent.catalogueContext]));
            else dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerApplyDeferral",[intent.token,intent.context,intent.owner,intent.generation,intent.readRequest,intent.load,intent.revision,intent.deferralRevision,intent.questId,intent.id,intent.action]));
        }
        private function dfReceive(data:Object):void
        {
            var intent:Object=dfPending;
            if(intent==null || intent.dispatched!==true || data==null || data is Array) return;
            var token:Object=data.requestId;var context:Object=data.context;var owner:Object=data.owner;var generation:Object=data.bindingGeneration;
            if(token!==intent.token || context!==intent.context || owner!==intent.owner || generation!==intent.generation) return;
            var schema:Object=data.schemaVersion;var kind:Object=data.kind;var success:Object=data.success;var reason:Object=data.reason;var applied:Object=data.applied;
            var catalogue:Object=data.catalogueRequestId;var catalogueContext:Object=data.catalogueContext;
            var load:Object=data.loadSerial;var revision:Object=data.checkpointRevision;var deferralRevision:Object=data.deferralRevision;
            var questId:Object=data.questId;var id:Object=data.objectiveId;var action:Object=data.action;
            var playerLevel:Object=data.playerLevel;var levelSource:Object=data.levelSource;
            var regionVerified:Object=data.regionProducerVerified;
            var incoming:Object=data.records;var visits:Object=data.visitHistory;
            var records:Array=[];var history:Array=[];
            var valid:Boolean=incoming is Array && visits is Array;
            var count:int=valid?incoming.length:0;var visitCount:int=valid?visits.length:0;
            if(count>64 || visitCount>256) valid=false;
            var i:int;var item:Object;
            if(valid)
            {
                for(i=0;i<count;i++) {item=incoming[i];if(item==null || item is Array){valid=false;break;}records.push({questId:item.questId,objectiveId:item.objectiveId,condition:item.condition,level:item.level,regionId:item.regionId,visitSerial:item.visitSerial});}
                for(i=0;i<visitCount && valid;i++) {item=visits[i];if(item==null || item is Array){valid=false;break;}history.push({regionId:item.regionId,visitSerial:item.visitSerial});}
                if(incoming.length!==count || visits.length!==visitCount) valid=false;
            }
            var now:int=getTimer();
            // All supplied getters/native clocks have been consumed. No callback
            // may commit over a newer request, a changed pair or closed map.
            if(dfPending!==intent || !dfCurrent(intent)) return;
            if(schema!==1 || kind!==intent.kind || typeof success!="boolean" || typeof applied!="boolean" || typeof reason!="string" || reason.length>96 ||
                catalogue!==intent.catalogueRequest || catalogueContext!==intent.catalogueContext || questId!==intent.questId || id!==intent.id ||
                !epInt(load,1,2147483647) || !epInt(revision,0,2147483647) || !epInt(deferralRevision,0,2147483647) || deferralRevision>revision ||
                now<intent.started || now-intent.started>5000 || !valid || (!success && (count!=0 || visitCount!=0)) ||
                (intent.kind=="read" && applied!==false) || (success && (reason!=="" || !epInt(playerLevel,1,1000) || levelSource!=="native_player_level" || typeof regionVerified!="boolean")) ||
                (intent.kind=="apply" && action!==intent.action) || (success && intent.kind=="apply" && (applied!==true || load!==intent.load || revision!==intent.revision+1 || deferralRevision!==intent.deferralRevision+1)) ||
                (success && intent.purpose=="next" && (load!==intent.load || revision!==intent.revision)))
            {dfSnapshot=null;dfResultToken=intent.token;dfMessage="deferralFailed";dfReceipt("rejected","invalid_or_uncertain_reply");dfRetire();wjRenderWanted=true;return;}
            var snapshot:Object={schemaVersion:1,success:true,loadSerial:load,checkpointRevision:revision,deferralRevision:deferralRevision,records:records,visitHistory:history,
                playerLevel:playerLevel,regionProducerVerified:regionVerified,owner:intent.owner,generation:intent.generation,catalogueRequest:intent.catalogueRequest,catalogueContext:intent.catalogueContext,
                readRequest:intent.kind=="read"?intent.token:0};
            if(success)
            {
                var checker:TravelerDeferredStops=new TravelerDeferredStops();
                var begun:Object=checker.start(intent.owner,int(load));
                if(begun.applied!==true || checker.restoreCheckpoint(snapshot,intent.owner,int(begun.revision)).applied!==true)
                {dfSnapshot=null;dfResultToken=intent.token;dfMessage="deferralFailed";dfReceipt("rejected","invalid_metadata");dfRetire();wjRenderWanted=true;return;}
            }
            if(dfPending!==intent || !dfCurrent(intent)) return;
            dfPending=null;dfResultToken=intent.token;dfSnapshot=success?snapshot:null;
            dfMessage=success?(intent.kind=="apply"?"deferralApplied":""):"deferralFailed";
            if(!success && intent.action=="next_region_visit" && reason=="verified_region_visit_required") dfMessage="deferralRegionUnavailable";
            dfReceipt(success?"accepted":"failed",reason);wjRenderWanted=true;
            // Native Apply consumes read authority. A later explicit read is
            // required before another mutation; never retry an uncertain write.
        }
        private function dfGuide(projection:Object,token:int):Object
        {
            var saved:Object=dfSnapshot;var serial:int=dfSerial;
            if(dfPending!=null || dfResultToken!==token || !dfCacheCurrent() || projection==null || projection.checkpointLoadSerial!==dfSnapshot.loadSerial ||
                projection.checkpointRevision!==dfSnapshot.checkpointRevision) return {applied:false,reason:"deferral_context_unavailable"};
            var core:TravelerDeferredStops=new TravelerDeferredStops();
            var begun:Object=core.start(dfSnapshot.owner,int(dfSnapshot.loadSerial));
            if(begun.applied!==true || core.restoreCheckpoint(dfSnapshot,dfSnapshot.owner,int(begun.revision)).applied!==true) return {applied:false,reason:"invalid_deferrals"};
            var visits:Array=[];
            if(dfSnapshot.regionProducerVerified===true)
                for(var i:int=0;i<dfSnapshot.visitHistory.length;i++) visits.push({regionId:dfSnapshot.visitHistory[i].regionId,visitSerial:dfSnapshot.visitHistory[i].visitSerial,sourceReference:"native_journal_area_observation"});
            var refreshed:Object=core.refresh({runOwner:dfSnapshot.owner,loadSerial:dfSnapshot.loadSerial,sequence:1,projection:projection,
                playerLevel:dfSnapshot.playerLevel,regionVisits:visits,constraints:[]});
            if(refreshed.applied!==true) return refreshed;
            var result:Object=core.guidance(int(refreshed.sequence),int(refreshed.revision));
            if(dfSnapshot!==saved || dfSerial!==serial || !dfCacheCurrent() || dfResultToken!==token) return {applied:false,reason:"superseded_deferrals"};
            return result;
        }
        private function dfRecord(row:Object):Object
        {
            if(row==null || !dfCacheCurrent()) return null;
            for(var i:int=0;i<dfSnapshot.records.length;i++)
            {
                var record:Object=dfSnapshot.records[i];
                if(record.questId===row.questId && record.objectiveId===row.id &&
                    !(record.condition=="next_level" && dfSnapshot.playerLevel>record.level))
                {
                    if(record.condition=="next_region_visit" && dfSnapshot.regionProducerVerified===true)
                    {
                        var returned:Boolean=false;
                        for(var j:int=0;j<dfSnapshot.visitHistory.length;j++)
                            if(dfSnapshot.visitHistory[j].regionId===record.regionId && dfSnapshot.visitHistory[j].visitSerial>record.visitSerial) returned=true;
                        if(returned) continue;
                    }
                    return record;
                }
            }
            return null;
        }
        private function dfRowTitle(title:String,row:Object):String
        { return wmTab=="selected" && dfRecord(row)!=null?title+" · "+wpText("deferralBadge"):title; }
        private function dfInfo(info:String):String
        {
            if(wmTab!="selected") return info;
            var row:Object=wpData.length>0?wpData[wpIndex]:null;
            var record:Object=dfRecord(row);
            var message:String=record!=null?wpText(record.condition=="next_level"?"deferralLevelInfo":record.condition=="next_region_visit"?"deferralRegionInfo":"deferralManualInfo")+"<br>"+wpText("deferralWarning"):"";
            if(dfMessage!="") message=wpText(dfMessage)+(message!=""?"<br>"+message:"");
            return message!=""?message+"<br><br>"+info:info;
        }
        private function dfEnsureControls():void
        {
            if(dfManualButton!=null || wmActions==null) return;
            dfManualButton=ndMakeAction(wmActions,"deferralManual");dfLevelButton=ndMakeAction(wmActions,"deferralLevel");
            dfRegionButton=ndMakeAction(wmActions,"deferralRegion");
            dfRestoreButton=ndMakeAction(wmActions,"deferralRestore");dfRefreshButton=ndMakeAction(wmActions,"deferralRefresh");
            dfManualButton.addEventListener(MouseEvent.CLICK,dfManualClick,false,0,true);dfLevelButton.addEventListener(MouseEvent.CLICK,dfLevelClick,false,0,true);
            dfRestoreButton.addEventListener(MouseEvent.CLICK,dfRestoreClick,false,0,true);dfRefreshButton.addEventListener(MouseEvent.CLICK,dfRefreshClick,false,0,true);
            dfRegionButton.addEventListener(MouseEvent.CLICK,dfRegionClick,false,0,true);
        }
        private function dfManualClick(event:Event):void {event.stopImmediatePropagation();dfApply("manual");}
        private function dfLevelClick(event:Event):void {event.stopImmediatePropagation();dfApply("next_level");}
        private function dfRegionClick(event:Event):void {event.stopImmediatePropagation();dfApply("next_region_visit");}
        private function dfRestoreClick(event:Event):void {event.stopImmediatePropagation();dfApply("restore");}
        private function dfRefreshClick(event:Event):void {event.stopImmediatePropagation();dfRequestRead();}
        private function dfDrawControls():void
        {
            dfEnsureControls();if(dfManualButton==null) return;
            ndSetAction(dfManualButton,"deferralManual");ndSetAction(dfLevelButton,"deferralLevel");ndSetAction(dfRestoreButton,"deferralRestore");ndSetAction(dfRefreshButton,"deferralRefresh");
            ndSetAction(dfRegionButton,"deferralRegion");
            var view:Object=wmAdapter.getView();
            var idle:Boolean=wjUsable() && !rsActive && wmTab=="selected" && view.selectedFresh===true && dfPending==null && ndFlow==null && ndFollow==null && wmMove==null && wmQueued==null && wmPendingCommand==null && !wmDiscardConfirm;
            var row:Object=wpData.length>0?wpData[wpIndex]:null;var record:Object=dfRecord(row);
            var writable:Boolean=idle && dfCacheCurrent() && dfSnapshot.readRequest>0 && row!=null;
            dfManualButton.visible=dfLevelButton.visible=writable && record==null && row.resolved===true && row.available===true && row.completed!==true;
            dfRegionButton.visible=dfManualButton.visible && dfSnapshot.regionProducerVerified===true;
            dfRestoreButton.visible=writable && record!=null;
            dfRefreshButton.visible=idle;
            if(idle && view.known.fresh===true && dfSeenRequest!==view.known.requestId) dfRequestRead();
        }
