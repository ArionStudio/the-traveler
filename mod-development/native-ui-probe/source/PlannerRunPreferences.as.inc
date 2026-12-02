        // Explicit per-checkpoint settings draft. No gameplay/native settings,
        // itinerary membership, tracking, route geometry or meditation writes.
        private var rsActive:Boolean = false;
        private var rsSerial:int = 0;
        private var rsOwner:String = "";
        private var rsGeneration:int = 0;
        private var rsPending:Object = null;
        private var rsCancellation:Object = null;
        private var rsDraft:Object = null;
        private var rsReadRequest:int = 0;
        private var rsLoad:int = 0;
        private var rsRevision:int = 0;
        private var rsModule:int = -1;
        private var rsIndex:int = 0;
        private var rsApplyFocused:Boolean = false;
        private var rsMessage:String = "";
        private var rsDirty:Boolean = false;
        private var rsRenderWanted:Boolean = false;
        private var rsHeld:Object;
        private var rsReceipts:int = 0;
        private var rsFields:Array;
        private var rsModules:Array;
        private var rsPanel:Sprite;
        private var rsRows:Array;
        private var rsHelp:MovieClip;
        private var rsFooter:MovieClip;
        private var rsEntry:MovieClip;
        private var rsApplyButton:MovieClip;
        private var rsBackButton:InputFeedbackButton;

        private function rsReceipt(stageName:String,reason:String):void
        {
            if(rsReceipts>=16) return;
            rsReceipts++;
            trace("TRAVELER_RUN_SETTINGS_UI|stage="+wjDiagnosticCode(stageName)+"|request="+(rsPending!=null?rsPending.token:rsReadRequest)+"|owner="+wjDiagnosticCode(rsOwner)+"|generation="+rsGeneration+"|reason="+wjDiagnosticCode(reason)+"|navigation=false");
        }
        private function rsInit():void
        {
            rsFields=["respectLevels","levelMargin","fastTravelMode","fastTravelThresholdMetres","ordinaryTravelMode","allowBoatShortcuts","preserveDestination","allowMeditation","includeRevealedLocations","informationScope","manualOrdering"];
            rsModules=[[0,1,9,8,10,6],[2,3,4,5],[7]];
            rsHeld={};rsRows=[];
            dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.run.preferences",[rsReceive]));
            addEventListener(Event.ENTER_FRAME,rsFrame,false,0,true);
        }
        private function rsValues(value:Object,requireThreshold:Boolean=true):Object
        {
            if(value==null || value is Array) return null;
            var out:Object={};
            for(var i:int=0;i<rsFields.length;i++)
            {
                var field:String=rsFields[i];
                var item:Object=value[field];
                if(i==1 || i==2 || i==3 || i==4 || i==9)
                {
                    var maximum:int=i==1?100:(i==3?1000000:(i==4?3:(i==9?1:2)));
                    if(!epInt(item,0,maximum)) return null;
                    out[field]=int(item);
                }
                else
                {
                    if(typeof item!="boolean") return null;
                    out[field]=item;
                }
            }
            if(requireThreshold && out.fastTravelMode==1 && out.fastTravelThresholdMetres<=0) return null;
            return out;
        }
        private function rsCurrent():Boolean
        {
            return rsActive && wjUsable() && !wpDetails && rsOwner==wjOwner && rsGeneration==wjGeneration;
        }
        public function OpenTravelerRunPreferences():Boolean
        {
            if(!wjUsable() || wpDetails || wmMove!=null || wmDiscardConfirm || wmQueued!=null || wmPendingCommand!=null || wjOwner=="" || rsSerial==2147483647) return false;
            rsClose(false);
            rsSerial++;
            rsOwner=wjOwner;rsGeneration=wjGeneration;rsActive=true;
            rsDraft=null;rsReadRequest=rsLoad=rsRevision=0;rsModule=-1;rsIndex=0;rsDirty=false;
            rsMessage="runSettingsPending";rsReceipts=0;rsHeld={};
            var token:int=ndNonce();
            var started:int=getTimer();
            if(token<=0 || started<0) {rsClose(false);return false;}
            rsPending={token:token,kind:"read",serial:rsSerial,owner:rsOwner,generation:rsGeneration,started:started,queued:true,dispatched:false,cleaned:false};
            rsReceipt("opened","explicit_read");wjRenderWanted=true;
            rsRenderWanted=true;
            return true;
        }
        private function rsClose(redraw:Boolean=true):void
        {
            var token:int=rsPending!=null?int(rsPending.token):rsReadRequest;
            if(token>0) rsCancellation={token:token,owner:rsOwner,generation:rsGeneration};
            rsActive=false;rsApplyFocused=false;rsPending=null;rsDraft=null;rsReadRequest=rsLoad=rsRevision=0;rsDirty=false;
            if(rsPanel) rsPanel.visible=false;
            if(redraw) wjRenderWanted=true;
        }
        private function rsFrame(event:Event):void
        {
            var cancel:Object=rsCancellation;
            rsCancellation=null;
            if(cancel!=null) dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerCancelRunPreferences",[cancel.token,cancel.owner,cancel.generation]));
            if(!rsActive) return;
            if(!rsCurrent()) {rsReceipt("closed","context_changed");rsClose();return;}
            var intent:Object=rsPending;
            if(intent!=null)
            {
                var now:int=getTimer();
                if(now<intent.started || now-intent.started>5000) {rsReceipt("failed","timeout");rsMessage="runSettingsFailed";rsDraft=null;rsCloseRequest();wjRenderWanted=true;return;}
                if(intent.cleaned!==true)
                {
                    intent.cleaned=true;
                    ndReset();if(rsPending!==intent || !rsCurrent()) return;
                    rpCancel();if(rsPending!==intent || !rsCurrent()) return;
                    epCancel();if(rsPending!==intent || !rsCurrent()) return;
                    wjCancelDetail();if(rsPending!==intent || !rsCurrent()) return;
                    wjDetailWanted=wjWantFocus=false;
                }
                if(intent.queued===true && intent.dispatched!==true)
                {
                    intent.queued=false;intent.dispatched=true;
                    rsReceipt("dispatch",intent.kind);
                    if(intent.kind=="read") dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerReadRunPreferences",[intent.token,intent.owner,intent.generation]));
                    else dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerApplyRunPreferences",[intent.token,intent.owner,intent.generation,intent.readRequest,intent.load,intent.revision,intent.payload]));
                }
            }
            if(rsRenderWanted) {rsRenderWanted=false;rsDraw();}
        }
        private function rsCloseRequest():void
        {
            if(rsPending!=null) rsCancellation={token:rsPending.token,owner:rsPending.owner,generation:rsPending.generation};
            rsPending=null;rsReadRequest=0;
        }
        private function rsReceive(data:Object):void
        {
            var intent:Object=rsPending;
            if(intent==null || intent.dispatched!==true || data==null || data is Array) return;
            var token:Object=data.requestId;
            var owner:Object=data.owner;
            var generation:Object=data.bindingGeneration;
            if(token!==intent.token || owner!==intent.owner || generation!==intent.generation) {rsReceipt("ignored","foreign_reply");return;}
            var schema:Object=data.schemaVersion;
            var kind:Object=data.kind;
            var success:Object=data.success;
            var reason:Object=data.reason;
            var load:Object=data.checkpointLoadSerial;
            var revision:Object=data.checkpointRevision;
            var applied:Object=data.applied;
            var values:Object=rsValues(data);
            var now:int=getTimer();
            if(rsPending!==intent || !rsCurrent()) return;
            if(schema!==1 || kind!==intent.kind || typeof success!="boolean" || typeof reason!="string" || reason.length>96 ||
                !epInt(load,1,2147483647) || !epInt(revision,0,2147483647) || now<intent.started || now-intent.started>5000 ||
                typeof applied!="boolean" || (intent.kind=="read" && applied!==false) ||
                (success && (reason!="" || values==null)) || (intent.kind=="apply" && (
                (success && (applied!==true || load!==intent.load || revision!==intent.revision+1)))))
            {
                rsCancellation={token:intent.token,owner:intent.owner,generation:intent.generation};
                rsPending=null;rsReadRequest=0;rsDraft=null;rsMessage="runSettingsFailed";
                rsReceipt("rejected","invalid_or_uncertain_reply");wjRenderWanted=true;return;
            }
            rsPending=null;
            if(!success)
            {
                rsCancellation={token:intent.token,owner:intent.owner,generation:intent.generation};
                rsDraft=null;rsReadRequest=0;rsMessage="runSettingsFailed";
                rsReceipt("failed",reason);wjRenderWanted=true;return;
            }
            rsDraft=values;rsLoad=int(load);rsRevision=int(revision);rsDirty=false;
            if(intent.kind=="read") {rsReadRequest=int(token);rsMessage="runSettingsScope";}
            else {rsReadRequest=0;rsMessage="runSettingsSaved";}
            rsReceipt("accepted",intent.kind);wjRenderWanted=true;
        }
        private function rsPayload(value:Object):String
        {
            var valid:Object=rsValues(value);
            if(valid==null) return "";
            var parts:Array=[];
            for(var i:int=0;i<rsFields.length;i++) parts.push(typeof valid[rsFields[i]]=="boolean"?(valid[rsFields[i]]?"1":"0"):String(valid[rsFields[i]]));
            var text:String=parts.join("|");
            return text.length<=96?text:"";
        }
        public function ApplyTravelerRunPreferences():Boolean
        {
            if(!rsCurrent() || rsPending!=null || rsReadRequest<=0 || rsRevision>=2147483647) return false;
            var payload:String=rsPayload(rsDraft);
            if(payload=="") return false;
            var token:int=ndNonce();
            var started:int=getTimer();
            if(token<=0 || started<0 || !rsCurrent() || rsPending!=null) return false;
            rsPending={token:token,kind:"apply",serial:rsSerial,owner:rsOwner,generation:rsGeneration,started:started,queued:true,dispatched:false,cleaned:true,
                readRequest:rsReadRequest,load:rsLoad,revision:rsRevision,payload:payload};
            rsMessage="runSettingsPending";rsReceipt("apply_queued","explicit_apply");wjRenderWanted=true;
            return true;
        }
        private function rsAdjust(direction:int):Boolean
        {
            if(!rsCurrent() || rsDraft==null || rsPending!=null || rsReadRequest<=0 || rsModule<0 || (direction!=1 && direction!=-1)) return false;
            var fieldIndex:int=int(rsModules[rsModule][rsIndex]);
            var name:String=rsFields[fieldIndex];
            var value:Object=rsDraft[name];
            if(typeof value=="boolean") rsDraft[name]=!value;
            else
            {
                var limit:int=fieldIndex==1?100:(fieldIndex==3?1000000:(fieldIndex==4?3:(fieldIndex==9?1:2)));
                var step:int=fieldIndex==3?100:1;
                var next:int=int(value)+direction*step;
                if(fieldIndex==1 || fieldIndex==3) next=Math.max(0,Math.min(limit,next));
                else if(next<0) next=limit;
                else if(next>limit) next=0;
                rsDraft[name]=next;
            }
            rsDirty=true;rsMessage="runSettingsScope";rsRenderWanted=true;
            rsReceipt("draft_changed",name);
            return true;
        }
        private function rsLabels(field:int):String
        {
            var value:Object=rsDraft[rsFields[field]];
            if(typeof value=="boolean") return wpText(value?"runSettingsOn":"runSettingsOff");
            if(field==2) return wpText(["runSettingsEnabled","runSettingsThresholdMode","runSettingsDisabled"][int(value)]);
            if(field==4) return wpText(["runSettingsFastest","runSettingsCurrent","runSettingsHorse","runSettingsFoot"][int(value)]);
            if(field==9) return wpText(value==0?"runSettingsNatural":"runSettingsFull");
            return String(value);
        }
        private function rsEnsureControls():void
        {
            if(rsEntry==null && wmTabs!=null)
            {
                rsEntry=ndMakeAction(wmTabs,"runSettingsTitle");
                rsEntry.addEventListener(MouseEvent.CLICK,rsEntryClick,false,0,true);
            }
            if(rsPanel!=null || !wpPanel) return;
            rsPanel=new Sprite();rsPanel.visible=false;wpPanel.addChild(rsPanel);
            for(var i:int=0;i<4;i++)
            {
                var row:MovieClip=wpMakeRow();rsPanel.addChild(row);row.validateNow();
                row.addEventListener(MouseEvent.CLICK,rsRowClick,false,0,true);
                row.addEventListener(MouseEvent.MOUSE_WHEEL,rsWheel,false,0,true);
                rsRows.push(row);
            }
            rsHelp=wpMakeRow();rsPanel.addChild(rsHelp);rsHelp.validateNow();rsHelp.mouseEnabled=false;
            rsFooter=wpMakeRow();rsPanel.addChild(rsFooter);rsFooter.validateNow();
            wpSetText(rsFooter,"",false,true);rsFooter["tfObjective"].visible=false;
            rsApplyButton=ndMakeAction(rsFooter,"runSettingsApply");
            rsBackButton=wmHint(rsFooter,NavigationCode.GAMEPAD_B,KeyCode.ESCAPE,"runSettingsCancel");
            rsApplyButton.addEventListener(MouseEvent.CLICK,rsApplyClick,false,0,true);
            rsBackButton.addEventListener(ButtonEvent.CLICK,rsBackClick,false,0,true);
        }
        private function rsLayoutTabs():void
        {
            rsEnsureControls();
            if(rsEntry!=null)
            {
                ndSetAction(rsEntry,"runSettingsTitle");
                rsEntry.visible=wpOpen && !wpDetails && !rsActive && wjOwner!="";
                if(!rsActive && !wpDetails) ndLayoutActions([wmKnownButton,wmSelectedButton,rsEntry],wmTabs);
            }
        }
        private function rsDraw():void
        {
            rsEnsureControls();
            rsLayoutTabs();
            if(rsPanel==null) return;
            rsPanel.visible=rsActive && rsCurrent();
            if(!rsPanel.visible) return;
            for(var j:int=0;j<wpRows.length;j++) (wpRows[j] as MovieClip).visible=false;
            for(j=0;j<wmDetailButtons.length;j++) (wmDetailButtons[j] as InputFeedbackButton).visible=false;
            wpInfo.visible=wpFooter.visible=wmTabs.visible=wmActions.visible=wmSummary.visible=false;
            var keys:Array=rsModule<0?["runSettingsGoals","runSettingsTravel","runSettingsWaiting"]:rsModules[rsModule];
            var first:int=rsModule<0?0:int(rsIndex/4)*4;
            var offset:Number=0;
            for(j=0;j<4;j++)
            {
                var own:MovieClip=rsRows[j] as MovieClip;
                var index:int=first+j;
                own.visible=rsDraft!=null && index<keys.length;
                if(!own.visible) continue;
                var text:String=rsModule<0?wpText(keys[index]):wpText("runSetting"+rsFields[int(keys[index])])+": "+rsLabels(int(keys[index]));
                wpSetText(own,wmEscape(text),index==rsIndex && !rsApplyFocused,false,420,20,-1,108);
                own.y=offset;offset+=own["mcBackground"].height+6;
            }
            var help:String=wpText("runSettingsTitle")+"<br><br>"+wpText(rsMessage!=""?rsMessage:"runSettingsScope");
            if(rsModule==1 || rsModule==2 || (rsModule==0 && (int(rsModules[0][rsIndex])==6 || int(rsModules[0][rsIndex])==10))) help+="<br><br>"+wpText("runSettingsDormant");
            if(rsDraft!=null && rsDraft.fastTravelMode==1 && rsDraft.fastTravelThresholdMetres<=0) help+="<br><br>"+wpText("runSettingsThresholdRequired");
            if(rsModule>=0) help+="<br><br>"+wpText("runSettingsChange");
            wpSetText(rsHelp,help,false,true,420,18,-1,240);rsHelp.y=offset;
            rsFooter.y=offset+rsHelp["mcBackground"].height+6;
            ndSetAction(rsApplyButton,rsReadRequest>0?"runSettingsApply":"runSettingsEdit");
            rsApplyButton.visible=rsDraft!=null && rsPending==null && (rsReadRequest==0 || (rsValues(rsDraft)!=null && rsRevision<2147483647));
            rsBackButton.label=wpText(rsModule<0?"runSettingsCancel":"list");
            wpSetText(rsApplyButton,wmEscape(wpText(rsReadRequest>0?"runSettingsApply":"runSettingsEdit")),rsApplyFocused && rsApplyButton.visible,false,Number(rsApplyButton["ndActionWidth"]),18,-1,90);
            ndLayoutActions([rsApplyButton,rsBackButton],rsFooter);
        }
        private function rsEntryClick(event:Event):void {event.stopImmediatePropagation();OpenTravelerRunPreferences();}
        private function rsApplyClick(event:Event):void
        {
            event.stopImmediatePropagation();
            if(rsReadRequest==0 && rsDraft!=null && rsPending==null) OpenTravelerRunPreferences();
            else ApplyTravelerRunPreferences();
        }
        private function rsBackClick(event:Event):void {event.stopImmediatePropagation();rsBack();}
        private function rsBack():void
        {
            rsApplyFocused=false;
            if(rsModule>=0) {rsModule=-1;rsIndex=0;rsRenderWanted=true;}
            else {rsReceipt("closed","user_cancel");rsClose();}
        }
        private function rsActivate():void
        {
            if(!rsCurrent() || rsDraft==null || rsPending!=null) return;
            if(rsApplyFocused)
            {
                if(rsReadRequest==0) OpenTravelerRunPreferences();
                else ApplyTravelerRunPreferences();
                return;
            }
            if(rsModule<0) {rsModule=rsIndex;rsIndex=0;rsRenderWanted=true;}
            else rsAdjust(1);
        }
        private function rsRowClick(event:MouseEvent):void
        {
            event.stopImmediatePropagation();
            var slot:int=rsRows.indexOf(event.currentTarget);
            if(slot<0 || !rsCurrent() || rsDraft==null) return;
            var index:int=(rsModule<0?0:int(rsIndex/4)*4)+slot;
            var length:int=rsModule<0?3:rsModules[rsModule].length;
            if(index>=length) return;
            rsApplyFocused=false;rsIndex=index;rsActivate();rsRenderWanted=true;
        }
        private function rsNavigate(direction:int):void
        {
            if(rsDraft==null || rsPending!=null) return;
            var length:int=rsModule<0?3:rsModules[rsModule].length;
            if(rsApplyFocused)
            {
                if(direction<0) rsApplyFocused=false;
            }
            else if(direction>0 && rsIndex==length-1 && (rsReadRequest==0 || (rsValues(rsDraft)!=null && rsRevision<2147483647))) rsApplyFocused=true;
            else rsIndex=Math.max(0,Math.min(length-1,rsIndex+direction));
            rsRenderWanted=true;
        }
        private function rsWheel(event:MouseEvent):void
        {
            event.stopImmediatePropagation();
            if(rsCurrent()) rsNavigate(event.delta>0?-1:1);
        }
        private function rsHandleInput(event:InputEvent):Boolean
        {
            if(!wjUsable() || event.handled || !rsActive) return false;
            var d:InputDetails=event.details;
            var down:Boolean=d.value==InputValue.KEY_DOWN;
            var up:Boolean=d.value==InputValue.KEY_UP;
            var back:Boolean=d.code==KeyCode.ESCAPE || d.code==KeyCode.PAD_B_CIRCLE;
            var activate:Boolean=d.code==KeyCode.ENTER || d.code==KeyCode.PAD_A_CROSS;
            var previous:Boolean=d.code==KeyCode.UP || d.code==KeyCode.PAD_DIGIT_UP;
            var next:Boolean=d.code==KeyCode.DOWN || d.code==KeyCode.PAD_DIGIT_DOWN;
            var left:Boolean=d.code==KeyCode.LEFT || d.code==KeyCode.PAD_DIGIT_LEFT;
            var right:Boolean=d.code==KeyCode.RIGHT || d.code==KeyCode.PAD_DIGIT_RIGHT;
            // Only the explicit focused module owns these standard controls.
            // Global map/profile keys and triggers always continue natively.
            if(!back && !activate && !previous && !next && !left && !right) return false;
            if(!down && !up) return false;
            var key:String="$"+d.code;
            if(up) delete rsHeld[key];
            if(down && rsHeld[key]!==true)
            {
                rsHeld[key]=true;
                if(back) rsBack();
                else if(activate) rsActivate();
                else if(previous) rsNavigate(-1);
                else if(next) rsNavigate(1);
                else if(left && !rsApplyFocused) rsAdjust(-1);
                else if(right && !rsApplyFocused) rsAdjust(1);
            }
            event.handled=true;event.stopImmediatePropagation();return true;
        }
