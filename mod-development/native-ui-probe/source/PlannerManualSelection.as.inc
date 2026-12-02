        // Candidate native membership controls; no route/dependency certification.
        private var wmAdapter:TravelerManualSelection = new TravelerManualSelection();
        private var wmTab:String = "known";
        private var wmQueued:Object = null;
        private var wmReadWanted:Boolean = false;
        private var wmStarted:int = -1;
        private var wmPendingCommand:Object = null;
        private var wmDiscardConfirm:Boolean = false;
        private var wmBeginHeld:Boolean = false;
        private var wmKnownIndex:int = 0;
        private var wmKnownQuest:String = "";
        private var wmKnownId:String = "";
        private var wmSelectedIndex:int = 0;
        private var wmSelectedQuest:String = "";
        private var wmSelectedId:String = "";
        private var wmTabs:MovieClip;
        private var wmActions:MovieClip;
        private var wmSummary:MovieClip;
        private var wmKnownButton:InputFeedbackButton;
        private var wmSelectedButton:InputFeedbackButton;
        private var wmMemberButton:InputFeedbackButton;
        private var wmBeginButton:InputFeedbackButton;
        private var wmUpButton:InputFeedbackButton;
        private var wmDownButton:InputFeedbackButton;
        private var wmReceiptCount:int = 0;
        private var wmCatalogueIndex:Object = {};
        private var wmHintDevice:String = "";
        private var wmMove:Object = null;
        private var wmDragStage:Object = null;
        private var wmSuppressClick:Boolean = false;
        private var wmMoveHeld:Boolean = false;
        private var wmConfirmHeld:Boolean = false;
        private var wmDetailButtons:Array = [];

        private function wmReceipt(stageName:String,reason:String):void
        {
            if(wmReceiptCount>=16) return;
            wmReceiptCount++;
            var view:Object = wmAdapter.getView();
            trace("TRAVELER_MANUAL_UI|stage="+wjDiagnosticCode(stageName)+"|request="+view.requestId+"|owner="+wjDiagnosticCode(wjOwner)+"|generation="+wjGeneration+"|reason="+wjDiagnosticCode(reason)+"|tab="+wmTab+"|dependencies=unknown|navigation=false");
        }

        private function wmBind(sourceOwner:Object,bindingGeneration:Object):void
        {
            wmCancelMove(false);
            var opened:Object = wmAdapter.open(sourceOwner,bindingGeneration);
            if(opened.applied!==true) return;
            wmQueued = {action:"describe"};
            wmCatalogueIndex = {};
            wmReadWanted = wmDiscardConfirm = wmBeginHeld = false;
            wmMoveHeld=wmConfirmHeld=false;
            wmStarted = -1;
            wmPendingCommand = null;
            wmReceiptCount = 0;
            wmReceipt("bound","metadata_required");
        }

        private function wmClose():void
        {
            wmCancelMove(false);
            var cancelled:Object = wmAdapter.close();
            wmQueued = null;
            wmReadWanted = wmDiscardConfirm = wmBeginHeld = false;
            wmMoveHeld=wmConfirmHeld=false;
            wmPendingCommand = null;
            wmStarted = -1;
            wmCatalogueIndex = {};
            if(cancelled.event != null)
                dispatchEvent(new GameEvent(GameEvent.CALL,cancelled.event,cancelled.args));
        }

        private function wmCatalogueStart(nonce:int):Boolean
        {
            var result:Object=wmAdapter.beginCatalogue(nonce);
            if(result.applied===true) { wmCancelMove(false);wmCatalogueIndex={}; }
            return result.applied===true;
        }
        private function wmCatalogueReceive(envelope:Object):void
        {
            var result:Object=wmAdapter.acceptCatalogue(envelope);
            if(result.applied!==true) return;
            var index:Object={};
            var view:Object=wmAdapter.getView().known;
            for(var offset:int=0;offset<view.count;offset+=16)
            {
                var page:Object=wmAdapter.getKnownPage(offset,16);
                for(var i:int=0;i<page.rows.length;i++)
                {
                    var row:Object=page.rows[i];
                    if(index["$"+row.questId]==null) index["$"+row.questId]={};
                    index["$"+row.questId]["$"+row.id]=row;
                }
            }
            wmCatalogueIndex=index;
        }

        // A binding callback only queues redraw/reads; it never creates native
        // controls or writes a response from inside a Flash storage publication.
        private function wmReceive(envelope:Object):void
        {
            if(!wjUsable()) return;
            var result:Object = wmAdapter.accept(envelope);
            if(result.reason=="foreign_response" || result.reason=="no_pending_request" || result.reason=="superseded_response") return;
            wmCancelMove(false);
            wmReceipt(result.applied===true ? "accepted" : "rejected",result.applied===true ? "native_selection" : String(result.reason));
            wmStarted = -1;
            wmPendingCommand = null;
            wmDiscardConfirm = false;
            if(result.applied===true)
            {
                var view:Object = wmAdapter.getView();
                if(view.phase=="metadata" && view.initialized===true) wmReadWanted = true;
            }
            wjRenderWanted = true;
        }

        // One primitive call from this frame replaces all automatic mutation or
        // retry logic. A timeout consumes its request permanently.
        private function wmFrame(now:int):Boolean
        {
            if(!wjUsable()) return false;
            if(wmMove!=null && !wmMoveCurrent()) wmCancelMove(false);
            if(wmStarted>=0 && now-wmStarted>=3000 && wmPendingCommand!=null)
            {
                var expired:Object=wmPendingCommand;
                wmAdapter.failRequest(expired.requestId,expired.context);
                wmPendingCommand = null;
                wmQueued = null;
                wmStarted = -1;
                wmReadWanted = false;
                wjRenderWanted = true;
                wmReceipt("timeout","outcome_unknown");
                dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerCancelManualSelectionRequest",[expired.requestId,expired.context]));
                return true;
            }
            if(wmPendingCommand!=null) return false;
            if(wmQueued==null && wmReadWanted) { wmCancelMove(false);wmQueued={action:"read"};wmReadWanted=false; }
            if(wmQueued==null || wjPendingSeed!="" || wjOwner=="") return false;
            var queued:Object = wmQueued;
            wmQueued = null;
            if(queued.moveFence!=null && !wmFenceCurrent(queued.moveFence))
            { wmReceipt("move_cancelled","selection_changed");wjRenderWanted=true;return false; }
            var nonce:int = wjNextNonce();
            if(nonce==0) return false;
            var command:Object;
            if(queued.action=="describe") command=wmAdapter.describe(nonce);
            else if(queued.action=="read") command=wmAdapter.read(nonce);
            else if(queued.action=="begin") command=wmAdapter.beginEmpty(nonce,queued.discard);
            else if(queued.action=="add") command=wmAdapter.add(nonce,queued.questId,queued.id);
            else if(queued.action=="remove") command=wmAdapter.remove(nonce,queued.questId,queued.id);
            else command=wmAdapter.move(nonce,queued.questId,queued.id,queued.target);
            if(command.applied!==true) { wmReceipt("command_rejected",String(command.reason));wjRenderWanted=true;return false; }
            wmReceiptCount=0;
            wmPendingCommand=command;
            wmStarted=now;
            wjCancelDetail();
            wjDetailWanted=wjWantFocus=false;
            wmReceipt("dispatch",String(queued.action));
            dispatchEvent(new GameEvent(GameEvent.CALL,command.event,command.args));
            wjRenderWanted=true;
            return true;
        }

        private function wmQueue(action:String):void
        {
            if(!wjUsable() || wpDetails || wmMove!=null || wmQueued!=null || wmPendingCommand!=null) return;
            var view:Object=wmAdapter.getView();
            if(action=="begin")
            {
                if(wmTab!="selected") return;
                if(view.metadataFresh!==true || view.initialized===true) return;
                if(view.selectedCount>0 && !wmDiscardConfirm)
                {
                    wmDiscardConfirm=true;
                    wjCancelDetail();wjDetailWanted=wjWantFocus=false;
                    wpDrawPreservingScroll();
                    return;
                }
                wmQueued={action:"begin",discard:wmDiscardConfirm};
                wmDiscardConfirm=false;
            }
            else
            {
                if(wpData.length==0) return;
                var item:Object=wpData[wpIndex];
                if(action=="add" && (wmTab!="known" || !wmCanAdd(view,item))) return;
                if(action!="add" && wmTab!="selected") return;
                var target:int=wpIndex;
                if(action=="up") target--;
                if(action=="down") target++;
                wmQueued={action:action=="up" || action=="down" ? "move" : action,questId:item.questId,id:item.id,target:target};
            }
            wmReceipt("queued",action);
        }

        private function wmSwitch(tab:String):void
        {
            if(!wjUsable() || wpDetails || (tab!="known" && tab!="selected") || tab==wmTab) return;
            wmCancelMove(false);
            if(wmTab=="known") wmKnownIndex=wpIndex; else wmSelectedIndex=wpIndex;
            wjCancelDetail();wjDetailWanted=wjWantFocus=false;
            wmDiscardConfirm=false;
            wmTab=tab;
            wmReceipt("tab",tab);
            wmPublishRows();
        }

        private function wmPublishRows():void
        {
            if(wmTab=="selected")
            {
                var view:Object=wmAdapter.getView();
                wpData=[];
                wpHasSnapshot=view.selectedFresh===true;
                if(wpHasSnapshot)
                    for(var i:int=0;i<view.selected.length;i++)
                    {
                        var row:Object=view.selected[i];
                        var nativeRow:Object=wmKnownPair(row.questId,row.id);
                        wpData.push({questId:row.questId,id:row.id,title:row.title!="" ? row.title : wpText("manualUnresolved"),questTitle:row.questTitle,state:row.state,questState:row.questState,completed:row.completed,available:row.nativeAvailable,resolved:row.resolved,proseFresh:row.proseFresh,hasPin:row.resolved && row.proseFresh && nativeRow!=null && nativeRow.hasPin===true});
                    }
                wpIndex=wmSelectedIndex;
                for(var j:int=0;j<wpData.length;j++)
                    if(wpData[j].questId===wmSelectedQuest && wpData[j].id===wmSelectedId) { wpIndex=j;break; }
            }
            else
            {
                var known:Object=wjBrowser.getView();
                wpData=[];wpHasSnapshot=known.fresh===true;
                if(wpHasSnapshot)
                    for(var offset:int=0;offset<known.count;offset+=16)
                        wpData=wpData.concat(wjBrowser.getPage(offset,16).rows);
                wpIndex=wmKnownIndex;
                for(var k:int=0;k<wpData.length;k++)
                    if(wpData[k].questId===wmKnownQuest && wpData[k].id===wmKnownId) { wpIndex=k;break; }
            }
            if(wpIndex<0) wpIndex=0;
            if(wpIndex>=wpData.length) wpIndex=wpData.length>0 ? wpData.length-1 : 0;
            if(!wpHasSnapshot || wpData.length==0) wpQuest={questName:"",description:"",objectives:[]};
            if(wpPanel) wpDrawPreservingScroll();
        }

        private function wmKnownPair(questId:String,id:String):Object
        {
            var view:Object=wjBrowser.getView();
            if(view.fresh!==true || wmAdapter.getView().known.fresh!==true) return null;
            var quest:Object=wmCatalogueIndex["$"+questId];
            return quest!=null && quest["$"+id]!=null ? quest["$"+id] : null;
        }

        private function wmSelectAllowed(item:Object):Boolean
        {
            if(wmTab=="known") { wmKnownIndex=wpIndex;wmKnownQuest=item.questId;wmKnownId=item.id;return true; }
            wmSelectedIndex=wpIndex;
            wmSelectedQuest=item.questId;wmSelectedId=item.id;
            return wmAdapter.getView().selectedFresh===true && item.resolved===true && item.proseFresh===true && wmKnownPair(item.questId,item.id)!=null;
        }
        private function wmCanAdd(view:Object,item:Object):Boolean
        {
            if(view.selectedFresh!==true || view.known.fresh!==true || view.selectedCount>=64 || item==null || (item.available!==true && item.completed!==true)) return false;
            for(var i:int=0;i<view.selected.length;i++)
                if(view.selected[i].questId===item.questId && view.selected[i].id===item.id) return false;
            return true;
        }
        private function wmFocusAllowed():Boolean
        {
            if(wmMove!=null) return false;
            if(wmTab=="known") return true;
            if(wpData.length==0 || wmDiscardConfirm || wmPendingCommand!=null) return false;
            var item:Object=wpData[wpIndex];
            return wmSelectAllowed(item) && item.available===true && item.hasPin===true;
        }

        // A move is only a proposal until explicit release/Confirm. Capture the
        // exact native pair and CAS version, never an ordinal from a newer read.
        private function wmFenceCurrent(fence:Object):Boolean
        {
            if(fence==null || !wjUsable() || wpDetails || wmTab!="selected") return false;
            var view:Object=wmAdapter.getView();
            if(view.selectedFresh!==true || view.initialized!==true || view.owner!==fence.owner || view.bindingGeneration!==fence.generation || view.runtimeEpoch!==fence.epoch || view.revision!==fence.revision) return false;
            var index:int=int(fence.origin);
            return index>=0 && index<view.selected.length && view.selected[index].questId===fence.questId && view.selected[index].id===fence.id;
        }

        private function wmMoveCurrent():Boolean
        {
            return wmMove!=null && wmQueued==null && wmPendingCommand==null && wmFenceCurrent(wmMove);
        }

        private function wmStartMove(pointer:Boolean=false,x:Number=0,y:Number=0):Boolean
        {
            if(!wjUsable() || wpDetails || wmTab!="selected" || wmDiscardConfirm || wmQueued!=null || wmPendingCommand!=null || wmMove!=null || wpData.length<2) return false;
            var view:Object=wmAdapter.getView();
            if(view.selectedFresh!==true || view.initialized!==true || wpIndex<0 || wpIndex>=view.selected.length) return false;
            var item:Object=view.selected[wpIndex];
            wmMove={owner:view.owner,generation:view.bindingGeneration,epoch:view.runtimeEpoch,revision:view.revision,questId:item.questId,id:item.id,origin:wpIndex,target:wpIndex,pointer:pointer,dragging:false,x:x,y:y};
            wjCancelDetail();wjDetailWanted=wjWantFocus=false;
            if(pointer)
            {
                wmDragStage=stage;
                wmDragStage.addEventListener(MouseEvent.MOUSE_MOVE,wmDragMove,true,2,true);
                wmDragStage.addEventListener(MouseEvent.MOUSE_UP,wmDragEnd,true,2,true);
                wmDragStage.addEventListener(Event.MOUSE_LEAVE,wmDragLeave,false,2,true);
            }
            else { wmReceipt("move_started","explicit_selection");wpDrawPreservingScroll(); }
            return true;
        }

        private function wmCancelMove(restore:Boolean=true):void
        {
            var previous:Object=wmMove;
            if(previous!=null && previous.pointer===true && previous.dragging===true) wmSuppressClick=true;
            wmMove=null;
            if(wmDragStage!=null)
            {
                wmDragStage.removeEventListener(MouseEvent.MOUSE_MOVE,wmDragMove,true);
                wmDragStage.removeEventListener(MouseEvent.MOUSE_UP,wmDragEnd,true);
                wmDragStage.removeEventListener(Event.MOUSE_LEAVE,wmDragLeave);
                wmDragStage=null;
            }
            if(restore && previous!=null && wpData.length>0)
            {
                wpIndex=Math.min(int(previous.origin),wpData.length-1);
                wpDrawPreservingScroll();
            }
        }

        private function wmMoveTarget(target:int):void
        {
            if(!wmMoveCurrent()) { wmCancelMove(false);return; }
            wmMove.target=Math.max(0,Math.min(target,wpData.length-1));
            wpIndex=int(wmMove.target);
            wpFocusMessage="";
            wpDrawPreservingScroll();
        }

        private function wmCommitMove():void
        {
            if(!wmMoveCurrent()) { wmCancelMove(false);return; }
            var move:Object=wmMove;
            wmCancelMove(false);
            if(move.target!=move.origin)
            {
                wmQueued={action:"move",questId:move.questId,id:move.id,target:int(move.target),moveFence:move};
                wmSelectedQuest=move.questId;wmSelectedId=move.id;
                wmReceipt("queued","move");
            }
            else wpDrawPreservingScroll();
        }

        private function wmPointerIndex(event:MouseEvent):int
        {
            for(var i:int=0;i<wpRows.length;i++)
                if(wpRows[i].visible && wpRows[i].hitTestPoint(event.stageX,event.stageY,true))
                {
                    var index:int=int(wpIndex/4)*4+i;
                    if(index<wpData.length) return index;
                }
            return -1;
        }

        private function wmRowDown(event:MouseEvent):void
        {
            wmSuppressClick=false;
            if(!wjUsable() || wpDetails || wmMove!=null) return;
            var slot:int=wpRows.indexOf(event.currentTarget);
            var index:int=int(wpIndex/4)*4+slot;
            if(slot<0 || index>=wpData.length) return;
            wpIndex=index;
            wmStartMove(true,event.stageX,event.stageY);
            event.stopImmediatePropagation();
        }

        private function wmDragMove(event:MouseEvent):void
        {
            if(wmMove==null || wmMove.pointer!==true) return;
            if(!wmMoveCurrent() || !event.buttonDown) { wmSuppressClick=true;wmCancelMove(true);return; }
            var dx:Number=event.stageX-Number(wmMove.x);
            var dy:Number=event.stageY-Number(wmMove.y);
            if(wmMove.dragging!==true && dx*dx+dy*dy<36) return;
            wmMove.dragging=true;
            var index:int=wmPointerIndex(event);
            if(index>=0) wmMoveTarget(index);
            event.stopImmediatePropagation();
        }

        private function wmDragEnd(event:MouseEvent):void
        {
            if(wmMove==null || wmMove.pointer!==true) return;
            var dragged:Boolean=wmMove.dragging===true;
            var index:int=wmPointerIndex(event);
            if(dragged)
            {
                wmSuppressClick=true;
                if(index>=0 && wmMoveCurrent()) { wmMoveTarget(index);wmCommitMove(); }
                else wmCancelMove(true);
                event.stopImmediatePropagation();
            }
            else wmCancelMove(false);
        }

        private function wmDragLeave(event:Event):void
        {
            wmSuppressClick=true;
            wmCancelMove(true);
        }

        private function wmRowOverHandled():Boolean
        {
            return wmMove!=null;
        }

        private function wmRowClickHandled():Boolean
        {
            if(wmSuppressClick) { wmSuppressClick=false;return true; }
            return wmMove!=null;
        }

        private function wmRowWheel(event:MouseEvent):void
        {
            if(!wjUsable() || wpDetails || wmDiscardConfirm || wpData.length==0 || event.delta==0) return;
            event.stopImmediatePropagation();
            var target:int=wpIndex;
            if(event.delta>0) target-=4; else target+=4;
            target=Math.max(0,Math.min(target,wpData.length-1));
            if(wmMove!=null) wmMoveTarget(target);
            else {wpIndex=target;wpFocusMessage="";wpDrawPreservingScroll();}
        }

        private function wmDetailPointerDown(event:MouseEvent):void
        {
            wmSuppressClick=false;
            // Keep the native button's own press listener alive; only prevent
            // bubbling into the row's drag recognizer.
            event.stopPropagation();
        }

        private function wmRowDetailsClick(event:Event):void
        {
            event.stopImmediatePropagation();
            if(!wjUsable() || wpDetails || wmMove!=null || wmDiscardConfirm) return;
            var slot:int=wmDetailButtons.indexOf(event.currentTarget);
            var index:int=int(wpIndex/4)*4+slot;
            if(slot<0 || index>=wpData.length) return;
            wpIndex=index;
            if(!wmSelectAllowed(wpData[index])) { wpDrawPreservingScroll();return; }
            wpConfirm();
        }

        private function wmDetailsAvailable(index:int):Boolean
        {
            if(index<0 || index>=wpData.length || !wpHasSnapshot) return false;
            if(wmTab=="known") return true;
            var item:Object=wpData[index];
            return wmAdapter.getView().selectedFresh===true && item.resolved===true && item.proseFresh===true && wmKnownPair(item.questId,item.id)!=null;
        }

        private function wmFitDetails(detail:InputFeedbackButton,row:MovieClip):void
        {
            detail.updateDataFromStage();
            var width:Number=detail.getViewWidth();
            if(width>0)
            {
                var scale:Number=Math.min(0.75,40/width);
                detail.scaleX=detail.scaleY=scale;
            }
            detail.x=row["mcBackground"].x-44;
            detail.y=row["mcBackground"].height/2;
        }

        private function wmEnsureControls():void
        {
            if(wmTabs || !wpPanel) return;
            wmTabs=wpMakeRow();wpPanel.addChild(wmTabs);wmTabs.validateNow();
            wpSetText(wmTabs,"",false,true);wmTabs["tfObjective"].visible=false;
            wmKnownButton=wmHint(wmTabs,NavigationCode.DPAD_LEFT,KeyCode.LEFT,"manualKnown");
            wmSelectedButton=wmHint(wmTabs,NavigationCode.DPAD_RIGHT,KeyCode.RIGHT,"manualSelected");
            wmKnownButton.addEventListener(ButtonEvent.CLICK,wmKnownClick,false,0,true);
            wmSelectedButton.addEventListener(ButtonEvent.CLICK,wmSelectedClick,false,0,true);
            wmSummary=wpMakeRow();wpPanel.addChild(wmSummary);wmSummary.validateNow();
            wmSummary.mouseEnabled=false;
            wmActions=wpMakeRow();wpPanel.addChild(wmActions);wmActions.validateNow();
            wpSetText(wmActions,"",false,true);wmActions["tfObjective"].visible=false;
            wmMemberButton=wmHint(wmActions,NavigationCode.GAMEPAD_X,KeyCode.X,"manualAdd");
            wmBeginButton=wmHint(wmActions,NavigationCode.GAMEPAD_Y,KeyCode.Y,"manualNewList");
            wmUpButton=wmHint(wmActions,NavigationCode.GAMEPAD_L3,KeyCode.COMMA,"manualMoveUp");
            wmDownButton=wmHint(wmActions,NavigationCode.GAMEPAD_R3,KeyCode.PERIOD,"manualMoveDown");
            wmMemberButton.addEventListener(ButtonEvent.CLICK,wmMemberClick,false,0,true);
            wmBeginButton.addEventListener(ButtonEvent.CLICK,wmBeginClick,false,0,true);
            wmUpButton.addEventListener(ButtonEvent.CLICK,wmUpClick,false,0,true);
            wmDownButton.addEventListener(ButtonEvent.CLICK,wmDownClick,false,0,true);
            for(var i:int=0;i<wpRows.length;i++)
            {
                var row:MovieClip=wpRows[i] as MovieClip;
                row.mouseChildren=true;
                row["tfObjective"].mouseEnabled=false;
                row["tfObjective"].selectable=false;
                row.addEventListener(MouseEvent.MOUSE_DOWN,wmRowDown,false,2,true);
                row.addEventListener(MouseEvent.MOUSE_WHEEL,wmRowWheel,false,2,true);
                var detail:InputFeedbackButton=wmHint(row,NavigationCode.GAMEPAD_A,KeyCode.ENTER,"details");
                // Native Enter/A glyph and its clickable frame are the row's
                // separate details affordance. No custom icon asset is added.
                detail.label="";
                detail.addEventListener(MouseEvent.MOUSE_DOWN,wmDetailPointerDown,false,3,true);
                detail.addEventListener(ButtonEvent.CLICK,wmRowDetailsClick,false,3,true);
                wmDetailButtons.push(detail);
            }
        }
        private function wmHint(parent:MovieClip,pad:String,key:int,label:String):InputFeedbackButton
        {
            var hint:InputFeedbackButton=wpMakeHint(parent,pad,key,wpText(label));
            hint.clickable=hint.mouseEnabled=hint.mouseChildren=true;
            parent.mouseEnabled=parent.mouseChildren=true;
            return hint;
        }
        private function wmKnownClick(event:Event):void { event.stopImmediatePropagation();wmSwitch("known"); }
        private function wmSelectedClick(event:Event):void { event.stopImmediatePropagation();wmSwitch("selected"); }
        private function wmMemberClick(event:Event):void { event.stopImmediatePropagation();wmQueue(wmTab=="known" ? "add" : "remove"); }
        private function wmBeginClick(event:Event):void { event.stopImmediatePropagation();if(wmAdapter.getView().initialized===true)wmStartMove();else wmQueue("begin"); }
        private function wmUpClick(event:Event):void { event.stopImmediatePropagation();wmQueue("up"); }
        private function wmDownClick(event:Event):void { event.stopImmediatePropagation();wmQueue("down"); }

        private function wmLayout(buttons:Array,row:MovieClip):void
        {
            var cursor:Number=row["mcBackground"].x-420+16;
            var left:Number=cursor;
            var line:int=0;
            for(var i:int=0;i<buttons.length;i++)
            {
                var hint:InputFeedbackButton=buttons[i] as InputFeedbackButton;
                hint.updateDataFromStage();
                if((hint==wmUpButton || hint==wmDownButton) && InputManager.getInstance().isGamepad()) wmHideShortcut(hint);
                if(!hint.visible) continue;
                var width:Number=hint.getViewWidth()*hint.scaleX;
                if(cursor>left && cursor+width>left+388) { cursor=left;line++; }
                hint.x=cursor;hint.y=18+line*34;cursor+=width+12;
            }
            row["mcBackground"].height=36+line*34;
            row["mcBackground"].y=row["mcBackground"].height/2;
        }

        private function wmEscape(text:String):String
        {
            return text.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
        }

        private function wmSetListRow(row:MovieClip,title:String,item:Object,selected:Boolean):void
        {
            var context:String=item.questTitle ? String(item.questTitle) : "";
            var text:String=wmEscape(title);
            if(context!="") text+="<br>"+wmEscape(context);
            wpSetText(row,text,selected,false,372,20,-1,120);
            row["mcBackground"].width=420;
            row["mcSelection"].width=420;
            row["tfObjective"].x=row["mcBackground"].x-420+16;
            if(context!="")
            {
                var format:TextFormat=new TextFormat();
                format.size=16;
                format.color=0xBDAA82;
                var field:TextField=row["tfObjective"] as TextField;
                // Native HTML text can normalize line endings. Never pass an
                // out-of-range span into the native formatter.
                var start:int=title.length+1;
                var end:int=start+context.length;
                var limit:int=field.length;
                if(start<limit)
                {
                    if(end>limit) end=limit;
                    field.setTextFormat(format,start,end);
                }
            }
        }

        private function wmSubstitute(key:String,a:int,b:int,c:int=0):String
        {
            return wpText(key).split("{0}").join(String(a)).split("{1}").join(String(b)).split("{2}").join(String(c));
        }

        private function wmSummaryText():String
        {
            if(!wpHasSnapshot)
            {
                var view:Object=wmAdapter.getView();
                if(wmTab=="selected" && view.metadataFresh===true) return wpText("manualSelected")+" · "+view.selectedCount+" / 64";
                if(view.phase=="failed") return wpText("dataUnavailable");
                return wpText("readingJournal");
            }
            var seen:Object={};
            var quests:int=0;
            for(var i:int=0;i<wpData.length;i++)
            {
                var key:String="$"+wpData[i].questId;
                if(seen[key]!==true){seen[key]=true;quests++;}
            }
            var count:int=wpData.length;
            var first:int=0;
            var last:int=0;
            if(count>0){first=int(wpIndex/4)*4+1;last=Math.min(first+3,count);}
            var text:String=wmSubstitute("manualKnownSummary",count,quests);
            if(wmTab=="selected") text=wpText("manualSelected")+" · "+count+" / 64";
            if(count>0) text+="<br>"+wmSubstitute("manualListRange",first,last,count);
            if(wmTab=="known") text+="<br>"+wpText("manualKnownHelp");
            return text;
        }

        private function wmDraw():void
        {
            if(!wpPanel || !wpOpen) return;
            wmEnsureControls();
            wmTabs.visible=wmActions.visible=wmSummary.visible=!wpDetails;
            if(wpDetails)
            {
                for(var hiddenSlot:int=0;hiddenSlot<wmDetailButtons.length;hiddenSlot++) wmDetailButtons[hiddenSlot].visible=false;
                return;
            }
            wmKnownButton.label=wpText("manualKnown");wmSelectedButton.label=wpText("manualSelected");
            wmKnownButton.overrideTextColor=wmTab=="known" ? 0xF6C34B : 0xC5C0B5;
            wmSelectedButton.overrideTextColor=wmTab=="selected" ? 0xF6C34B : 0xC5C0B5;
            wmLayout([wmKnownButton,wmSelectedButton],wmTabs);
            wmTabs.y=0;
            var shift:Number=wmTabs["mcBackground"].height+6;
            wpSetText(wmSummary,wmSummaryText(),false,true,420,16,0xC5C0B5,90);
            wmSummary.y=shift;
            shift+=wmSummary["mcBackground"].height+6;
            for(var i:int=0;i<wpRows.length;i++) if(wpRows[i].visible) wpRows[i].y+=shift;
            for(var slot:int=0;slot<wmDetailButtons.length;slot++)
            {
                var detail:InputFeedbackButton=wmDetailButtons[slot] as InputFeedbackButton;
                var detailRow:MovieClip=wpRows[slot] as MovieClip;
                detail.visible=detailRow.visible && wmMove==null && !wmDiscardConfirm && wmDetailsAvailable(int(wpIndex/4)*4+slot);
                wmFitDetails(detail,detailRow);
            }
            wpInfo.y+=shift;wpFooter.y+=shift;
            var view:Object=wmAdapter.getView();
            var idle:Boolean=wmMove==null && wmQueued==null && wmPendingCommand==null && !wmDiscardConfirm;
            var item:Object=wpData.length>0 ? wpData[wpIndex] : null;
            wmMemberButton.label=wpText(wmTab=="known" ? "manualAdd" : "manualRemove");
            wmMemberButton.visible=idle && !wpDetails && view.selectedFresh===true && item!=null && (wmTab=="selected" || wmCanAdd(view,item));
            wmBeginButton.label=wpText(view.selectedCount>0 ? "manualDiscard" : "manualNewList");
            wmBeginButton.visible=wmTab=="selected" && wmQueued==null && wmPendingCommand==null && view.metadataFresh===true && view.initialized===false;
            if(idle && wmTab=="selected" && view.selectedFresh===true && view.initialized===true && wpData.length>1)
            {wmBeginButton.label=wpText("manualMove");wmBeginButton.visible=true;}
            wmUpButton.label=wpText("manualMoveUp");wmDownButton.label=wpText("manualMoveDown");
            wmUpButton.visible=idle && wmTab=="selected" && view.selectedFresh===true && wpData.length>0 && wpIndex>0;
            wmDownButton.visible=idle && wmTab=="selected" && view.selectedFresh===true && wpData.length>0 && wpIndex+1<wpData.length;
            wmLayout([wmMemberButton,wmBeginButton,wmUpButton,wmDownButton],wmActions);
            wmActions.y=wpFooter.y+wpFooter["mcBackground"].height+6;
            wmActions.visible=wmMemberButton.visible || wmBeginButton.visible || wmUpButton.visible || wmDownButton.visible;
        }

        private function wmInfoHeight():Number
        {
            if(!wpDetails && wmTab=="selected" && wpData.length==0) return 320;
            return 0;
        }

        private function wmInfo(info:String):String
        {
            if(!wpDetails && wmTab=="known" && wmQueued==null && wmPendingCommand==null)
            {
                var knownView:Object=wmAdapter.getView();
                if(knownView.metadataFresh===true && knownView.initialized===false && knownView.selectedCount==0)
                    info=wpText("manualSelected")+"<br>"+wpText("manualStartHelp")+"<br><br>"+info;
            }
            if(wmTab=="selected")
            {
                var view:Object=wmAdapter.getView();
                if(wmMove!=null) info=wmSubstitute("manualMoveTarget",int(wmMove.target)+1,wpData.length);
                else if(wmDiscardConfirm) info=wpText("manualDiscardConfirm");
                else if(wmPendingCommand!=null || wmQueued!=null) info=wpText("manualPending");
                else if(view.phase=="failed") info=wpText("dataUnavailable");
                else if(view.metadataFresh===true && view.initialized===false && view.selectedCount>0) info=wpText("manualDiscardConfirm");
                else if(wpData.length==0)
                {
                    info=wpText("manualEmptySelection");
                    if(view.metadataFresh===true && view.initialized===false) info+="<br><br>"+wpText("manualStartHelp");
                    else if(view.selectedFresh===true) info+="<br><br>"+wpText("manualAddHelp");
                }
                info+="<br><br>"+wpText("manualOrderUnverified")+"<br>"+wpText("manualDependenciesUnknown")+"<br>"+wpText("manualRouteUnavailable");
            }
            return info;
        }

        private function wmRefreshHints():void
        {
            if(!wmTabs || !wpOpen) return;
            var input:InputManager=InputManager.getInstance();
            var device:String=String(input.isGamepad())+":"+input.gamepadType+":"+input.isMouse()+":"+wpLanguage();
            if(device==wmHintDevice) return;
            wmHintDevice=device;
            var hints:Array=[wmKnownButton,wmSelectedButton,wmMemberButton,wmBeginButton,wmUpButton,wmDownButton].concat(wmDetailButtons);
            for(var i:int=0;i<hints.length;i++) (hints[i] as InputFeedbackButton).updateDataFromStage();
            if(input.isGamepad()){wmHideShortcut(wmUpButton);wmHideShortcut(wmDownButton);}
            for(var slot:int=0;slot<wmDetailButtons.length;slot++) wmFitDetails(wmDetailButtons[slot] as InputFeedbackButton,wpRows[slot] as MovieClip);
        }

        // Exact stock map controls and the inspected native panel-hotkey set.
        // Never infer that a key absent from one child handler is globally free.
        private function wmNativeReservedInput(code:int):Boolean
        {
            return code==KeyCode.P || code==KeyCode.B || code==KeyCode.G || code==KeyCode.I || code==KeyCode.J || code==KeyCode.K ||
                code==KeyCode.L || code==KeyCode.M || code==KeyCode.N || code==KeyCode.O ||
                code==KeyCode.C || code==KeyCode.F || code==KeyCode.H || code==KeyCode.Q || code==KeyCode.Z ||
                code==KeyCode.V || code==KeyCode.TAB || code==KeyCode.SPACE || code==KeyCode.E ||
                code==KeyCode.W || code==KeyCode.A || code==KeyCode.S || code==KeyCode.D ||
                code==KeyCode.EQUAL || code==KeyCode.MINUS || code==KeyCode.NUMPAD_ADD || code==KeyCode.NUMPAD_SUBTRACT ||
                code==KeyCode.PAGE_UP || code==KeyCode.PAGE_DOWN || code==KeyCode.NUMBER_1 || code==KeyCode.NUMBER_2 ||
                code==KeyCode.NUMBER_3 || code==KeyCode.NUMPAD_1 || code==KeyCode.NUMPAD_2 || code==KeyCode.NUMPAD_3 ||
                code==KeyCode.PAD_LEFT_SHOULDER || code==KeyCode.PAD_RIGHT_SHOULDER ||
                code==KeyCode.PAD_LEFT_TRIGGER || code==KeyCode.PAD_RIGHT_TRIGGER ||
                code==KeyCode.PAD_LEFT_THUMB || code==KeyCode.PAD_RIGHT_THUMB || code==KeyCode.PAD_RIGHT_STICK_DOWN;
        }

        private function wmHideShortcut(hint:InputFeedbackButton):void
        {
            if(!hint) return;
            // Keep valid native binding data for visibility/layout; this is a
            // plain clickable label, with no shortcut advertised.
            var names:Array=["mcIconXbox","mcIconPS","mcIconPS4","mcIconPS5","mcIconSteam","mcIconSwitch","mcKeyboardIcon","mcMouseIcon","tfKeyLabel"];
            for(var i:int=0;i<names.length;i++)
            {var glyph:Object=hint[names[i]];if(glyph)glyph.visible=false;}
            var field:TextField=hint["textField"] as TextField;
            if(field)
            {
                field.x=0;
                var hit:Object=hint["mcClickRect"];
                if(hit){hit.x=0;hit.width=field.textWidth+16;}
            }
        }

        private function wmRefreshPlannerEntry():void
        {
            wpEntry.updateDataFromStage();
            wmHideShortcut(wpEntry);
        }

        private function wmHandleInput(event:InputEvent):Boolean
        {
            if(!wjUsable()) return false;
            var d:InputDetails=event.details;
            if(wmNativeReservedInput(d.code)) return false;
            var down:Boolean=d.value==InputValue.KEY_DOWN;
            var up:Boolean=d.value==InputValue.KEY_UP;
            if(up && (d.code==KeyCode.Y || d.code==KeyCode.PAD_Y_TRIANGLE)) wmMoveHeld=false;
            var confirm:Boolean=d.code==KeyCode.ENTER || d.code==KeyCode.PAD_A_CROSS;
            if(confirm && wmConfirmHeld)
            {if(up)wmConfirmHeld=false;event.handled=true;event.stopImmediatePropagation();return true;}
            if(wmMove!=null)
            {
                if(!wmMoveCurrent()) wmCancelMove(false);
                else if(confirm && down) {wmConfirmHeld=true;wmCommitMove();}
                else if((d.code==KeyCode.ESCAPE || d.code==KeyCode.PAD_B_CIRCLE) && up) wmCancelMove(true);
                else if(down && (d.code==KeyCode.UP || d.code==KeyCode.PAD_DIGIT_UP)) wmMoveTarget(wpIndex-1);
                else if(down && (d.code==KeyCode.DOWN || d.code==KeyCode.PAD_DIGIT_DOWN)) wmMoveTarget(wpIndex+1);
                else return false;
                event.handled=true;event.stopImmediatePropagation();return true;
            }
            if(up && (d.code==KeyCode.Y || d.code==KeyCode.PAD_Y_TRIANGLE)) wmBeginHeld=false;
            var owned:Boolean=false;
            if(wmDiscardConfirm && (d.code==KeyCode.ESCAPE || d.code==KeyCode.PAD_B_CIRCLE))
            { if(up){wmDiscardConfirm=false;wpDrawPreservingScroll();}owned=true; }
            else if(!wpDetails)
            {
                if(d.code==KeyCode.LEFT || d.code==KeyCode.PAD_DIGIT_LEFT) { if(down)wmSwitch("known");owned=true; }
                else if(d.code==KeyCode.RIGHT || d.code==KeyCode.PAD_DIGIT_RIGHT) { if(down)wmSwitch("selected");owned=true; }
                else if(d.code==KeyCode.X || d.code==KeyCode.PAD_X_SQUARE) { if(down)wmQueue(wmTab=="known" ? "add" : "remove");owned=true; }
                else if(d.code==KeyCode.Y || d.code==KeyCode.PAD_Y_TRIANGLE)
                {
                    if(wmTab=="selected" && wmAdapter.getView().initialized===true)
                    {if(down && !wmMoveHeld){wmMoveHeld=true;wmStartMove();}}
                    else if(down && !wmBeginHeld) { wmBeginHeld=true;wmQueue("begin"); }
                    owned=true;
                }
                else if(d.code==KeyCode.COMMA) { if(down)wmQueue("up");owned=true; }
                else if(d.code==KeyCode.PERIOD) { if(down)wmQueue("down");owned=true; }
            }
            if(!owned) return false;
            event.handled=true;event.stopImmediatePropagation();return true;
        }
