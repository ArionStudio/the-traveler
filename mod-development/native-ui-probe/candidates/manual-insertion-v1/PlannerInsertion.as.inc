        private var piPreview:Object=null;
        private var piButton:MovieClip;
        private var piSerial:int=0;
        private function piCancel():void {piSerial++;piPreview=null;}
        private function piCurrent(p:Object):Boolean
        {
            if(p==null || !wjUsable() || rsActive || coActive || wmTab!="known" || wpDetails || wmMove!=null || wmPendingCommand!=null)return false;
            var suggestion:Object=wmAdapter.insertionSuggestion(p.questId,p.id);
            return suggestion!=null && suggestion.owner===p.owner && suggestion.generation===p.generation && suggestion.bindingEpoch===p.bindingEpoch &&
                suggestion.runtimeEpoch===p.runtimeEpoch && suggestion.revision===p.revision && suggestion.catalogueRequestId===p.catalogueRequestId &&
                suggestion.catalogueContext===p.catalogueContext && p.target>=0 && p.target<=suggestion.maxTarget;
        }
        private function piOffer():Object
        {
            if(wmTab!="known" || wpDetails || wmQueued!=null || wmPendingCommand!=null || wpIndex<0 || wpIndex>=wpData.length)return null;
            var row:Object=wpData[wpIndex];return wmAdapter.insertionSuggestion(row.questId,row.id);
        }
        private function piStart():Boolean
        {
            if(piPreview!=null || wmMove!=null)return false;
            var before:int=piSerial;var p:Object=piOffer();
            if(p==null || !piCurrent(p) || piSerial!==before || piPreview!=null || wmQueued!=null)return false;
            piSerial++;piPreview=p;var reserved:int=piSerial;
            wjCancelDetail();var current:Boolean=piCurrent(p);
            if(piSerial!==reserved || piPreview!==p || wmQueued!=null)return false;
            if(!current){piCancel();return false;}
            wjDetailWanted=wjWantFocus=false;wjRenderWanted=true;return true;
        }
        private function piTarget(delta:int):void
        {
            var p:Object=piPreview;var before:int=piSerial;var valid:Boolean=piCurrent(p);
            if(piPreview!==p || piSerial!==before)return;
            if(!valid){piCancel();wjRenderWanted=true;return;}
            p.target=Math.max(0,Math.min(p.maxTarget,p.target+delta));wjRenderWanted=true;
        }
        private function piCommit():Boolean
        {
            var p:Object=piPreview;var before:int=piSerial;var valid:Boolean=piCurrent(p);
            if(!valid || piPreview!==p || piSerial!==before || wmQueued!=null)return false;
            wmQueued={action:"insert",questId:p.questId,id:p.id,target:p.target,insertionFence:p,insertionSerial:piSerial+1};
            piSerial++;piPreview=null;wjRenderWanted=true;return true;
        }
        private function piHandleInput(event:InputEvent):Boolean
        {
            if(piPreview==null)return false;
            var d:InputDetails=event.details;var down:Boolean=d.value==InputValue.KEY_DOWN;var up:Boolean=d.value==InputValue.KEY_UP;
            if(d.code==KeyCode.UP || d.code==KeyCode.PAD_DIGIT_UP){if(down)piTarget(-1);}
            else if(d.code==KeyCode.DOWN || d.code==KeyCode.PAD_DIGIT_DOWN){if(down)piTarget(1);}
            else if(d.code==KeyCode.ENTER || d.code==KeyCode.PAD_A_CROSS){if(down)piCommit();}
            else if(d.code==KeyCode.ESCAPE || d.code==KeyCode.PAD_B_CIRCLE){if(up){piCancel();wjRenderWanted=true;}}
            else return false;
            event.handled=true;event.stopImmediatePropagation();return true;
        }
        private function piInfo(info:String):String
        {
            var p:Object=piPreview;if(p==null)return info;
            if(!piCurrent(p)){piCancel();return info;}
            var rows:Array=wmAdapter.getView().selected;
            var before:String=p.target>0 ? String(rows[p.target-1].title) : "";
            var after:String=p.target<rows.length ? String(rows[p.target].title) : "";
            var text:String=wmEscape(wpText("insertionPosition").split("{0}").join(String(p.target+1)).split("{1}").join(String(rows.length+1)));
            if(before!="")text+="<br>"+wmEscape(before);
            if(after!="")text+="<br>↓ "+wmEscape(after);
            if(p.target===p.recommendedTarget)text+="<br><br>"+wmEscape(wpText(p.reason=="after_same_quest" ? "insertionSameQuest":"insertionEnd"));
            else text+="<br><br>"+wmEscape(wpText("manualOrderUnverified"));
            return text+="<br>"+wmEscape(wpText("insertionUnknown"));
        }
        private function piDraw():void
        {
            if(!wpOpen || wpDetails){if(piButton!=null)piButton.visible=false;return;}
            if(piButton==null){piButton=ndMakeAction(wmActions,"insertionOffer");piButton.addEventListener(MouseEvent.CLICK,piClick,false,0,true);}
            piButton.visible=piPreview==null && piOffer()!=null;
            if(piPreview!=null)
            {
                if(!piCurrent(piPreview)){piCancel();return;}
                wmKnownButton.visible=wmSelectedButton.visible=false;
                ndNextButton.visible=ndFollowButton.visible=dfManualButton.visible=dfLevelButton.visible=dfRestoreButton.visible=dfRefreshButton.visible=rcRefreshButton.visible=rcExpandButton.visible=false;
                wmMemberButton.visible=wmBeginButton.visible=true;
                wmMemberButton.label=wpText("insertionAccept");wmBeginButton.label=wpText("insertionCancel");
                wmUpButton.visible=piPreview.target>0;wmDownButton.visible=piPreview.target<piPreview.maxTarget;
                wmHideShortcut(wmMemberButton);wmHideShortcut(wmBeginButton);wmHideShortcut(wmUpButton);wmHideShortcut(wmDownButton);
                for(var i:int=0;i<wmDetailButtons.length;i++)wmDetailButtons[i].visible=false;
                wmLayout([wmMemberButton,wmBeginButton,wmUpButton,wmDownButton],wmActions);wmActions.visible=true;
            }
            else
            {
                ndLayoutActions([wmMemberButton,wmBeginButton,wmUpButton,wmDownButton,ndNextButton,ndFollowButton,dfManualButton,dfLevelButton,dfRestoreButton,dfRefreshButton,rcRefreshButton,rcExpandButton,piButton],wmActions);
                wmActions.visible=wmActions.visible || piButton.visible;
            }
        }

        private function piClick(event:Event):void {event.stopImmediatePropagation();piStart();}
