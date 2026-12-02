        // Native menu navigation owns all keys. Presets copy preferences only.
        private var psSerial:int=0;
        private var psRead:int=0;
        private var psHead:String="";
        private var psActive:Boolean=false;
        private var psPending:Object=null;
        private var psEntry:Object=null;
        private var psRows:Array=[];
        private var psCurrent:Object=null;
        private var psDraft:Object=null;
        private var psCancels:Array=[];
        private var psRender:Object=null;
        private function psText(key:String):String
        {return CommonUtils.getLocalization("the_traveler_presets_"+key);}
        private function psNode(id:String,label:String,action:String=""):Object
        {
            var row:Object=mgNode("presets."+id,lbPlain(label));row.travelerPreset=true;row.action=action;row.read=psRead;row.head=psHead;return row;
        }
        private function psInit():void
        {dispatchEvent(new GameEvent(GameEvent.REGISTER,"planner.presets",[psReceive]));addEventListener(Event.ENTER_FRAME,psFrame,false,0,true);}
        private function psTop():Object
        {
            if(previousContainers.length==0)return null;
            var top:Object=previousContainers[previousContainers.length-1];return top!=null && top.travelerPreset===true?top:null;
        }
        private function psCancel():void
        {
            if(psActive)teClose();
            var token:int=psPending!=null?psPending.token:psSerial;
            if(psActive && token>0 && psCancels.length<8)psCancels.push(token);
            psActive=false;psRead=0;psHead="";psRows=[];psCurrent=null;psDraft=null;psPending=null;psRender=null;
        }
        private function psRequest(kind:String):Boolean
        {
            if(!psActive || psPending!=null || psTop()==null || psSerial==2147483647)return false;
            if(kind!="read" && (psRead<=0 || psHead=="" || psDraft==null))return false;
            var view:Object=psTop();var started:int=getTimer();if(started<0)return false;
            psSerial++;
            psPending={token:psSerial,kind:kind,read:psRead,head:psHead,view:view,started:started,sent:false,id:psDraft==null?"":psDraft.id,label:psDraft==null?"":psDraft.label};
            return true;
        }
        private function psMessage(label:String,retry:Boolean=false):void
        {
            var rows:Array=[psNode("message",label)];
            if(retry)rows.push(psNode("retry",mgText("retry"),"retry"));
            setListData(new DataProvider(rows));
        }
        private function psFrame(event:Event):void
        {
            var cancels:Array=psCancels;psCancels=[];
            for(var i:int=0;i<cancels.length;i++)dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerPresetCancel",[cancels[i]]));
            if(!psActive)return;
            if(!visible || psTop()==null){psCancel();return;}
            var render:Object=psRender;
            if(render!=null)
            {
                psRender=null;
                if(render.serial!=psSerial || render.view!==psTop())return;
                if(render.kind=="detail")psDetail();
                else
                {
                    while(psTop()!=null && psTop()!==psEntry)handleNavigateBack();
                    if(psActive && psTop()===psEntry && psPending==null){psRequest("read");psMessage(mgText("reading"));}
                }
                return;
            }
            var request:Object=psPending;if(request==null)return;
            var now:int=getTimer();if(psPending!==request || !psActive)return;
            if(request.view!==psTop() || now<request.started || now-request.started>30000)
            {
                psPending=null;psRead=0;psHead="";psDraft=null;
                if(psCancels.length<8)psCancels.push(request.token);
                if(request.view===psTop())psMessage(mgText("unavailable"),true);return;
            }
            if(request.sent===true)return;request.sent=true;
            if(request.kind=="read")dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerPresetRead",[request.token]));
            else if(request.kind=="text")dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerPresetEdit",[request.token,request.read,request.head,request.label]));
            else dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerPresetCommit",[request.token,request.read,request.head,request.kind,request.id,request.label,true]));
        }
        private function psShared(payload:String):Array
        {
            if(payload.length>1024)return null;
            var values:Array=[];
            for(var i:int=0;i<12;i++)
            {
                var colon:int=payload.indexOf(":");if(colon<1 || colon>3)return null;
                var field:String=payload.substr(0,colon);var length:int=int(field);
                if(String(length)!=field || length<1 || length>128 || payload.length<colon+1+length)return null;
                values.push(payload.substr(colon+1,length));payload=payload.substr(colon+1+length);
            }
            return payload==""?values:null;
        }
        private function psRun(payload:String):Array
        {
            if(payload.length>96)return null;var values:Array=payload.split("|");if(values.length!=11)return null;
            var limits:Array=[1,100,2,1000000,3,1,1,1,1,1,1];
            for(var i:int=0;i<11;i++)if(String(int(values[i]))!=values[i] || int(values[i])<0 || int(values[i])>limits[i])return null;
            if(values[2]=="1" && values[3]=="0")return null;return values;
        }
        private function psHome():void
        {
            var rows:Array=[psNode("scope",psText("scope")),psNode("save",psText("save_current"),"new"),psNode("copy_unavailable",psText("copy_unavailable"))];
            for(var i:int=0;i<psRows.length;i++){var row:Object=psNode(psRows[i].id,psRows[i].label,"open");row.presetId=psRows[i].id;rows.push(row);}
            setListData(new DataProvider(rows));
        }
        private function psPreview(run:Boolean,source:Object):Array
        {
            var rows:Array=[];var values:Array=run?psRun(source.run):psShared(source.shared);if(values==null)return rows;
            var keys:Array=run?["respectLevels","levelMargin","fastTravelMode","fastTravelThresholdMetres","ordinaryTravelMode","allowBoatShortcuts","preserveDestination","allowMeditation","includeRevealedLocations","informationScope","manualOrdering"]:["map_planner_enabled","minimap_guidance_enabled","cutoff_alerts_enabled","history_tools_enabled","goal_tools_enabled","show_native_quest_direction","route_detail_view","world_route_mode","world_route_remembered_mode","spoiler_protection_enabled","spoiler_knowledge_basis","minimap_lookahead_visits"];
            for(var i:int=0;i<keys.length;i++)
            {
                var label:String=run?CommonUtils.getLocalization("the_traveler_planner_runSetting"+keys[i]):i==7||i==8?psText(keys[i]):mgText(keys[i]);
                var value:String=String(values[i]);
                if(run)
                {
                    if([0,5,6,7,8,10].indexOf(i)>=0)value=CommonUtils.getLocalization("the_traveler_planner_"+(value=="1"?"runSettingsOn":"runSettingsOff"));
                    else if(i==2)value=CommonUtils.getLocalization("the_traveler_planner_"+["runSettingsEnabled","runSettingsThresholdMode","runSettingsDisabled"][int(value)]);
                    else if(i==4)value=CommonUtils.getLocalization("the_traveler_planner_"+["runSettingsFastest","runSettingsCurrent","runSettingsHorse","runSettingsFoot"][int(value)]);
                    else if(i==9)value=CommonUtils.getLocalization("the_traveler_planner_"+["runSettingsNatural","runSettingsFull"][int(value)]);
                }
                else value=i==7||i==8?psText("value_"+value):mgValue(keys[i],value);
                rows.push(psNode("preview."+keys[i],label+": "+value));
            }
            return rows;
        }
        private function psDetail():void
        {
            if(psDraft==null)return;
            var rows:Array=[psNode("scope",psText("scope")),psNode("name",psText("name")+": "+psDraft.label,"name")];
            var shared:Object=psNode("shared_preview",psText("shared_scope"),"preview_shared");rows.push(shared);
            if(psDraft.run!="")rows.push(psNode("run_preview",psText("run_scope"),"preview_run"));
            if(psDraft.id=="")rows.push(psNode("save",psText("save"),"save_confirm"));
            else
            {
                if(psCurrent!=null && psCurrent.run!="" && psDraft.run!="")rows.push(psNode("apply_run",psText("apply_run"),"apply_run_confirm"));
                rows.push(psNode("apply_shared",psText("apply_shared"),"apply_shared_confirm"));
                if(psDraft.label!=psDraft.originalLabel)rows.push(psNode("rename",psText("rename"),"rename_confirm"));
                rows.push(psNode("delete",psText("delete"),"delete_confirm"));
            }
            setListData(new DataProvider(rows));
        }
        private function psKeyboard():Boolean
        {
            if(psDraft==null || teContext!=null)return false;
            if(InputManager.getInstance().isGamepad())return psRequest("text");
            var draft:Object=psDraft;var view:Object=psTop();var read:int=psRead;var serial:int=psSerial;
            var current:Function=function():Boolean{return psActive && visible && psDraft===draft && psTop()===view && psRead==read && psSerial==serial && psPending==null;};
            var accept:Function=function(text:String):void{if(current()){draft.label=text;psRender={serial:serial,view:view,kind:"detail"};}};
            return teOpen(psText("name"),draft.label,96,false,new TextFormat("$NormalFont",24,0xddd5c1),accept,current,lbText("apply"),lbText("back"));
        }
        private function psReceive(data:Object):void
        {
            var request:Object=psPending;
            if(!psActive || request==null || request.sent!==true || request.view!==psTop() || data==null)return;
            var schema:Object=data.schemaVersion;var token:Object=data.requestId;var kind:Object=data.kind;var success:Object=data.success;var applied:Object=data.applied;var reason:Object=data.reason;var durable:Object=data.durabilityVerified;
            if(schema!==1 || token!==request.token || kind!==request.kind || typeof success!="boolean" || typeof applied!="boolean" || typeof reason!="string" || reason.length>96 || durable!==false)return;
            if(kind=="text")
            {
                var text:Object=data.text;if(typeof text!="string" || text.length>96 || text.indexOf("\n")>=0 || text.indexOf("\r")>=0)return;
                if(psPending!==request || !psActive || request.view!==psTop())return;
                psPending=null;if(success && text!="" && psDraft!=null)psDraft.label=text;
                psRender={serial:psSerial,view:request.view,kind:"detail"};return;
            }
            if(kind!="read")
            {
                if(psPending!==request || !psActive || request.view!==psTop())return;
                psPending=null;psRead=0;psHead="";psDraft=null;
                if(!success || !applied){psMessage(reason=="duplicate_name"?psText("duplicate_name"):psText("failed"),true);return;}
                psMessage(psText("saved"));psRender={serial:psSerial,view:request.view,kind:"refresh"};return;
            }
            var head:Object=data.head;var run:Object=data.currentRun;var shared:Object=data.currentShared;var supplied:Object=data.rows;var sources:Object=data.runSourcesAvailable;
            if(!success)
            {
                if(psPending!==request || !psActive || request.view!==psTop())return;
                psPending=null;psRead=0;psMessage(mgText("unavailable"),true);return;
            }
            if(applied || reason!="" || sources!==false || typeof head!="string" || head.length>40 || typeof run!="string" || (run!="" && psRun(run)==null) || typeof shared!="string" || psShared(shared)==null || !(supplied is Array) || supplied.length>32)return;
            var rows:Array=[];var seen:Object={};
            for(var i:int=0;i<supplied.length;i++)
            {
                var source:Object=supplied[i];if(source==null)return;
                var id:Object=source.id;var label:Object=source.label;var ownRun:Object=source.run;var ownShared:Object=source.shared;
                if(typeof id!="string" || !/^preset:[1-9][0-9]{0,9}$/.test(id) || seen[id] || typeof label!="string" || label.length==0 || label.length>96 || typeof ownRun!="string" || (ownRun!="" && psRun(ownRun)==null) || typeof ownShared!="string" || psShared(ownShared)==null)return;
                seen[id]=true;rows.push({id:id,label:label,run:ownRun,shared:ownShared});
            }
            if(psPending!==request || !psActive || request.view!==psTop())return;
            psPending=null;psRead=request.token;psHead=head;psRows=rows;psCurrent={run:run,shared:shared};psDraft=null;psHome();
        }
        private function psSelect(data:Object):Boolean
        {
            if(data==null || data.travelerPreset!==true)return false;
            if(psPending!=null || teContext!=null)return true;
            if(data===psEntry)
            {storeCurrentMenuState(data,false);psActive=true;psRequest("read");psMessage(mgText("reading"));return true;}
            if(!psActive || psTop()==null)return true;
            if(data.action=="retry"){psRender={serial:psSerial,view:psTop(),kind:"refresh"};return true;}
            if(data.read!=psRead || data.head!=psHead || psRead<=0)return true;
            if(data.action=="new" || data.action=="open")
            {
                var source:Object=psCurrent;
                if(data.action=="open")
                {source=null;for(var i:int=0;i<psRows.length;i++)if(psRows[i].id==data.presetId)source=psRows[i];}
                if(source==null)return true;
                psDraft={id:data.action=="new"?"":source.id,label:data.action=="new"?"":source.label,originalLabel:data.action=="new"?"":source.label,run:source.run,shared:source.shared};
                storeCurrentMenuState(data,false);psDetail();return true;
            }
            if(psDraft==null)return true;
            var action:String=data.action;
            if(action=="name"){psKeyboard();return true;}
            if(action=="preview_run" || action=="preview_shared")
            {storeCurrentMenuState(data,false);setListData(new DataProvider(psPreview(action=="preview_run",psDraft)));return true;}
            if(action.indexOf("_confirm")>0)
            {
                var operation:String=action.substr(0,action.length-8);
                if(["save","rename"].indexOf(operation)>=0 && (psDraft.label.length==0 || psDraft.label.length>96))return true;
                var rows:Array=[psNode("confirm_info",psText(operation+"_confirm"))];
                if(operation=="apply_run" || operation=="apply_shared")rows=rows.concat(psPreview(operation=="apply_run",psDraft));
                rows.push(psNode("confirm",operation=="delete"?psText("delete"):lbText("apply"),operation));
                storeCurrentMenuState(data,false);setListData(new DataProvider(rows));return true;
            }
            if(["save","rename","delete","apply_run","apply_shared"].indexOf(action)>=0)
            {if(psRequest(action))psMessage(mgText("applying"));return true;}
            return true;
        }
