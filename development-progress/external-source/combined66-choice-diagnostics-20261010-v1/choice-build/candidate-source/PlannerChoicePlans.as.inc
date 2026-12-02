        private var cpView:Object=null;
        private var cpPending:Object=null;
        private var cpCancel:Object=null;
        private var cpSerial:int=0;
        private var cpLifecycle:int=0;
        private var cpRead:int=0;
        private var cpSaved:Array=null;
        private var cpHeld:Object={};
        private var cpButtons:Array=[];
        private var cpEntry:MovieClip;
        private function cpInit():void
        {dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.choice.intents",[cpReceive]));addEventListener(Event.ENTER_FRAME,cpFrame,false,0,true);}
        private function cpText(key:String):String
        {return CommonUtils.getLocalization("the_traveler_choice_ui_"+key);}
        private function cpPack(plans:Array):String
        {
            var fields:Array=["1",String(plans.length)];var result:String="";
            for(var i:int=0;i<plans.length;i++){fields.push(plans[i].decisionId);fields.push(plans[i].optionId);}
            for(i=0;i<fields.length;i++)result+=String(fields[i]).length+":"+fields[i];return result;
        }
        private function cpParse(payload:Object):Array
        {
            if(typeof payload!="string" || payload.length>9000)return null;
            var text:String=String(payload);var fields:Array=[];var count:int=0;
            while(text.length>0 && fields.length<66)
            {
                var colon:int=text.indexOf(":");if(colon<1 || colon>4)return null;
                var digits:String=text.substr(0,colon);if(!/^(0|[1-9][0-9]*)$/.test(digits))return null;
                var length:int=int(digits);text=text.substr(colon+1);if(length>128 || length>text.length)return null;
                fields.push(text.substr(0,length));text=text.substr(length);
            }
            if(text!="" || fields.length<2 || fields[0]!=="1" || !/^(0|[1-9][0-9]*)$/.test(fields[1]))return null;
            if(fields[1].length>2)return null;count=int(fields[1]);if(count>32 || fields.length!==2+count*2)return null;
            var seen:Object={};var plans:Array=[];
            for(var i:int=0;i<count;i++)
            {var decision:String=fields[2+i*2];var option:String=fields[3+i*2];if(!/^[A-Za-z0-9_.:\-]+$/.test(decision) || !/^[A-Za-z0-9_.:\-]+$/.test(option) || seen["$"+decision]===true)return null;seen["$"+decision]=true;plans.push({decisionId:decision,optionId:option});}
            return plans;
        }
        private function cpCurrent(view:Object):Boolean
        {
            if(view==null || cpView!==view || ccState!==view.state || !wpOpen || !wjLive || stage==null)return false;
            if(view.state!=null)return ccCurrent(view.state) && cpView===view && ccState===view.state;
            var current:Object=wmAdapter.getView();
            return current.owner===view.owner && current.bindingGeneration===view.generation && current.known.requestId===view.request && current.known.context===view.context && current.known.fresh===true && cpView===view && ccState===null;
        }
        private function cpClose(restore:Boolean=true):Boolean
        {
            var view:Object=cpView;if(view==null)return false;
            if(cpPending!=null)cpCancel=cpPending;
            if(cpLifecycle<2147483647)cpLifecycle++;var lifecycle:int=cpLifecycle;
            cpPending=null;cpView=null;cpRead=0;cpSaved=null;
            for(var i:int=0;i<cpButtons.length;i++)cpButtons[i].visible=false;
            if(restore){wpDetails=view.details;wjRenderWanted=true;if(view.controller){var stamp:Object=cfCapture();if(cpLifecycle===lifecycle && cpView==null){cfZone="actions";cfAction="choicePlans";cfStamp=stamp;}}}
            return true;
        }
        private function cpOpen(controller:Boolean=false):Boolean
        {
            var state:Object=ccState;
            if(cpLifecycle>=2147483647 || cpView!=null || scView!=null || piPreview!=null || coActive || rsActive || wmMove!=null || wmQueued!=null || wmPendingCommand!=null || !wjUsable())return false;
            var scroll:int=(wpInfo["tfObjective"] as TextField).scrollV;
            var current:Object=wmAdapter.getView();
            if(current.known.fresh!==true || (state!=null && !ccCurrent(state)) || ccState!==state || cpView!=null)return false;
            cpLifecycle++;cpView={state:state,details:wpDetails,scroll:scroll,controller:controller,index:0,expanded:false,message:state!=null?"loading":"unavailable",revision:state!=null?state.revision:0,owner:current.owner,generation:current.bindingGeneration,request:current.known.requestId,context:current.known.context};
            wpDetails=true;cpSaved=null;cpRead=0;cfReset(false);if(state!=null)cpQueue("read",null);wjRenderWanted=true;return true;
        }
        private function cpQueue(kind:String,payload:Object):Boolean
        {
            var view:Object=cpView;if(cpPending!=null || cpSerial>=2147483647 || !cpCurrent(view) || view.state==null)return false;
            cpSerial++;var token:int=cpSerial;var started:int=getTimer();
            if(!cpCurrent(view) || cpSerial!==token || cpPending!=null)return false;
            cpPending={token:token,kind:kind,owner:view.state.live.owner,generation:view.state.live.bindingGeneration,load:view.state.loadSerial,revision:view.state.checkpointRevision,read:cpRead,payload:payload,started:started,sent:false,view:view,choiceRevision:view.state.revision};return true;
        }
        private function cpFrame(event:Event):void
        {
            var cancel:Object=cpCancel;cpCancel=null;
            if(cancel!=null)dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerCancelChoiceIntents",[cancel.token,cancel.owner,cancel.generation]));
            var view:Object=cpView;if(view==null)return;
            if(!cpCurrent(view)){if(cpView===view)cpClose();return;}
            var pending:Object=cpPending;if(pending==null)return;
            var now:int=getTimer();
            if(cpPending!==pending || !cpCurrent(view) || cpPending!==pending)return;
            if(now<pending.started || now-pending.started>5000){cpCancel=pending;cpPending=null;cpRead=0;view.message="failed";wjRenderWanted=true;return;}
            if(pending.sent!==true)
            {
                pending.sent=true;
                if(pending.kind=="read")dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerReadChoiceIntents",[pending.token,pending.owner,pending.generation]));
                else dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerApplyChoiceIntents",[pending.token,pending.owner,pending.generation,pending.read,pending.load,pending.revision,pending.payload]));
            }
        }
        private function cpRestore(plans:Array,state:Object):void
        {
            var serial:int=ccSerial;if(serial>=2147483647 || !ccCurrent(state) || ccSerial!==serial)return;
            var accepted:Array=[];
            for(var i:int=0;i<plans.length;i++)for(var j:int=0;j<state.definitions.decisions.length;j++)if(plans[i].decisionId===state.definitions.decisions[j].id)
                for(var k:int=0;k<state.definitions.decisions[j].options.length;k++)if(plans[i].optionId===state.definitions.decisions[j].options[k].id)accepted.push({decisionId:plans[i].decisionId,optionId:plans[i].optionId});
            ccSerial++;state.revision=ccSerial;state.plans=accepted;ccRemember={owner:state.live.owner,bindingGeneration:state.live.bindingGeneration,loadSerial:state.loadSerial,plans:accepted};ccReplan(state);
        }
        private function cpReceive(data:Object):void
        {
            var pending:Object=cpPending;var view:Object=cpView;
            if(pending==null || pending.sent!==true || data==null || data is Array || !cpCurrent(view))return;
            var token:Object=data.requestId;var owner:Object=data.owner;var generation:Object=data.bindingGeneration;
            if(token!==pending.token || owner!==pending.owner || generation!==pending.generation)return;
            var schema:Object=data.schemaVersion;var kind:Object=data.kind;var success:Object=data.success;var applied:Object=data.applied;
            var reason:Object=data.reason;var load:Object=data.checkpointLoadSerial;var revision:Object=data.checkpointRevision;var payload:Object=data.payload;
            var plans:Array=cpParse(payload);var now:int=getTimer();
            if(cpPending!==pending || !cpCurrent(view) || cpPending!==pending)return;
            if(view.state.revision!==pending.choiceRevision || ccSerial>=2147483647){cpCancel=pending;cpPending=null;cpRead=0;view.message="failed";wjRenderWanted=true;return;}
            var valid:Boolean=schema===1 && kind===pending.kind && typeof success=="boolean" && typeof applied=="boolean" && typeof reason=="string" && reason.length<=96 && epInt(load,1,2147483647) && epInt(revision,0,2147483647) && now>=pending.started && now-pending.started<=5000;
            if(success)valid=valid && reason==="" && plans!=null && load===pending.load && revision===pending.revision+(kind==="apply"?1:0) && applied===(kind==="apply") && (kind!=="apply" || payload===pending.payload);
            if(!valid || !success){cpCancel=pending;cpPending=null;cpRead=0;view.message="failed";wjRenderWanted=true;return;}
            cpPending=null;
            if(kind==="read")
            {cpSaved=plans;cpRead=int(token);cpRestore(plans,view.state);view.revision=view.state.revision;view.message="scope";wjRenderWanted=true;}
            else
            {
                // The checkpoint CAS has advanced. Retire policy authority and
                // require a new projection before another edit or live guidance.
                var result:Object=ccPlan(pending.decision,pending.option,pending.expected);
                if(result.applied!==true){cpClose();rpCancel();return;}
                cpClose();dfCheckpointObserved(int(load),int(revision),true);rpCancel();
                if(rpLastToken<2147483647)RequestTravelerRouteCandidatePolicy(rpLastToken+1,wmTab=="selected");
            }
        }
        private function cpOptions(view:Object):Array
        {
            var rows:Array=[];if(!cpCurrent(view) || view.state==null)return rows;
            for(var i:int=0;i<view.state.definitions.decisions.length;i++)
            {var decision:Object=view.state.definitions.decisions[i];for(var j:int=0;j<decision.options.length;j++)rows.push({decision:decision,option:decision.options[j],decisionIndex:i,optionIndex:j});}
            return rows;
        }
        private function cpApply(clear:Boolean=false):Boolean
        {
            var view:Object=cpView;if(cpPending!=null || cpRead<=0 || cpSaved==null || !cpCurrent(view))return false;
            var rows:Array=cpOptions(view);if(view.index<0 || view.index>=rows.length)return false;
            var row:Object=rows[view.index];
            if(view.revision!==view.state.revision || !cpCurrent(view))return false;
            view.message="loading";
            // Preserve hidden saved intents when editing one reviewed decision.
            var plans:Array=[];for(var i:int=0;i<cpSaved.length;i++)if(cpSaved[i].decisionId!==row.decision.id)plans.push(cpSaved[i]);
            if(!clear)plans.push({decisionId:row.decision.id,optionId:row.option.id});
            if(!cpQueue("apply",cpPack(plans)))return false;
            cpPending.decision=row.decision.id;cpPending.option=clear?null:row.option.id;cpPending.expected=view.revision;return true;
        }
        private function cpStep(direction:int):void
        {var view:Object=cpView;if(cpPending!=null || !cpCurrent(view))return;var rows:Array=cpOptions(view);if(rows.length>0){view.index=(view.index+rows.length+direction)%rows.length;view.expanded=false;wjRenderWanted=true;}}
        private function cpInfo(original:String):String
        {
            var view:Object=cpView;if(view==null || !cpCurrent(view))return original;
            var result:String=wmEscape(cpText("title"))+"<br><br>"+wmEscape(cpText(view.message));var rows:Array=cpOptions(view);
            if(cpView!==view)return original;
            if(rows.length==0)return result+"<br><br>"+wmEscape(cpText("unavailable"));
            var row:Object=rows[view.index];var option:Object=row.option;
            result+="<br><br>"+wmEscape(cpText("decision"))+" "+(row.decisionIndex+1)+" · "+wmEscape(cpText("option"))+" "+(row.optionIndex+1);
            var plannedIndex:int=-1;var actualIndex:int=-1;
            for(var optionIndex:int=0;optionIndex<row.decision.options.length;optionIndex++)
            {
                var optionId:String=row.decision.options[optionIndex].id;
                if(row.decision.actual!=null && row.decision.actual.optionId===optionId)actualIndex=optionIndex;
                for(var planIndex:int=0;planIndex<view.state.plans.length;planIndex++)
                    if(view.state.plans[planIndex].decisionId===row.decision.id && view.state.plans[planIndex].optionId===optionId)plannedIndex=optionIndex;
            }
            result+="<br>"+wmEscape(cpText(plannedIndex<0?"notPlanned":"planned"))+(plannedIndex<0?"":" "+(plannedIndex+1));
            if(actualIndex>=0)result+="<br>"+wmEscape(cpText("actual"))+" "+(actualIndex+1);
            if(actualIndex>=0 && plannedIndex>=0 && actualIndex!==plannedIndex)result+="<br>"+wmEscape(cpText("actualWins"));
            result+="<br>"+wmEscape(cpText("partial"));
            for(var i:int=0;i<option.practicalEffects.length;i++)result+="<br>"+wmEscape(CommonUtils.getLocalization(option.practicalEffects[i].textKey));
            result+="<br><br>"+wmEscape(cpText("intentOnly"));
            if(view.expanded)result+="<br><br>"+wmEscape(cpText("storyUnavailable"));
            return result;
        }
        private function cpActivate(key:String):void
        {
            if(key=="choicePlans"){cpOpen(true);return;}
            if(key=="choiceBack"){var view:Object=cpView;var lifecycle:int=cpLifecycle;if(cpClose() && view!=null && cpView==null && cpLifecycle===lifecycle+1){wpDraw();if(cpView==null && cpLifecycle===lifecycle+1)(wpInfo["tfObjective"] as TextField).scrollV=view.scroll;}return;}
            if(key=="choicePrevious")cpStep(-1);else if(key=="choiceNext")cpStep(1);else if(key=="choiceApply")cpApply();else if(key=="choiceClear")cpApply(true);
            else if(key=="choiceStory" && cpPending==null && cpCurrent(cpView)){cpView.expanded=!cpView.expanded;wjRenderWanted=true;}
        }
        private function cpActions():Array
        {
            var rows:Array=[];var keys:Array=["choicePrevious","choiceNext","choiceApply","choiceClear","choiceStory","choiceBack"];
            for(var i:int=0;i<cpButtons.length;i++)if(cpButtons[i].visible && cpButtons[i]["enabled"]!==false)rows.push({key:keys[i],button:cpButtons[i],label:"list",labelText:cpText(["previous","next","apply","clear","story","back"][i])});return rows;
        }
        private function cpClick(event:Event):void
        {event.stopImmediatePropagation();if(event.currentTarget===cpEntry){cpOpen(false);return;}var keys:Array=["choicePrevious","choiceNext","choiceApply","choiceClear","choiceStory","choiceBack"];for(var i:int=0;i<cpButtons.length;i++)if(event.currentTarget===cpButtons[i]){cpActivate(keys[i]);return;}}
        private function cpLabel(button:MovieClip,key:String):void
        {
            wpSetText(button,wmEscape(cpText(key)),false,false,388,18,-1,90);
            var width:Number=Math.min(388,Math.max(88,Math.ceil(Number(button["tfObjective"].textWidth))+36));
            button["mcBackground"].x=width;button["ndActionWidth"]=width;
            wpSetText(button,wmEscape(cpText(key)),false,false,width,18,-1,90);
        }
        private function cpLayout(buttons:Array):void
        {var visible:Array=[];for(var i:int=0;i<buttons.length;i++)if(buttons[i]!=null && buttons[i].visible)visible.push(buttons[i]);ndLayoutActions(visible,wmActions);}
        private function cpDraw():void
        {
            if(!wpPanel || !wpOpen)return;
            if(cpEntry==null){cpEntry=ndMakeAction(wmActions,"list");cpEntry.addEventListener(MouseEvent.CLICK,cpClick,false,0,true);}
            cpEntry.visible=cpView==null && scView==null && !rsActive && !coActive && wmMove==null && piPreview==null && wjUsable();
            if(cpEntry.visible){cpLabel(cpEntry,"title");cpLayout([wmMemberButton,wmBeginButton,wmUpButton,wmDownButton,piButton,qaButton,ndNextButton,ndFollowButton,dfManualButton,dfLevelButton,dfRestoreButton,dfRefreshButton,rcRefreshButton,rcExpandButton,scButton,cpEntry]);wmActions.visible=true;}
            var view:Object=cpView;if(view==null)return;
            if(!cpCurrent(view)){if(cpView===view)cpClose();return;}
            var labels:Array=["previous","next","apply","clear","story","back"];
            if(cpButtons.length==0)for(var i:int=0;i<labels.length;i++){var button:MovieClip=ndMakeAction(wmActions,"list");button.addEventListener(MouseEvent.CLICK,cpClick,false,0,true);cpButtons.push(button);}
            var siblings:Array=[ndNextButton,ndFollowButton,dfManualButton,dfLevelButton,dfRestoreButton,dfRefreshButton,rcRefreshButton,rcExpandButton,scButton,piButton,qaButton,wmMemberButton,wmBeginButton,wmUpButton,wmDownButton];
            for(i=0;i<siblings.length;i++)if(siblings[i]!=null)siblings[i].visible=false;
            var choices:Boolean=cpOptions(view).length>0;if(cpView!==view)return;
            for(i=0;i<cpButtons.length;i++){cpButtons[i].visible=i==5 || choices;cpButtons[i]["enabled"]=i==5 || cpPending==null && (i!=2 && i!=3 || cpRead>0);cpLabel(cpButtons[i],labels[i]);}
            cpLayout(cpButtons);wmActions.visible=true;
        }
        private function cpHandleInput(event:InputEvent):Boolean
        {
            var d:InputDetails=event.details;var key:String="$"+d.code;var up:Boolean=d.value==InputValue.KEY_UP;var down:Boolean=d.value==InputValue.KEY_DOWN;
            if(cpHeld[key]===true){if(up)delete cpHeld[key];event.handled=true;event.stopImmediatePropagation();return true;}
            if(cpView==null || wmNativeReservedInput(d.code))return false;
            var view:Object=cpView;if(!cpCurrent(view)){if(cpView===view)cpClose();event.handled=true;event.stopImmediatePropagation();return true;}
            var back:Boolean=d.code==KeyCode.ESCAPE || d.code==KeyCode.PAD_B_CIRCLE;
            var previous:Boolean=d.code==KeyCode.UP || d.code==KeyCode.PAD_DIGIT_UP;var next:Boolean=d.code==KeyCode.DOWN || d.code==KeyCode.PAD_DIGIT_DOWN;
            if(!back && !previous && !next)return false;
            if(!back && cfZone=="actions")return false;
            if(down){cpHeld[key]=true;if(back)cpActivate("choiceBack");else dsScroll(previous?-1:1);}
            event.handled=true;event.stopImmediatePropagation();return true;
        }
