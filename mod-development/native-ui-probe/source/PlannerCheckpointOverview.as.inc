        // Explicit loaded-checkpoint metadata draft. Native keyboard input and
        // Apply run on later frames. This pane never saves/loads or assigns a
        // save to a fabricated archive/causal branch.
        private var coActive:Boolean=false;
        private var coSerial:int=0;
        private var coOwner:String="";
        private var coGeneration:int=0;
        private var coPending:Object=null;
        private var coCancel:Object=null;
        private var coDraft:Object=null;
        private var coRead:int=0;
        private var coLoad:int=0;
        private var coRevision:int=0;
        private var coIndex:int=0;
        private var coDirty:Boolean=false;
        private var coUnassign:Boolean=false;
        private var coMessage:String="";
        private var coHeld:Object={};
        private var coEntry:MovieClip;
        private var coPanel:Sprite;
        private var coRows:Array=[];
        private var coHelp:MovieClip;
        private var coFooter:MovieClip;
        private var coEditButton:MovieClip;
        private var coClearButton:MovieClip;
        private var coApplyButton:MovieClip;
        private var coBackButton:MovieClip;
        private var coConfirmHint:InputFeedbackButton;
        private var coFields:Array=["runName","branchName","checkpointTitle","checkpointNote"];
        private var coLabels:Array=["plannerRunName","plannerBranchName","plannerCheckpointTitle","plannerCheckpointNote"];
        private function coInit():void
        {
            dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.checkpoint.overview",[coReceive]));
            addEventListener(Event.ENTER_FRAME,coFrame,false,0,true);
        }
        private function coCurrent():Boolean
        {
            return coActive && wjUsable() && !wpDetails && coOwner==wjOwner && coGeneration==wjGeneration;
        }
        private function coValues(data:Object):Object
        {
            if(data==null || data is Array) return null;
            var out:Object={};
            for(var i:int=0;i<coFields.length;i++)
            {
                var field:String=coFields[i];var value:Object=data[field];
                var limit:int=i<2?96:(i==2?160:2048);
                if(typeof value!="string" || value.length>limit) return null;
                out[field]=value;
            }
            return out;
        }
        private function coClose():void
        {
            teClose();
            var token:int=coPending!=null?int(coPending.token):coRead;
            if(token>0) coCancel={token:token,owner:coOwner,generation:coGeneration};
            coActive=false;coPending=null;coDraft=null;coRead=coLoad=coRevision=0;coDirty=coUnassign=false;
            if(coPanel!=null) coPanel.visible=false;
            wjRenderWanted=true;
        }
        public function OpenTravelerCheckpointOverview():Boolean
        {
            if(!wjUsable() || wpDetails || wmMove!=null || wmQueued!=null || wmPendingCommand!=null || wmDiscardConfirm || coSerial==2147483647) return false;
            coClose();coSerial++;coActive=true;coOwner=wjOwner;coGeneration=wjGeneration;coIndex=0;coHeld={};coMessage="plannerMetadataPending";
            var serial:int=coSerial;var token:int=ndNonce();var started:int=getTimer();
            if(coSerial!=serial || !coCurrent() || coPending!=null) return false;
            if(token<=0 || started<0) {coClose();return false;}
            coPending={token:token,kind:"read",serial:serial,owner:coOwner,generation:coGeneration,started:started,dispatched:false,cleaned:false};
            return true;
        }
        private function coQueue(kind:String):Boolean
        {
            if(!coCurrent() || coPending!=null || coDraft==null || coRead<=0 || coIndex<0 || coIndex>=4 || (kind!="text" && kind!="apply")) return false;
            if(kind=="text" && !InputManager.getInstance().isGamepad()) return coKeyboard();
            var serial:int=coSerial;var draft:Object=coDraft;var read:int=coRead;
            var values:Object=coValues(draft);var field:String=coFields[coIndex];
            if(values==null) return false;
            if(kind=="apply" && (!coDirty || coRevision==2147483647 || ((values.runName=="")!=(values.branchName=="")))) return false;
            var token:int=ndNonce();var started:int=getTimer();
            if(coSerial!=serial || coDraft!==draft || coRead!=read || coPending!=null || !coCurrent()) return false;
            if(token<=0 || started<0) return false;
            coPending={token:token,kind:kind,serial:serial,owner:coOwner,generation:coGeneration,started:started,dispatched:false,cleaned:true,
                read:read,load:coLoad,revision:coRevision,field:field,values:values,unassign:coUnassign};
            coMessage="plannerMetadataPending";wjRenderWanted=true;return true;
        }
        private function coKeyboard():Boolean
        {
            if(teContext!=null || coRows.length!=4)return false;
            var serial:int=coSerial;var draft:Object=coDraft;var read:int=coRead;var load:int=coLoad;var revision:int=coRevision;
            var index:int=coIndex;var field:String=coFields[index];
            var current:Function=function():Boolean {return coCurrent() && coSerial==serial && coDraft===draft && coRead==read && coLoad==load && coRevision==revision && coPending==null;};
            var accept:Function=function(text:String):void {if(!current())return;coDraft[field]=text;coDirty=true;coMessage="plannerMetadataScope";coHeld={};wjRenderWanted=true;};
            var opened:Boolean=teOpen(wpText(coLabels[index]),draft[field],index<2?96:index==2?160:2048,index==3,(coRows[index]["tfObjective"] as TextField).getTextFormat(),accept,current,wpText("runSettingsApply"),wpText("runSettingsCancel"));
            if(opened){coHeld={};cfHeld={};}
            return opened;
        }
        private function coFrame(event:Event):void
        {
            var cancel:Object=coCancel;coCancel=null;
            if(cancel!=null) dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerCancelCheckpointOverview",[cancel.token,cancel.owner,cancel.generation]));
            if(!coActive) return;
            var intent:Object=coPending;
            if(intent==null) {if(!coCurrent()) coClose();return;}
            var now:int=getTimer();var current:Boolean=coCurrent();
            if(coPending!==intent) return;
            if(!current || now<intent.started || now-intent.started>120000)
            {coCancel={token:intent.token,owner:intent.owner,generation:intent.generation};coPending=null;coDraft=null;coRead=0;coMessage="plannerMetadataFailed";wjRenderWanted=true;return;}
            if(intent.cleaned!==true)
            {
                intent.cleaned=true;
                rsClose(false);if(coPending!==intent || !coCurrent()) return;
                ndReset();if(coPending!==intent || !coCurrent()) return;
                wjCancelDetail();if(coPending!==intent || !coCurrent()) return;
            }
            if(intent.dispatched===true) return;
            intent.dispatched=true;
            if(intent.kind=="read") dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerReadCheckpointOverview",[intent.token,intent.owner,intent.generation]));
            else if(intent.kind=="text") dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerEditCheckpointLabel",[intent.token,intent.owner,intent.generation,intent.read,intent.load,intent.revision,intent.field,intent.values[intent.field]]));
            else dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerApplyCheckpointOverview",[intent.token,intent.owner,intent.generation,intent.read,intent.load,intent.revision,intent.values.runName,intent.values.branchName,intent.values.checkpointTitle,intent.values.checkpointNote,intent.unassign]));
        }
        private function coReceive(data:Object):void
        {
            var intent:Object=coPending;
            if(intent==null || intent.dispatched!==true || data==null || data is Array) return;
            var token:Object=data.requestId;var owner:Object=data.owner;var generation:Object=data.bindingGeneration;
            if(token!==intent.token || owner!==intent.owner || generation!==intent.generation) return;
            var schema:Object=data.schemaVersion;var kind:Object=data.kind;var success:Object=data.success;var reason:Object=data.reason;
            var load:Object=data.loadSerial;var revision:Object=data.checkpointRevision;var applied:Object=data.applied;
            var values:Object=coValues(data);var field:Object=data.field;var text:Object=data.text;
            var assigned:Object=data.associationAssigned;var initialized:Object=data.initialized;var count:Object=data.stopCount;
            var savePhase:Object=data.nativeSavePhase;var saveRevision:Object=data.nativeSaveRevision;
            var now:int=getTimer();var current:Boolean=coCurrent();
            if(coPending!==intent || !current) return;
            var valid:Boolean=schema===1 && kind===intent.kind && typeof success=="boolean" && typeof applied=="boolean" && typeof reason=="string" && reason.length<=96 &&
                epInt(load,1,2147483647) && epInt(revision,0,2147483647) && now>=intent.started && now-intent.started<=120000 &&
                (kind=="apply" || applied===false) && (!success || (reason=="" && values!=null && assigned===(values.runName!="" && values.branchName!="") && ((values.runName=="")===(values.branchName=="")) && typeof assigned=="boolean" && typeof initialized=="boolean" && epInt(count,0,64) && epInt(savePhase,0,4) && epInt(saveRevision,0,2147483647))) &&
                (!success || kind=="read" || (load===intent.load && revision===(kind=="apply"?intent.revision+1:intent.revision))) &&
                (!success || kind!="apply" || applied===true) &&
                (kind!="text" || (field===intent.field && typeof text=="string" && text.length<=(field=="checkpointNote"?2048:(field=="checkpointTitle"?160:96))));
            if(!valid)
            {coCancel={token:intent.token,owner:intent.owner,generation:intent.generation};coPending=null;coDraft=null;coRead=0;coMessage="plannerMetadataFailed";wjRenderWanted=true;return;}
            coPending=null;
            if(!success)
            {
                if(kind=="text" && applied===false && load===intent.load && revision===intent.revision && (reason=="input_cancelled" || reason=="invalid_labels")) coMessage="plannerMetadataScope";
                else {coDraft=null;coRead=0;coMessage="plannerMetadataFailed";}
                wjRenderWanted=true;return;
            }
            coLoad=int(load);coRevision=int(revision);
            if(kind=="read") {coDraft=values;coRead=int(token);coDirty=coUnassign=false;coMessage="plannerMetadataScope";}
            else if(kind=="text") {coDraft[intent.field]=text;coDirty=true;coMessage="plannerMetadataScope";}
            else {coDraft=values;coRead=0;coDirty=coUnassign=false;coMessage="plannerMetadataApplied";}
            wjRenderWanted=true;
        }
        private function coClear():void
        {
            if(!coCurrent() || coDraft==null || coPending!=null || coRead<=0) return;
            if(coIndex<2) {coDraft.runName="";coDraft.branchName="";coUnassign=true;}
            else coDraft[coFields[coIndex]]="";
            coDirty=true;coMessage="plannerMetadataScope";wjRenderWanted=true;
        }
        private function coEnsure():void
        {
            if(coEntry==null && wmTabs!=null)
            {coEntry=ndMakeAction(wmTabs,"plannerMetadataTitle");coEntry.addEventListener(MouseEvent.CLICK,coEntryClick,false,0,true);}
            if(coPanel!=null || !wpPanel) return;
            coPanel=new Sprite();wpPanel.addChild(coPanel);coPanel.visible=false;
            for(var i:int=0;i<4;i++)
            {var row:MovieClip=wpMakeRow();coPanel.addChild(row);row.validateNow();row.addEventListener(MouseEvent.CLICK,coRowClick,false,0,true);coRows.push(row);}
            coHelp=wpMakeRow();coPanel.addChild(coHelp);coHelp.validateNow();coHelp.mouseEnabled=coHelp.mouseChildren=false;
            coFooter=wpMakeRow();coPanel.addChild(coFooter);coFooter.validateNow();wpSetText(coFooter,"",false,true);coFooter["tfObjective"].visible=false;
            coEditButton=ndMakeAction(coFooter,"plannerMetadataEdit");coClearButton=ndMakeAction(coFooter,"plannerMetadataClear");coApplyButton=ndMakeAction(coFooter,"runSettingsApply");coBackButton=ndMakeAction(coFooter,"runSettingsCancel");
            coEditButton.addEventListener(MouseEvent.CLICK,coEditClick,false,0,true);coClearButton.addEventListener(MouseEvent.CLICK,coClearClick,false,0,true);coApplyButton.addEventListener(MouseEvent.CLICK,coApplyClick,false,0,true);coBackButton.addEventListener(MouseEvent.CLICK,coBackClick,false,0,true);
        }
        private function coDraw():void
        {
            coEnsure();if(coPanel==null) return;
            coEntry.visible=wpOpen && !wpDetails && !rsActive && !coActive;
            coPanel.visible=coCurrent();if(!coPanel.visible) return;
            for(var i:int=0;i<wpRows.length;i++) wpRows[i].visible=false;
            for(i=0;i<wmDetailButtons.length;i++) wmDetailButtons[i].visible=false;
            wmTabs.visible=wmActions.visible=wmSummary.visible=wpInfo.visible=wpFooter.visible=false;
            var offset:Number=0;
            for(i=0;i<4;i++)
            {
                var row:MovieClip=coRows[i] as MovieClip;row.visible=coDraft!=null;
                if(!row.visible) continue;
                var value:String=coDraft[coFields[i]];if(value.length>120) value=value.substr(0,120)+"...";
                wpSetText(row,wmEscape(wpText(coLabels[i])+": "+(value!=""?value:wpText("plannerMetadataUnassigned"))),i==coIndex,false,420,18,-1,84);
                row.y=offset;offset+=row["mcBackground"].height+6;
            }
            wpSetText(coHelp,wpText("plannerMetadataTitle")+"<br><br>"+wpText(coMessage),false,true,420,18,-1,240);coHelp.y=offset;
            coFooter.y=offset+coHelp["mcBackground"].height+6;
            var enabled:Boolean=coDraft!=null && coPending==null && coRead>0;
            coEditButton.visible=coClearButton.visible=enabled;coApplyButton.visible=enabled && coDirty;coBackButton.visible=true;
            ndSetAction(coEditButton,"plannerMetadataEdit");ndSetAction(coClearButton,coIndex<2?"plannerMetadataUnassign":"plannerMetadataClear");ndSetAction(coApplyButton,"runSettingsApply");ndSetAction(coBackButton,"runSettingsCancel");
            if(coConfirmHint!=null) coConfirmHint.visible=false;
            ndLayoutActions([coEditButton,coClearButton,coApplyButton,coBackButton],coFooter);
        }
        private function coEntryClick(event:Event):void {event.stopImmediatePropagation();OpenTravelerCheckpointOverview();}
        private function coEditClick(event:Event):void {event.stopImmediatePropagation();coQueue("text");}
        private function coClearClick(event:Event):void {event.stopImmediatePropagation();coClear();}
        private function coApplyClick(event:Event):void {event.stopImmediatePropagation();coQueue("apply");}
        private function coBackClick(event:Event):void {event.stopImmediatePropagation();coClose();}
        private function coRowClick(event:MouseEvent):void
        {event.stopImmediatePropagation();var index:int=coRows.indexOf(event.currentTarget);if(index>=0 && coCurrent() && coPending==null){coIndex=index;wjRenderWanted=true;}}
        private function coHandleInput(event:InputEvent):Boolean
        {
            if(!coCurrent() || event.handled || wmNativeReservedInput(event.details.code)) return false;
            var code:int=event.details.code;var down:Boolean=event.details.value==InputValue.KEY_DOWN;var up:Boolean=event.details.value==InputValue.KEY_UP;
            if(!down && !up) return false;
            var confirm:Boolean=code==KeyCode.ENTER || code==KeyCode.PAD_A_CROSS;var back:Boolean=code==KeyCode.ESCAPE || code==KeyCode.PAD_B_CIRCLE;
            var previous:Boolean=code==KeyCode.UP || code==KeyCode.PAD_DIGIT_UP;var next:Boolean=code==KeyCode.DOWN || code==KeyCode.PAD_DIGIT_DOWN;
            if(!confirm && !back && !previous && !next) return false;
            var key:String="$"+code;
            if(up) delete coHeld[key];
            else if(coHeld[key]!==true)
            {coHeld[key]=true;if(back) coClose();else if(coPending==null && coDraft!=null){if(confirm)coQueue("text");else coIndex=Math.max(0,Math.min(3,coIndex+(next?1:-1)));}wjRenderWanted=true;}
            event.handled=true;event.stopImmediatePropagation();return true;
        }
