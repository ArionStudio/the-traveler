        // Separate read-only pane. Static authored IDs never enter the manual
        // itinerary, journal-details reader, tracking or route publication.
        private var acEntry:MovieClip;
        private var acPanel:Sprite;
        private var acHeader:MovieClip;
        private var acInfo:MovieClip;
        private var acActionsRow:MovieClip;
        private var acRows:Array;
        private var acButtons:Array;
        private var acActive:Boolean;
        private var acOwner:String;
        private var acGeneration:int;
        private var acQuest:String;
        private var acOffset:int;
        private var acTotal:int;
        private var acIndex:int;
        private var acReturnOffset:int;
        private var acReturnIndex:int;
        private var acData:Array;
        private var acPending:Object;
        private var acQueued:Boolean;
        private var acStarted:int;
        private var acError:Boolean;
        private var acDirty:Boolean;
        private var acLanguage:String;
        private var acFocus:int;
        private var acHeld:Object;

        private function acInit():void
        {acRows=[];acButtons=[];acData=[];acHeld={};acOwner=acQuest=acLanguage="";acStarted=acFocus=-1;
            dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.authored.catalogue",[acReceive]));}
        private function acCurrent():Boolean
        {return acActive && wjUsable() && wjOwner===acOwner && wjGeneration===acGeneration;}
        private function acClose():void
        {
            acActive=false;acQueued=false;acPending=null;acData=[];acFocus=-1;
            if(acPanel!=null)acPanel.visible=false;
            if(wpPanel!=null)wpPanel.visible=wpOpen && IsLayer(LAYER_HUB) && !m_loadingState;
        }
        private function acOpen():void
        {
            if(!wjUsable() || acActive || wpDetails || rsActive || coActive || cpView!=null || scView!=null || piPreview!=null || wmMove!=null || wmDiscardConfirm || wmPendingCommand!=null || wmQueued!=null || wjOwner=="")return;
            wjCancelDetail();wjDetailWanted=wjWantFocus=false;cfReset(false);
            acActive=true;acOwner=wjOwner;acGeneration=wjGeneration;
            acQuest="";acReturnOffset=acReturnIndex=0;
            acRequest(0);
        }
        private function acRequest(offset:int):void
        {
            if(!acCurrent() || offset<0)return;
            acPending=null;acQueued=true;acOffset=offset;acIndex=0;acFocus=-1;
            acData=[];acTotal=0;acError=false;acDirty=true;
        }
        private function acBack():void
        {
            if(!acCurrent()){acClose();return;}
            if(acQuest!=""){acQuest="";acRequest(acReturnOffset);}
            else {acClose();wjRenderWanted=true;}
        }
        private function acOpenQuest():void
        {
            if(!acCurrent() || acQuest!="" || acPending!=null || acQueued || acIndex>=acData.length)return;
            acReturnOffset=acOffset;acReturnIndex=acIndex;
            acQuest=acData[acIndex].key;acRequest(0);
        }
        private function acEnvelopeRows(data:Object,intent:Object):Array
        {
            if(data.schemaVersion!==1 || data.scope!=="authored_design_metadata" || data.languageSource!=="native_localized_title_ids" ||
                data.requestId!==intent.token || data.context!==intent.context || data.questKey!==intent.questKey || data.offset!==intent.offset || data.limit!==16 ||
                data.success!==true || data.reason!=="" || !wjInteger(data.total,0) || data.total>(intent.questKey==""?452:59) ||
                intent.questKey=="" && data.total!==452 || typeof data.hasMore!="boolean" || !(data.rows is Array) || data.rows.length>16 ||
                data.offset>data.total || data.rows.length!==Math.min(16,data.total-data.offset) || data.hasMore!==(data.offset+data.rows.length<data.total))return null;
            var rows:Array=[];var seen:Object={};var previous:int=-1;
            for(var i:int=0;i<data.rows.length;i++)
            {
                var row:Object=data.rows[i];
                if(row==null || typeof row!="object" || row is Array || !wjInteger(row.ordinal,0) || row.ordinal>=3398 ||
                    typeof row.key!="string" || row.key.length<1 || row.key.length>128 || seen["$"+row.key]===true ||
                    typeof row.questKey!="string" || row.questKey.length<1 || row.questKey.length>96 ||
                    row.kind!==(intent.questKey==""?"quest":"objective") ||
                    intent.questKey=="" && (row.key!==row.questKey || row.ordinal!==data.offset+i) ||
                    intent.questKey!="" && (row.questKey!==intent.questKey || row.ordinal<452 || i>0 && row.ordinal!==previous+1) ||
                    typeof row.identityStatus!="string" || !wjInteger(row.titleStringId,0) || typeof row.title!="string" || row.title.length>4096 ||
                    typeof row.titleAvailable!="boolean" || row.titleAvailable!==(row.title!="") || row.titleStringId===0 && row.titleAvailable ||
                    typeof row.nativeFile!="string" || row.nativeFile.length>2048 || typeof row.nativeGuid!="string" || !/^(|[0-9a-f]{32})$/.test(row.nativeGuid) ||
                    typeof row.runtimeBindingAvailable!="boolean" || typeof row.nativeQuestId!="string" || typeof row.nativeObjectiveId!="string" ||
                    row.progress!=="unknown" || row.availability!=="unknown" || row.dependencyCoverage!=="unknown" || row.routeEligible!==false)return null;
                if(row.runtimeBindingAvailable)
                {
                    if(row.kind!=="objective" || row.identityStatus!=="native_objective" || row.nativeGuid=="" || row.nativeFile=="" ||
                        row.nativeQuestId.indexOf("quest:")!==0 || row.nativeQuestId.length<=6 || row.nativeQuestId.length>1030 ||
                        row.nativeObjectiveId.indexOf("journal:")!==0 || row.nativeObjectiveId.length<=8 || row.nativeObjectiveId.length>1032)return null;
                }
                else if(row.nativeQuestId!=="" || row.nativeObjectiveId!=="")return null;
                seen["$"+row.key]=true;previous=row.ordinal;
                rows.push({key:row.key,questKey:row.questKey,kind:row.kind,title:row.title,titleAvailable:row.titleAvailable,identityStatus:row.identityStatus});
            }
            return rows;
        }
        private function acReceive(data:Object):void
        {
            var intent:Object=acPending;
            if(intent==null || !acCurrent() || data==null || typeof data!="object" || data is Array || data.requestId!==intent.token || data.context!==intent.context)return;
            var rows:Array=acEnvelopeRows(data,intent);
            acPending=null;acStarted=-1;acDirty=true;
            if(rows==null){acData=[];acTotal=0;acError=true;return;}
            acData=rows;acTotal=int(data.total);acError=false;
            if(acQuest=="" && acOffset===acReturnOffset)acIndex=Math.min(acReturnIndex,Math.max(0,acData.length-1));
        }
        private function acFrame():void
        {
            if(acActive && !acCurrent()){acClose();return;}
            if(!wpPanel || !wpOpen)return;
            var language:String=wpText("authoredCatalogue");
            if(acEntry==null){acEntry=ndMakeAction(wpPanel,"authoredCatalogue");acEntry.addEventListener(MouseEvent.CLICK,acEntryClick,false,0,true);}
            if(language!==acLanguage)
            {
                acLanguage=language;ndSetAction(acEntry,"authoredCatalogue");acDirty=true;
                if(acActive)acRequest(acOffset);
            }
            acEntry.visible=!acActive && !wpDetails && !rsActive && !coActive && cpView==null && scView==null && piPreview==null && wmMove==null && wjOwner!="";
            if(acEntry.visible && wmActions!=null){acEntry.x=wmActions.x;acEntry.y=wmActions.y+wmActions["mcBackground"].height+6;}
            if(!acActive)return;
            wpPanel.visible=false;
            var now:int=getTimer();
            if(acPending!=null && (now<acStarted || now-acStarted>8000)){acPending=null;acError=true;acDirty=true;}
            if(acQueued && acPending==null)
            {
                acQueued=false;var token:int=wjNextNonce();
                if(token==0){acError=true;acDirty=true;}
                else
                {
                    acPending={token:token,context:acOwner+":g:"+acGeneration+":authored:"+token,questKey:acQuest,offset:acOffset};acStarted=now;
                    dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerRequestAuthoredCatalogue",[token,acPending.context,acQuest,acOffset,16]));
                }
            }
            if(acDirty)acDraw();
            if(acPanel!=null){acPanel.x=wpPanel.x;acPanel.y=wpPanel.y;acPanel.scaleX=wpPanel.scaleX;acPanel.scaleY=wpPanel.scaleY;acPanel.visible=acCurrent();}
        }
        private function acEntryClick(event:Event):void
        {event.stopImmediatePropagation();acOpen();}
        private function acVisibleActions():Array
        {
            var result:Array=[];
            if(acPending==null && !acQueued && !acError)
            {
                if(acOffset>0)result.push("previous");
                if(acOffset+acData.length<acTotal)result.push("next");
                if(acQuest=="" && acData.length>0)result.push("open");
            }
            if(acError)result.push("retry");
            result.push("back");return result;
        }
        private function acActivate(key:String):void
        {
            if(!acCurrent())return;
            if(acVisibleActions().indexOf(key)<0)return;
            if(key=="back")acBack();else if(key=="open")acOpenQuest();
            else if(key=="retry")acRequest(acOffset);
            else acRequest(Math.max(0,acOffset+(key=="previous"?-16:16)));
        }
        private function acClick(event:Event):void
        {
            event.stopImmediatePropagation();if(!acCurrent())return;
            var target:Object=event.currentTarget;
            if(acRows.indexOf(target)>=0){var i:int=int(acIndex/4)*4+acRows.indexOf(target);if(i<acData.length){acIndex=i;acFocus=-1;acDirty=true;}return;}
            for(i=0;i<acButtons.length;i++)if(acButtons[i]===target){acActivate(String(target["acKey"]));return;}
        }
        private function acDraw():void
        {
            if(!acCurrent())return;
            acDirty=false;
            if(acPanel==null)
            {
                acPanel=new Sprite();addChild(acPanel);
                acHeader=wpMakeRow();acPanel.addChild(acHeader);acHeader.validateNow();
                acInfo=wpMakeRow();acPanel.addChild(acInfo);acInfo.validateNow();
                for(var i:int=0;i<4;i++){var clip:MovieClip=wpMakeRow();acPanel.addChild(clip);clip.validateNow();clip.addEventListener(MouseEvent.CLICK,acClick,false,0,true);acRows.push(clip);}
                acActionsRow=wpMakeRow();acPanel.addChild(acActionsRow);acActionsRow.validateNow();acActionsRow["tfObjective"].visible=false;
                for(i=0;i<4;i++){var button:MovieClip=ndMakeAction(acActionsRow,"list");button.addEventListener(MouseEvent.CLICK,acClick,false,0,true);acButtons.push(button);}
            }
            wpSetText(acHeader,wmEscape(wpText("authoredCatalogue")),false,true,420,22,0xF6C34B,80);acHeader.y=0;
            var y:Number=acHeader["mcBackground"].height+6;
            var message:String=wpText(acError?"dataUnavailable":acPending!=null || acQueued?"readingJournal":"authoredReadOnly");
            if(acData.length>0)message+="<br>"+wmSubstitute("manualListRange",acOffset+int(acIndex/4)*4+1,Math.min(acOffset+int(acIndex/4)*4+4,acTotal),acTotal);
            wpSetText(acInfo,wmEscape(message).replace(/&lt;br&gt;/g,"<br>"),false,true,420,16,0xC5C0B5,120);acInfo.y=y;y+=acInfo["mcBackground"].height+6;
            for(i=0;i<4;i++)
            {
                var index:int=int(acIndex/4)*4+i;clip=acRows[i] as MovieClip;clip.visible=index<acData.length;
                if(!clip.visible)continue;
                var item:Object=acData[index];var title:String=item.titleAvailable===true?item.title:wpText("authoredUnknownTitle");
                wpSetText(clip,wmEscape(String(acOffset+index+1)+". "+title),acFocus<0 && index==acIndex,false,420,20,-1,108);clip.y=y;y+=clip["mcBackground"].height+6;
            }
            var actions:Array=acVisibleActions();if(acFocus>=actions.length)acFocus=actions.length-1;
            var labels:Object={previous:"authoredPreviousPage",next:"authoredNextPage",open:"authoredOpenQuest",retry:"authoredRetry",back:"list"};
            for(i=0;i<acButtons.length;i++){button=acButtons[i] as MovieClip;button.visible=i<actions.length;if(!button.visible)continue;button["acKey"]=actions[i];ndSetAction(button,String(labels[actions[i]]));button["mcSelection"].visible=acFocus==i;}
            ndLayoutActions(acButtons,acActionsRow);acActionsRow.y=y;
        }
        private function acHandleInput(event:InputEvent):Boolean
        {
            var d:InputDetails=event.details;var key:String="$"+d.code;
            var down:Boolean=d.value==InputValue.KEY_DOWN;var up:Boolean=d.value==InputValue.KEY_UP;
            if(acHeld[key]===true){if(up)delete acHeld[key];event.handled=true;event.stopImmediatePropagation();return true;}
            if(!acActive || wmNativeReservedInput(d.code))return false;
            if(!acCurrent()){acClose();event.handled=true;event.stopImmediatePropagation();return true;}
            var back:Boolean=d.code==KeyCode.ESCAPE || d.code==KeyCode.PAD_B_CIRCLE;
            var confirm:Boolean=d.code==KeyCode.ENTER || d.code==KeyCode.PAD_A_CROSS;
            var previous:Boolean=d.code==KeyCode.UP || d.code==KeyCode.PAD_DIGIT_UP;
            var next:Boolean=d.code==KeyCode.DOWN || d.code==KeyCode.PAD_DIGIT_DOWN;
            var left:Boolean=d.code==KeyCode.LEFT || d.code==KeyCode.PAD_DIGIT_LEFT;
            var right:Boolean=d.code==KeyCode.RIGHT || d.code==KeyCode.PAD_DIGIT_RIGHT;
            if((!down && !up) || (!back && !confirm && !previous && !next && !left && !right))return false;
            if(down)
            {
                acHeld[key]=true;var actions:Array=acVisibleActions();
                if(back)acBack();
                else if(left)acFocus=-1;
                else if(right)acFocus=0;
                else if(confirm){if(acFocus>=0)acActivate(actions[acFocus]);else acOpenQuest();}
                else if(acFocus>=0)acFocus=(acFocus+actions.length+(previous?-1:1))%actions.length;
                else if(acData.length>0)acIndex=(acIndex+acData.length+(previous?-1:1))%acData.length;
                acDirty=true;
            }
            event.handled=true;event.stopImmediatePropagation();return true;
        }
