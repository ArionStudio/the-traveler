        // PRIVATE: standard direction/confirm/back only inside the owned pane.
        private var cfZone:String = "rows";
        private var cfAction:String = "";
        private var cfStamp:Object = null;
        private var cfHeld:Object = {};
        private var cfFrame:MovieClip;
        private var cfSettingsConfirm:InputFeedbackButton;
        private var cfReceipts:int = 0;
        private function cfReceipt(stageName:String):void
        {
            if(cfReceipts>=16) return;
            cfReceipts++;
            trace("TRAVELER_CONTROLLER_FOCUS_UI|stage="+stageName+"|owner="+wjOwner+"|generation="+wjGeneration+"|zone="+cfZone+"|action="+cfAction);
        }

        private function cfReset(clearHeld:Boolean=false):void
        {
            cfZone="rows";cfAction="";cfStamp=null;
            if(clearHeld) {cfHeld={};cfReceipts=0;}
            if(cfFrame!=null) cfFrame.visible=false;
            if(cfSettingsConfirm!=null) cfSettingsConfirm.visible=false;
            if(wpConfirmHint!=null)
            {
                wpConfirmHint.clickable=wpConfirmHint.mouseEnabled=wpConfirmHint.mouseChildren=wpMouseReady;
                wpConfirmHint.label=wpText("details");
                wpConfirmHint.visible=!wpDetails && wpData.length>0;
            }
        }
        private function cfInvalidate():void
        {
            cfReset(false);cfZone="stale";cfReceipt("stale");
        }
        private function cfStandardCode(code:int):Boolean
        {
            return code==KeyCode.ENTER || code==KeyCode.PAD_A_CROSS || code==KeyCode.ESCAPE || code==KeyCode.PAD_B_CIRCLE ||
                code==KeyCode.UP || code==KeyCode.PAD_DIGIT_UP || code==KeyCode.DOWN || code==KeyCode.PAD_DIGIT_DOWN ||
                code==KeyCode.LEFT || code==KeyCode.PAD_DIGIT_LEFT || code==KeyCode.RIGHT || code==KeyCode.PAD_DIGIT_RIGHT;
        }
        private function cfMouseReset(event:MouseEvent):void
        {
            cfReset(false);wjRenderWanted=true;
        }
        private function cfCapture():Object
        {
            if(!wjUsable()) return null;
            var view:Object=wmAdapter.getView();
            var row:Object=wpData.length>0 && wpIndex>=0 && wpIndex<wpData.length ? wpData[wpIndex] : null;
            return {owner:wjOwner,generation:wjGeneration,bindingEpoch:view.bindingEpoch,knownRequest:view.known.requestId,knownContext:view.known.context,knownFresh:view.known.fresh,
                selectedFresh:view.selectedFresh,epoch:view.runtimeEpoch,revision:view.revision,tab:wmTab,index:wpIndex,questId:row!=null?row.questId:"",id:row!=null?row.id:"",details:wpDetails,
                settings:rsActive,settingsSerial:rsSerial,settingsRead:rsReadRequest,settingsLoad:rsLoad,settingsRevision:rsRevision,settingsModule:rsModule,settingsIndex:rsIndex};
        }
        private function cfCurrent(stamp:Object):Boolean
        {
            if(stamp==null || !wjUsable()) return false;
            var current:Object=cfCapture();
            if(current==null) return false;
            var keys:Array=["owner","generation","bindingEpoch","knownRequest","knownContext","knownFresh","selectedFresh","epoch","revision","tab","index","questId","id","details",
                "settings","settingsSerial","settingsRead","settingsLoad","settingsRevision","settingsModule","settingsIndex"];
            for(var i:int=0;i<keys.length;i++) if(current[keys[i]]!==stamp[keys[i]]) return false;
            return true;
        }
        private function cfActions():Array
        {
            var all:Array=[];
            if(!wjUsable() || wmMove!=null || wmDiscardConfirm) return all;
            if(rsActive)
            {
                if(!rsCurrent() || rsPending!=null) return all;
                all=[{key:"settingsApply",button:rsApplyButton,label:rsReadRequest>0?"runSettingsApply":"runSettingsEdit"},
                    {key:"settingsBack",button:rsBackButton,label:rsModule<0?"runSettingsCancel":"list"}];
            }
            else
            {
                if(!wpDetails)
                    all=[{key:"known",button:wmKnownButton,label:"manualKnown"},{key:"selected",button:wmSelectedButton,label:"manualSelected"},{key:"settings",button:rsEntry,label:"runSettingsTitle"}];
                var view:Object=wmAdapter.getView();
                all=all.concat([{key:"member",button:wmMemberButton,label:wmTab=="known"?"manualAdd":"manualRemove"},
                    {key:"begin",button:wmBeginButton,label:view.initialized===true?"manualMove":(view.selectedCount>0?"manualDiscard":"manualNewList")},
                    {key:"up",button:wmUpButton,label:"manualMoveUp"},{key:"down",button:wmDownButton,label:"manualMoveDown"},
                    {key:"next",button:ndNextButton,label:"destinationNext"},{key:"follow",button:ndFollowButton,label:"destinationFollow"}]);
            }
            var visible:Array=[];
            for(var i:int=0;i<all.length;i++)
            {
                var button:MovieClip=all[i].button as MovieClip;
                if(button!=null && button.visible && button["enabled"]!==false) visible.push(all[i]);
            }
            return visible;
        }
        private function cfSelectedAction():Object
        {
            var actions:Array=cfActions();
            for(var i:int=0;i<actions.length;i++) if(actions[i].key===cfAction) return actions[i];
            return null;
        }
        private function cfEnterActions():void
        {
            var actions:Array=cfActions();
            if(actions.length==0) return;
            var stamp:Object=cfCapture();
            if(stamp==null) return;
            cfStamp=stamp;cfAction=actions[0].key;cfZone="actions";cfReceipt("focus_enter");
            wpDrawPreservingScroll();
        }
        private function cfNavigateActions(direction:int):void
        {
            var actions:Array=cfActions();
            if(actions.length==0) {cfInvalidate();return;}
            var index:int=-1;
            for(var i:int=0;i<actions.length;i++) if(actions[i].key===cfAction) index=i;
            if(index<0) {cfInvalidate();return;}
            index=(index+actions.length+direction)%actions.length;
            cfAction=actions[index].key;cfReceipt("focus_move");wpDrawPreservingScroll();
        }
        private function cfActivate():void
        {
            var stamp:Object=cfStamp;
            var action:Object=cfSelectedAction();
            if(!cfCurrent(stamp) || action==null) {cfReset(false);return;}
            var key:String=action.key;
            cfReceipt("activate");
            // Retire our focus before any existing action can dispatch/reenter.
            cfReset(false);wjRenderWanted=true;
            if(key=="known") wmSwitch("known");
            else if(key=="selected") wmSwitch("selected");
            else if(key=="settings") OpenTravelerRunPreferences();
            else if(key=="member") wmQueue(wmTab=="known"?"add":"remove");
            else if(key=="begin")
            {
                if(wmAdapter.getView().initialized===true) wmStartMove();
                else wmQueue("begin");
            }
            else if(key=="up") wmQueue("up");
            else if(key=="down") wmQueue("down");
            else if(key=="next") RequestTravelerNextDestination();
            else if(key=="follow") RequestTravelerObjectiveFollow();
            else if(key=="settingsApply")
            {
                if(rsReadRequest==0 && rsDraft!=null && rsPending==null) OpenTravelerRunPreferences();
                else ApplyTravelerRunPreferences();
            }
            else if(key=="settingsBack") rsBack();
        }
        private function cfHandleInput(event:InputEvent):Boolean
        {
            if(!wjUsable() || event.handled) return false;
            var d:InputDetails=event.details;
            if(wmNativeReservedInput(d.code)) return false;
            var down:Boolean=d.value==InputValue.KEY_DOWN;
            var up:Boolean=d.value==InputValue.KEY_UP;
            var confirm:Boolean=d.code==KeyCode.ENTER || d.code==KeyCode.PAD_A_CROSS;
            var back:Boolean=d.code==KeyCode.ESCAPE || d.code==KeyCode.PAD_B_CIRCLE;
            var left:Boolean=d.code==KeyCode.LEFT || d.code==KeyCode.PAD_DIGIT_LEFT;
            var right:Boolean=d.code==KeyCode.RIGHT || d.code==KeyCode.PAD_DIGIT_RIGHT;
            var previous:Boolean=d.code==KeyCode.UP || d.code==KeyCode.PAD_DIGIT_UP;
            var next:Boolean=d.code==KeyCode.DOWN || d.code==KeyCode.PAD_DIGIT_DOWN;
            if((!down && !up) || (!confirm && !back && !left && !right && !previous && !next)) return false;
            var held:String="$"+d.code;
            if(cfHeld[held]===true)
            {
                if(up) delete cfHeld[held];
                event.handled=true;event.stopImmediatePropagation();return true;
            }
            if(cfZone=="stale")
            {
                if(down) cfHeld[held]=true;
                cfReset(false);wjRenderWanted=true;
                event.handled=true;event.stopImmediatePropagation();return true;
            }
            // A settings Back press may close the module on KEY_DOWN. Its
            // matching release still belongs to that module, not map Back.
            if(up && rsHeld[held]===true)
            {delete rsHeld[held];event.handled=true;event.stopImmediatePropagation();return true;}
            // Existing staged move owns its direction/confirm/back behavior.
            if(wmMove!=null) return false;
            var before:Object=cfCapture();
            var priorStamp:Object=cfStamp;
            var priorZone:String=cfZone;
            ndHandleInput(event);
            if(!cfCurrent(before) || cfStamp!==priorStamp || cfZone!==priorZone)
            {event.handled=true;event.stopImmediatePropagation();return true;}
            if(wmDiscardConfirm)
            {
                if(!confirm) return false;
                if(down) {cfHeld[held]=true;wmQueue("begin");}
            }
            else if(cfZone=="actions")
            {
                if(!cfCurrent(cfStamp)) {if(down)cfHeld[held]=true;cfReset(false);wjRenderWanted=true;}
                else if(down)
                {
                    cfHeld[held]=true;
                    if(confirm) cfActivate();
                    else if(back || left) {cfReset(false);wpDrawPreservingScroll();}
                    else cfNavigateActions(previous?-1:1);
                }
            }
            else
            {
                var enter:Boolean=(left || right) && !rsActive;
                if(rsActive && rsDraft!=null && rsPending==null)
                {
                    var count:int=rsModule<0?3:rsModules[rsModule].length;
                    enter=rsModule<0 && (left || right) || next && rsIndex==count-1 || previous && rsIndex==0;
                }
                if(!enter) return false;
                if(down) {cfHeld[held]=true;cfEnterActions();}
            }
            event.handled=true;event.stopImmediatePropagation();return true;
        }
        private function cfAdjustHints():void
        {
            if(wmDiscardConfirm)
            {
                wpConfirmHint.visible=true;wpConfirmHint.label=wpText("manualDiscard");
                wpConfirmHint.clickable=wpConfirmHint.mouseEnabled=wpConfirmHint.mouseChildren=false;
                return;
            }
            if(cfZone!="actions" || rsActive || !cfCurrent(cfStamp)) return;
            var action:Object=cfSelectedAction();
            if(action==null) return;
            wpConfirmHint.visible=true;wpConfirmHint.label=wpText(action.label);
            // This is feedback for controller A, not a second mouse action.
            wpConfirmHint.clickable=wpConfirmHint.mouseEnabled=wpConfirmHint.mouseChildren=false;
            wpBackHint.label=wpText("list");wpSelectHint.visible=true;wpSelectHint.label=wpText("select");
        }
        private function cfDraw():void
        {
            if(!wpPanel || !wpOpen) {cfReset(false);return;}
            var hints:Array=[wmKnownButton,wmSelectedButton,wmMemberButton,wmBeginButton,wmUpButton,wmDownButton];
            for(var h:int=0;h<hints.length;h++) wmHideShortcut(hints[h] as InputFeedbackButton);
            if(cfZone!="actions") {if(cfFrame!=null)cfFrame.visible=false;return;}
            if(!cfCurrent(cfStamp)) {cfInvalidate();return;}
            var action:Object=cfSelectedAction();
            if(action==null) {cfInvalidate();return;}
            if(cfFrame==null)
            {
                cfReceipt("frame_before");
                cfFrame=wpMakeRow();wpPanel.addChild(cfFrame);cfFrame.validateNow();
                cfReceipt("frame_after");
                cfFrame.mouseEnabled=cfFrame.mouseChildren=false;
                wpPanel.addEventListener(MouseEvent.MOUSE_DOWN,cfMouseReset,true,3,true);
            }
            var button:MovieClip=action.button as MovieClip;
            var box:Rectangle=button.getBounds(wpPanel);
            if(box.width<=0 || box.height<=0 || box.width>600 || box.height>180) {cfInvalidate();return;}
            cfFrame.x=box.x;cfFrame.y=box.y;
            cfFrame["tfObjective"].visible=false;cfFrame["mcBackground"].visible=false;
            cfFrame["mcPinIcon"].visible=cfFrame["mcTrackIndicator"].visible=false;
            cfFrame.selected=true;
            cfFrame["mcSelection"].x=-4;cfFrame["mcSelection"].y=-4;
            cfFrame["mcSelection"].width=box.width+8;cfFrame["mcSelection"].height=box.height+8;
            cfFrame.visible=true;
            if(!rsActive)
            {
                if(!wpDetails)for(var i:int=0;i<wpRows.length;i++) (wpRows[i] as MovieClip).selected=false;
            }
            else
            {
                for(var j:int=0;j<rsRows.length;j++) (rsRows[j] as MovieClip).selected=false;
                if(cfSettingsConfirm==null) cfSettingsConfirm=wpMakeHint(rsFooter,NavigationCode.GAMEPAD_A,KeyCode.ENTER,wpText(action.label));
                cfSettingsConfirm.visible=true;cfSettingsConfirm.label=wpText(action.label);
                ndLayoutActions([rsApplyButton,rsBackButton,cfSettingsConfirm],rsFooter);
            }
        }
