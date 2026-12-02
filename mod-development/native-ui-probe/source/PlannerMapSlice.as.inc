        // Native UI verification slice. Uses the shipped row symbol and native data.
        private var wpEntry:InputFeedbackButton;
        private var wpPanel:Sprite;
        private var wpRows:Array = [];
        private var wpData:Array = [];
        private var wpObjectives:Array = [];
        private var wpQuest:Object;
        private var wpInfo:MovieClip;
        private var wpFooter:MovieClip;
        private var wpUpHint:InputFeedbackButton;
        private var wpSelectHint:InputFeedbackButton;
        private var wpConfirmHint:InputFeedbackButton;
        private var wpBackHint:InputFeedbackButton;
        private var wpHintState:String = "";
        private var wpLanguageState:String = "";
        private var wpIndex:int = 0;
        private var wpOpen:Boolean = false;
        private var wpDetails:Boolean = false;
        private var wpTrackerVisible:Boolean = false;
        private var wpReady:Boolean = false;
        private var wpMouseReady:Boolean = false;
        private var wpQuestTag:uint = 0;
        private var wpSnapshotSignature:String = "";
        private var wpLastRequest:int = 0;
        private var wpRequestPending:Boolean = false;
        private var wpRequestAttempts:int = 0;
        private var wpFirstRequest:int = -1;
        private var wpRequestFailed:Boolean = false;
        private var wpHasSnapshot:Boolean = false;
        private var wpFocusMessage:String = "";
        private var wpRequestId:int = 0;
        private var wpAcceptedRequestId:int = 0;
        private var wpMinimumRequestId:int = 1;

        private function wpMakeRow():MovieClip
        {
            var symbol:Class = getDefinitionByName("MC_HubMapQuestTracker_ObjSelector") as Class;
            var row:MovieClip = new symbol() as MovieClip;
            row.mouseChildren = false;
            row.buttonMode = true;
            row.addEventListener(MouseEvent.MOUSE_DOWN, wpStopMouse, false, 0, true);
            row.addEventListener(MouseEvent.MOUSE_UP, wpStopMouse, false, 0, true);
            return row;
        }

        private function wpInit():void
        {
            wpEntry = wpMakeHint(mcQTButtons,NavigationCode.GAMEPAD_R1,KeyCode.P,wpText("planner"),1);
            wpEntry.clickable = true;
            wpEntry.mouseEnabled = true;
            wpEntry.mouseChildren = true;
            wpEntry.overrideTextColor = -1;
            wpEntry.y = mcQTButtons.btnChangeObj.y;
            wpEntry.updateDataFromStage();
            wpEntry.addEventListener(ButtonEvent.CLICK,wpToggleClick,false,0,true);
            wpEntry.addEventListener(GestureEventEx.GESTURE_TAP,wpToggleClick,false,0,true);
            mcQTButtons.btnChangeQuest.addEventListener(ButtonEvent.CLICK,wpNativeTrackerInput,false,1,true);
            mcQTButtons.btnChangeQuest.addEventListener(GestureEventEx.GESTURE_TAP,wpNativeTrackerInput,false,1,true);
            mcQTButtons.btnChangeObj.addEventListener(ButtonEvent.CLICK,wpNativeTrackerInput,false,1,true);
            mcQTButtons.btnChangeObj.addEventListener(GestureEventEx.GESTURE_TAP,wpNativeTrackerInput,false,1,true);
            wpRebuildData();
            wpReady = true;
            dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.snapshot",[wpReceiveSnapshot]));
            addEventListener(Event.ENTER_FRAME,wpUpdatePlacement,false,0,true);
        }

        // Native map opens with only its small entry; expanded clips are created on demand.
        private function wpEnsurePanel():void
        {
            if(wpPanel) return;
            wpPanel = new Sprite();
            wpPanel.visible = false;
            addChild(wpPanel);
            for (var i:int=0; i<4; i++)
            {
                var row:MovieClip = wpMakeRow();
                row.name = "wpRow" + i;
                wpPanel.addChild(row);
                row.validateNow();
                row.addEventListener(MouseEvent.MOUSE_OVER,wpRowOver,false,0,true);
                row.addEventListener(MouseEvent.CLICK,wpRowClick,false,0,true);
                wpRows.push(row);
            }
            wpInfo = wpMakeRow();
            wpInfo.mouseEnabled = false;
            wpPanel.addChild(wpInfo);
            wpInfo.validateNow();
            wpFooter = wpMakeRow();
            wpFooter.mouseEnabled = false;
            wpPanel.addChild(wpFooter);
            wpFooter.validateNow();
            wpSetText(wpFooter,"",false,true);
            wpFooter["tfObjective"].visible = false;
            wpUpHint = wpMakeHint(wpFooter,NavigationCode.DPAD_UP,KeyCode.UP,"");
            wpSelectHint = wpMakeHint(wpFooter,NavigationCode.DPAD_UP_DOWN,KeyCode.DOWN,wpText("select"));
            wpConfirmHint = wpMakeHint(wpFooter,NavigationCode.GAMEPAD_A,KeyCode.ENTER,wpText("details"));
            wpBackHint = wpMakeHint(wpFooter,NavigationCode.GAMEPAD_B,KeyCode.ESCAPE,wpText("map"));
        }

        // Shipped feedback symbol owns keyboard glyphs, pad family and live device changes.
        private function wpMakeHint(parent:MovieClip,gpad:String,key:int,label:String,scale:Number=0.75):InputFeedbackButton
        {
            var symbol:Class = getDefinitionByName("InputFeedbackButtonRef") as Class;
            var button:InputFeedbackButton = new symbol() as InputFeedbackButton;
            parent.addChild(button);
            button.validateNow();
            button.clickable = false;
            button.mouseEnabled = false;
            button.mouseChildren = false;
            button.overrideTextColor = 0xC5C0B5;
            button.label = label;
            button.scaleX = button.scaleY = scale;
            button.y = 18;
            button.setDataFromStage(gpad,key);
            return button;
        }

        private function wpLayoutHints(force:Boolean=false):void
        {
            if(!wpBackHint)
            {
                var entryInput:InputManager = InputManager.getInstance();
                var entryState:String = "entry:"+entryInput.isGamepad()+":"+entryInput.gamepadType+":"+entryInput.isMouse()+":"+wpEntry.visible+":"+wpLanguage();
                if(force || entryState!=wpHintState)
                {
                    wpHintState = entryState;
                    wpEntry.label = wpText("planner");
                    wpEntry.updateDataFromStage();
                    updateQTButtons();
                }
                return;
            }
            var input:InputManager = InputManager.getInstance();
            var gamepad:Boolean = input.isGamepad();
            var bodyField:TextField = wpInfo["tfObjective"] as TextField;
            var scrollable:Boolean = wpOpen && wpDetails && wpInfo.visible && bodyField.textHeight>bodyField.height-4;
            var state:String = String(gamepad)+":"+input.gamepadType+":"+input.isMouse()+":"+wpDetails+":"+scrollable+":"+wpEntry.visible+":"+wpLanguage();
            if(!force && state==wpHintState) return;
            wpHintState = state;
            wpEntry.label = wpText("planner");
            wpConfirmHint.label = wpText("details");
            wpEntry.updateDataFromStage();
            updateQTButtons();
            wpBackHint.label = wpText(wpDetails ? "list" : "map");
            wpSelectHint.visible = !wpDetails || scrollable;
            wpUpHint.visible = !gamepad && wpSelectHint.visible;
            wpSelectHint.label = wpText(wpDetails ? "scroll" : "select");
            wpConfirmHint.visible = !wpDetails && wpData.length>0;
            wpBackHint.visible = true;
            var left:Number = wpFooter["mcBackground"].x - 420 + 16;
            var cursor:Number = left;
            var line:Number = 0;
            var hints:Array = [wpUpHint,wpSelectHint,wpConfirmHint,wpBackHint];
            for(var i:int=0;i<hints.length;i++)
            {
                var button:InputFeedbackButton = hints[i] as InputFeedbackButton;
                button.updateDataFromStage();
                if(!button.visible) continue;
                var width:Number = button.getViewWidth()*button.scaleX;
                if(cursor>left && cursor+width>left+388)
                {
                    cursor = left;
                    line++;
                }
                button.x = cursor;
                button.y = 18 + line*34;
                cursor += width + (button==wpUpHint ? 4 : 12);
            }
            wpFooter["mcBackground"].height = 36 + line*34;
            wpFooter["mcBackground"].y = wpFooter["mcBackground"].height / 2;
        }

        private function wpUpdateLanguage():void
        {
            var language:String = wpLanguage();
            if(language==wpLanguageState) return;
            wpLanguageState = language;
            wpHintState = "";
            // Render stored status/focus keys in the new language without changing selection.
            if(wpBackHint) wpDrawPreservingScroll();
        }

        private function wpStopMouse(event:MouseEvent):void
        {
            event.stopPropagation();
        }

        private function wpRebuildData():void
        {
            // The original tracker channel is intentionally kept separate.
            // Planner rows come only from the native journal snapshot.
            if(!wpHasSnapshot && wpPanel) wpDraw();
        }

        private function wpNativeQuestChanged(value:Object):void
        {
            var changed:Boolean = !wpQuest || !value || wpQuest.questName!=value.questName;
            if(changed)
            {
                wpMinimumRequestId = wpRequestId + 1;
                wpHasSnapshot = false;
                wpSnapshotSignature = "";
                wpData = [];
                wpQuestTag = 0;
                wpIndex = 0;
                wpDetails = false;
                wpFocusMessage = "";
            }
            if(changed) wpQuest = value;
            if(changed && wpPanel) wpDraw();
            if(wpOpen && wpReady) wpRequestData();
        }

        private function wpRequestData():void
        {
            // A native binding can invoke this while it is publishing Flash values.
            // Dispatch on a later frame so the script does not publish reentrantly.
            wpRequestPending = true;
        }

        private function wpRequestTick(now:int):void
        {
            if(!wpOpen) return;
            if(!wpRequestFailed && wpRequestAttempts>=3 && now-wpFirstRequest>=3000)
            {
                wpRequestFailed = true;
                wpDrawPreservingScroll();
            }
            var interval:int = wpRequestFailed ? 10000 : 1000;
            if(now-wpLastRequest<interval) return;
            if(!wpRequestPending) wpRequestData();
            wpRequestPending = false;
            wpLastRequest = now;
            if(wpRequestAttempts==0) wpFirstRequest = now;
            wpRequestAttempts++;
            wpRequestId++;
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerRequestData",[wpRequestId]));
        }

        private function wpDrawPreservingScroll():void
        {
            if(!wpInfo) return;
            var scroll:int = (wpInfo["tfObjective"] as TextField).scrollV;
            wpDraw();
            (wpInfo["tfObjective"] as TextField).scrollV = scroll;
        }

        private function wpReceiveSnapshot(snapshot:Object):void
        {
            if(!snapshot || !snapshot.hasOwnProperty("requestId")) return;
            var requestId:int = int(snapshot.requestId);
            if(requestId<wpMinimumRequestId || requestId<wpAcceptedRequestId || requestId>wpRequestId) return;
            wpAcceptedRequestId = requestId;
            var recovered:Boolean = wpRequestFailed;
            wpRequestFailed = false;
            wpRequestAttempts = 0;
            wpFirstRequest = -1;
            wpRequestPending = false;
            var objectives:Array = snapshot.objectives as Array;
            if(!objectives) objectives = [];
            var signature:String = String(snapshot.questTag)+":"+snapshot.questName+":"+snapshot.description;
            for(var i:int=0;i<objectives.length;i++)
                signature += "|"+objectives[i].tag+":"+objectives[i].state+":"+objectives[i].title+":"+objectives[i].hasPin;
            if(wpHasSnapshot && signature==wpSnapshotSignature)
            {
                if(recovered) wpDrawPreservingScroll();
                return;
            }
            var oldTag:uint = wpData.length>0 ? uint(wpData[wpIndex].tag) : 0;
            var sameQuest:Boolean = wpHasSnapshot && wpQuestTag==uint(snapshot.questTag);
            var previousScroll:int = wpInfo ? (wpInfo["tfObjective"] as TextField).scrollV : 1;
            wpQuestTag = uint(snapshot.questTag);
            wpQuest = snapshot;
            wpData = [];
            var history:Array = [];
            for(i=0;i<objectives.length;i++)
            {
                var item:Object = objectives[i];
                if(item.state=="active") wpData.push(item); else history.push(item);
            }
            wpData = wpData.concat(history);
            wpIndex = 0;
            var preserved:Boolean = false;
            if(sameQuest)
                for(i=0;i<wpData.length;i++)
                    if(uint(wpData[i].tag)==oldTag){wpIndex=i;preserved=true;break;}
            if(!preserved){wpDetails=false;wpFocusMessage="";}
            else if(wpData[wpIndex].state!="active") wpFocusMessage="";
            wpHasSnapshot = true;
            wpSnapshotSignature = signature;
            wpDraw();
            if(preserved && wpDetails && wpInfo) (wpInfo["tfObjective"] as TextField).scrollV=previousScroll;
        }

        private function wpStatus(item:Object):String
        {
            if(item.state=="completed") return wpText("completed");
            if(item.state=="failed") return wpText("failed");
            return wpText("active");
        }

        private function wpFocusResult(data:Object,located:Boolean):void
        {
            if(!data.hasOwnProperty("plannerObjectiveTag") || !wpOpen || wpData.length==0) return;
            if(!data.hasOwnProperty("plannerRequestId")) return;
            var requestId:int = int(data.plannerRequestId);
            if(requestId<wpMinimumRequestId || requestId<wpAcceptedRequestId || requestId>wpRequestId) return;
            if(uint(data.plannerQuestTag)!=wpQuestTag || uint(data.plannerObjectiveTag)!=uint(wpData[wpIndex].tag)) return;
            if(wpData[wpIndex].state!="active" || !wpData[wpIndex].hasPin) return;
            wpFocusMessage = located ? "focusShown" : "pinOutsideRegion";
            var scroll:int = (wpInfo["tfObjective"] as TextField).scrollV;
            wpDraw();
            (wpInfo["tfObjective"] as TextField).scrollV = scroll;
        }

        private function wpScrollDetails(event:MouseEvent):void
        {
            if(!wpOpen || !wpDetails) return;
            event.stopImmediatePropagation();
            var tf:TextField = wpInfo["tfObjective"] as TextField;
            tf.scrollV -= event.delta;
        }

        private function wpUpdatePlacement(event:Event):void
        {
            var hub:Boolean = IsLayer(LAYER_HUB) && !m_loadingState;
            wpEntry.visible = hub;
            if(wpPanel) wpPanel.visible = hub && wpOpen;
            wpUpdateLanguage();
            wpLayoutHints();
            var bar:Rectangle = mcQTButtons.mcBackground.getBounds(this);
            if(wpPanel)
            {
                wpPanel.x = bar.right - 20;
                wpPanel.y = bar.bottom + 8;
            }
            if(wpOpen) mcHubMapQuestTracker.visible = false;
            if((!hub || m_userPinPanelShown) && wpOpen) wpClose();
            wpRequestTick(getTimer());
        }

        private function wpToggleClick(event:Event):void
        {
            event.stopImmediatePropagation();
            if(wpOpen) wpClose(); else wpShow();
        }

        // Restore the original tracker before its own button handler runs.
        private function wpNativeTrackerInput(event:Event):void
        {
            wpClose();
        }

        // Delay native pointer bindings until the map is ready and the planner opens.
        private function wpActivateMouse():void
        {
            if(wpMouseReady) return;
            wpInfo.mouseEnabled = true;
            wpInfo.addEventListener(MouseEvent.MOUSE_WHEEL,wpScrollDetails,false,0,true);
            wpFooter.mouseChildren = true;
            wpConfirmHint.clickable = true;
            wpConfirmHint.mouseEnabled = true;
            wpConfirmHint.mouseChildren = true;
            wpConfirmHint.addEventListener(ButtonEvent.CLICK,wpOpenDetailsClick,false,0,true);
            wpConfirmHint.addEventListener(GestureEventEx.GESTURE_TAP,wpOpenDetailsClick,false,0,true);
            wpBackHint.clickable = true;
            wpBackHint.mouseEnabled = true;
            wpBackHint.mouseChildren = true;
            wpBackHint.addEventListener(ButtonEvent.CLICK,wpBackClick,false,0,true);
            wpBackHint.addEventListener(GestureEventEx.GESTURE_TAP,wpBackClick,false,0,true);
            wpMouseReady = true;
        }

        private function wpShow():void
        {
            if(!wpReady || !IsLayer(LAYER_HUB) || m_blockNavigation || m_loadingState || m_userPinPanelShown) return;
            wpEnsurePanel();
            wpActivateMouse();
            wpRequestFailed = false;
            wpRequestAttempts = 0;
            wpFirstRequest = -1;
            wpLastRequest = getTimer()-1000;
            wpMinimumRequestId = wpRequestId + 1;
            wpFocusMessage = "";
            wpDetails = false;
            wpDraw();
            wpTrackerVisible = mcHubMapQuestTracker.visible;
            wpOpen = true;
            mcHubMapQuestTracker.visible = false;
            wpPanel.visible = true;
            wpRequestData();
        }

        private function wpClose():void
        {
            if(!wpOpen) return;
            wpOpen = false;
            wpRequestPending = false;
            wpDetails = false;
            wpPanel.visible = false;
            mcHubMapQuestTracker.visible = wpTrackerVisible;
        }

        private function wpRowOver(event:MouseEvent):void
        {
            if(wpDetails) return;
            var slot:int = wpRows.indexOf(event.currentTarget);
            if(slot<0) return;
            var index:int = int(wpIndex/4)*4 + slot;
            if(index>=wpData.length) return;
            wpIndex = index;
            wpFocusMessage = "";
            wpDraw();
        }

        private function wpRowClick(event:MouseEvent):void
        {
            event.stopImmediatePropagation();
            if(wpDetails) return;
            var slot:int = wpRows.indexOf(event.currentTarget);
            if(slot<0) return;
            var index:int = int(wpIndex/4)*4 + slot;
            if(index>=wpData.length) return;
            wpIndex = index;
            wpFocusMessage = "";
            wpDraw();
            wpFocusSelected();
        }

        private function wpOpenDetailsClick(event:Event):void
        {
            event.stopImmediatePropagation();
            if(wpOpen && !wpDetails) wpConfirm();
        }

        private function wpBackClick(event:Event):void
        {
            event.stopImmediatePropagation();
            if(!wpOpen) return;
            if(wpDetails){wpDetails=false;wpDraw();}else wpClose();
        }

        private function wpSetText(row:MovieClip,text:String,selected:Boolean,body:Boolean=false,width:Number=420,fontSize:Number=0,color:int=-1,heightLimit:Number=0):void
        {
            row.setData({objectiveName:text,objectiveScriptName:0,highlighted:false,isQuestTracked:false});
            row.validateNow();
            var tf:TextField = row["tfObjective"] as TextField;
            var format:TextFormat = tf.defaultTextFormat;
            format.align = CoreComponent.isArabicAligmentMode ? "right" : "left";
            var resolvedFont:Number = 20;
            if(body) resolvedFont = 18;
            if(fontSize>0) resolvedFont = fontSize;
            format.size = resolvedFont;
            format.leading = 2;
            tf.defaultTextFormat = format;
            tf.multiline = true;
            tf.wordWrap = true;
            tf.autoSize = "left";
            tf.width = width - 32;
            tf.htmlText = text;
            tf.setTextFormat(format);
            var resolvedColor:uint = uint(0xEEE9DF);
            if(body) resolvedColor = uint(0xC5C0B5);
            if(selected) resolvedColor = uint(0xF6C34B);
            if(color>=0) resolvedColor = uint(color);
            tf.textColor = resolvedColor;
            tf.autoSize = "none";
            var heightCap:Number = 90;
            if(body)
            {
                heightCap = 132;
                if(wpDetails) heightCap = 320;
            }
            if(heightLimit>0) heightCap = heightLimit;
            tf.height = Math.min(tf.textHeight+6,heightCap);
            var background:MovieClip = row["mcBackground"] as MovieClip;
            background.width = width;
            background.height = Math.max(32,tf.height+10);
            background.y = background.height / 2;
            background.alpha = wpDetails ? 1 : 0.95;
            tf.x = background.x - width + 16;
            tf.y = 5;
            var selection:MovieClip = row["mcSelection"] as MovieClip;
            if(selection)
            {
                selection.width = width;
                selection.height = background.height;
                selection.y = 0;
            }
            row["mcPinIcon"].visible = false;
            row["mcTrackIndicator"].visible = false;
            row.selected = selected;
        }

        private function wpDraw():void
        {
            if(!wpBackHint) return;
            var page:int = int(wpIndex/4)*4;
            var offset:Number=0;
            for(var i:int=0;i<4;i++)
            {
                var row:MovieClip = wpRows[i] as MovieClip;
                var index:int=page+i;
                row.visible = !wpDetails && index<wpData.length;
                if(row.visible)
                {
                    var item:Object=wpData[index];
                    var title:String=String(index+1)+". "+item.title;
                    if(item.state!="active") title = wpStatus(item)+" · "+item.title;
                    wpSetText(row,title,index==wpIndex);
                    row.y = offset;
                    offset += (row["mcBackground"] as MovieClip).height + 6;
                }
            }
            var selected:Object = wpData.length>0 ? wpData[wpIndex] : null;
            var info:String = wpText(wpHasSnapshot ? "noRevealedObjectives" : "readingJournal");
            if(wpHasSnapshot && wpQuestTag==0) info = wpText("noTrackedQuest");
            if(selected)
            {
                info = String(selected.title)+"<br>"+wpStatus(selected)+" · "+wpQuest.questName;
                if(wpFocusMessage!="") info += "<br>"+wpText(wpFocusMessage);
                if(wpQuest.description) info += "<br><br>"+wpQuest.description;
                if(wpDetails)
                {
                    offset = wpDrawDetailHeaders(selected,offset);
                    info = wpDrawDetailContext(selected);
                }
            }
            if(wpRequestFailed && !(wpDetails && selected))
            {
                var failure:String = wpText("scriptUnavailable");
                info = wpHasSnapshot ? info+"<br><br>"+failure : failure;
            }
            wpSetText(wpInfo,info,false,true);
            wpInfo.visible = !wpDetails || info!="";
            wpInfo.y = offset + 2;
            wpFooter.y = wpInfo.y + (wpInfo.visible ? wpInfo["mcBackground"].height : 0) + 6;
            wpLayoutHints(true);
        }

        private function wpDrawDetailHeaders(selected:Object,offset:Number):Number
        {
            // Keep title and feedback fixed while only the journal body scrolls.
            var objectiveHeader:MovieClip = wpRows[0] as MovieClip;
            objectiveHeader.visible = true;
            wpSetText(objectiveHeader,String(selected.title),false,false,420,22,0xF6C34B,108);
            objectiveHeader.y = offset;
            offset += objectiveHeader["mcBackground"].height+4;
            var statusText:String = wpStatus(selected);
            if(wpFocusMessage!="") statusText += " · "+wpText(wpFocusMessage);
            else if(selected.state=="active" && !selected.hasPin) statusText += " · "+wpText("noPin");
            if(wpRequestFailed) statusText += "<br>"+wpText("scriptUnavailable");
            var feedback:MovieClip = wpRows[1] as MovieClip;
            feedback.visible = true;
            wpSetText(feedback,statusText,false,true,420,16,0xC5C0B5,84);
            feedback.y = offset;
            offset += feedback["mcBackground"].height+6;
            var questHeader:MovieClip = wpRows[2] as MovieClip;
            questHeader.visible = true;
            wpSetText(questHeader,String(wpQuest.questName),false,true,420,18,0xBDAA82,60);
            questHeader.y = offset;
            offset += questHeader["mcBackground"].height+6;
            return offset;
        }

        private function wpDrawDetailContext(selected:Object):String
        {
            // Mission context is native journal prose, not objective-specific help.
            var info:String = wpQuest.description ? String(wpQuest.description) : "";
            var related:Array = wpQuest.objectives as Array;
            if(related)
                for(var relatedIndex:int=0;relatedIndex<related.length;relatedIndex++)
                {
                    var relatedItem:Object = related[relatedIndex];
                    if(uint(relatedItem.tag)==uint(selected.tag)) continue;
                    if(relatedItem.state!="active" && relatedItem.state!="completed" && relatedItem.state!="failed") continue;
                    // Keep the native snapshot order; do not infer dependencies or future steps.
                    info += (info!="" ? "<br><br>" : "")+"· "+relatedItem.title+" · "+wpStatus(relatedItem);
                }
            return info;
        }

        private function wpConfirm():void
        {
            if(wpData.length==0) return;
            wpDetails = true;
            wpFocusMessage = "";
            wpDraw();
            wpFocusSelected();
        }

        private function wpFocusSelected():void
        {
            if(!wpOpen || wpData.length==0) return;
            if(wpAcceptedRequestId<wpMinimumRequestId) return;
            var item:Object = wpData[wpIndex];
            if(item.state=="active" && item.hasPin)
                dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerFocusObjective",[wpQuestTag,uint(item.tag),wpRequestId]));
        }

        private function wpHandleInput(event:InputEvent):Boolean
        {
            if(!wpReady || event.handled || !IsLayer(LAYER_HUB) || m_blockNavigation || m_loadingState || m_userPinPanelShown) return false;
            var d:InputDetails=event.details;
            var down:Boolean=d.value==InputValue.KEY_DOWN;
            var up:Boolean=d.value==InputValue.KEY_UP;
            if(d.code==KeyCode.P || d.code==KeyCode.PAD_RIGHT_SHOULDER)
            {
                if(down){if(wpOpen) wpClose(); else wpShow();}
                event.handled=true;
                event.stopImmediatePropagation();
                return true;
            }
            if(!wpOpen) return false;
            var mouser:Boolean = InputManager.getInstance().gamepadType==EInputDeviceType.IDT_Switch2_Mouser;
            var nativeObjective:Boolean = d.code==KeyCode.G || (!mouser && d.code==KeyCode.PAD_RIGHT_TRIGGER) || (mouser && d.code==KeyCode.PAD_RIGHT_STICK_DOWN);
            if(d.code==KeyCode.F || d.code==KeyCode.PAD_LEFT_TRIGGER || nativeObjective)
            {
                wpClose();
                return false;
            }
            if(d.code==KeyCode.ESCAPE || d.code==KeyCode.PAD_B_CIRCLE)
            {
                if(up){if(wpDetails){wpDetails=false;wpDraw();}else wpClose();}
            }
            else if(d.code==KeyCode.ENTER || d.code==KeyCode.E || d.code==KeyCode.PAD_A_CROSS)
            {
                if(down && !wpDetails) wpConfirm();
            }
            else if(d.code==KeyCode.UP || d.code==KeyCode.W || d.code==KeyCode.PAD_DIGIT_UP)
            {
                if(down && wpDetails) (wpInfo["tfObjective"] as TextField).scrollV--;
                else if(down && wpData.length>0){wpIndex=(wpIndex+wpData.length-1)%wpData.length;wpFocusMessage="";wpDraw();}
            }
            else if(d.code==KeyCode.DOWN || d.code==KeyCode.S || d.code==KeyCode.PAD_DIGIT_DOWN)
            {
                if(down && wpDetails) (wpInfo["tfObjective"] as TextField).scrollV++;
                else if(down && wpData.length>0){wpIndex=(wpIndex+1)%wpData.length;wpFocusMessage="";wpDraw();}
            }
            // Panel owns controller input until Back. Prevent accidental native fast travel/quest changes.
            event.handled=true;
            event.stopImmediatePropagation();
            return true;
        }
