        // Native menu lists supply rendering, mouse, controller and keyboard input.
        // No reserved hotkey or load action is introduced by this section.
        private var mgSerial:int=0;
        private var mgRead:int=0;
        private var mgPending:Object=null;
        private var mgRows:Array=[];
        private var mgEntry:Object=null;
        private var mgActive:Boolean=false;
        private function mgText(key:String):String
        {return CommonUtils.getLocalization("the_traveler_management_"+key);}
        private function mgNode(id:String,label:String,children:Array=null):Object
        {return {id:"traveler.management."+id,label:label,listTitle:label,type:IGMActionType_MenuHolder,tag:0,subElements:children==null?[]:children,travelerManagement:true};}
        private function mgInit():void
        {
            dispatchEvent(new GameEvent(GameEvent.REGISTER,"planner.management",[mgReceive]));
            addEventListener(Event.ENTER_FRAME,mgFrame,false,0,true);
        }
        private function mgAppend(nativeEntries:Array):Array
        {
            mgCancel();
            if(nativeEntries==null)return nativeEntries;
            var rows:Array=nativeEntries.concat();
            // Reject a duplicate/foreign-owned ID rather than replacing any row.
            for(var i:int=0;i<rows.length;i++)if(rows[i]!=null && rows[i].id=="traveler.management.home")return rows;
            mgEntry=mgNode("home",CommonUtils.getLocalization("the_traveler_planner_planner"));
            rows.push(mgEntry);return rows;
        }
        private function mgCancel():void
        {
            var token:int=mgPending!=null?mgPending.token:mgRead;
            mgActive=false;mgPending=null;mgRead=0;mgRows=[];
            if(token>0)dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerManagementCancel",[token]));
        }
        private function mgRequest(kind:String,key:String="",value:String=""):void
        {
            if(mgPending!=null || mgSerial==2147483647)return;
            mgSerial++;
            var token:int=mgSerial;var started:int=getTimer();
            if(mgSerial!=token || mgPending!=null || started<0)return;
            mgPending={token:token,kind:kind,key:key,value:value,read:mgRead,view:mgTop(),started:started,sent:false};
        }
        private function mgTop():Object
        {
            if(previousContainers.length==0)return null;
            var top:Object=previousContainers[previousContainers.length-1];
            return top!=null && top.travelerManagement===true?top:null;
        }
        private function mgFrame(event:Event):void
        {
            if(!mgActive)return;
            if(mgTop()==null || !visible){mgCancel();return;}
            var request:Object=mgPending;
            if(request==null)return;
            var now:int=getTimer();
            if(mgPending!==request || !mgActive)return;
            if(request.view!==mgTop() || now<request.started || now-request.started>5000)
            {
                mgPending=null;mgRead=0;
                dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerManagementCancel",[request.token]));
                if(mgPending==null && mgActive && request.view===mgTop())mgShowMessage("unavailable");
                return;
            }
            if(request.sent===true)return;
            request.sent=true;
            if(request.kind=="read")dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerManagementRead",[request.token]));
            else dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerManagementApply",[request.token,request.read,request.key,request.value]));
        }
        private function mgShowMessage(key:String):void
        {
            var row:Object=mgNode("message",mgText(key));row.unavailable=true;
            var rows:Array=[row];
            if(key=="unavailable" || key=="apply_failed")
            {var retry:Object=mgNode("retry",mgText("retry"));retry.retry=true;rows.push(retry);}
            setListData(new DataProvider(rows));
        }
        private function mgOptions(key:String):Array
        {
            if(key=="route_detail_view")return ["automatic","overview","detailed"];
            if(key=="spoiler_knowledge_basis")return ["checkpoint","checkpoint_and_selected_archives"];
            if(key=="minimap_lookahead_visits")return ["1","2","3","4","5","6","7","8","9","10","11","12","13","14","15","16","17","18","19","20"];
            if(["map_planner_enabled","minimap_guidance_enabled","cutoff_alerts_enabled","history_tools_enabled","goal_tools_enabled","show_native_quest_direction","spoiler_protection_enabled"].indexOf(key)>=0)return ["false","true"];
            return [];
        }
        private function mgValue(key:String,value:String):String
        {return key=="minimap_lookahead_visits"?value:mgText("value_"+value);}
        private function mgSettings():Array
        {
            var result:Array=[];
            for(var i:int=0;i<mgRows.length;i++)
            {
                var source:Object=mgRows[i];var options:Array=mgOptions(source.key);
                if(options.length==0)continue;
                var choices:Array=[];
                for(var j:int=0;j<options.length;j++)
                {
                    var choice:Object=mgNode("set."+source.key+"."+options[j],(options[j]==source.value?"✓ ":"")+mgValue(source.key,options[j]));
                    choice.key=source.key;choice.value=options[j];choice.apply=true;choices.push(choice);
                }
                result.push(mgNode("field."+source.key,mgText(source.key)+": "+mgValue(source.key,source.value),choices));
            }
            return result;
        }
        private function mgHome():void
        {
            var unavailable:Object=mgNode("archives",mgText("archive_unavailable"));unavailable.unavailable=true;
            var settings:Object=mgNode("shared",mgText("shared_settings"),mgSettings());
            mgEntry.subElements=[settings,unavailable];
            setListData(new DataProvider(mgEntry.subElements));
        }
        private function mgReceive(data:Object):void
        {
            var request:Object=mgPending;
            if(!mgActive || mgTop()==null || request==null || request.view!==mgTop() || request.sent!==true || data==null)return;
            // Read foreign envelope properties once, then recheck owned state.
            var schema:Object=data.schemaVersion;var token:Object=data.requestId;
            var kind:Object=data.kind;var success:Object=data.success;
            if(schema!==1 || token!==request.token)return;
            if(request.kind=="apply")
            {
                var prior:Object=data.readRequestId;var key:Object=data.key;var durable:Object=data.durabilityVerified;
                if(kind!=="apply_shared_preference" || prior!==request.read || key!==request.key || typeof success!="boolean" || durable!==false)return;
                if(mgPending!==request || !mgActive || request.view!==mgTop())return;
                mgPending=null;mgRead=0;
                if(success!==true){mgShowMessage("apply_failed");return;}
                while(mgTop()!=null && mgTop()!==mgEntry)handleNavigateBack();
                if(!mgActive || mgPending!=null || mgTop()!==mgEntry)return;
                mgRequest("read");mgShowMessage("reading");return;
            }
            var archives:Object=data.archiveAvailable;var supplied:Object=data.rows;
            if(kind!=="shared_preferences" || success!==true || archives!==false || !(supplied is Array) || supplied.length!=11)return;
            var rows:Array=[];var seen:Object={};
            for(var i:int=0;i<11;i++)
            {
                var row:Object=supplied[i];
                if(row==null)return;
                var field:Object=row.key;var value:Object=row.value;var stored:Object=row.stored;
                if(typeof field!="string" || seen[field] || typeof value!="string" || typeof stored!="string" || value.length>128 || stored.length>128)return;
                if(mgOptions(field).indexOf(value)<0 && field!="world_route_mode")return;
                seen[field]=true;rows.push({key:field,value:value,stored:stored});
            }
            if(supplied.length!=11 || mgPending!==request || !mgActive || request.view!==mgTop())return;
            mgRows=rows;mgRead=request.token;mgPending=null;mgHome();
        }
        private function mgSelect(data:Object):Boolean
        {
            if(data==null || data.travelerManagement!==true)return false;
            if(data.unavailable===true || mgPending!=null)return true;
            if(data===mgEntry)
            {
                storeCurrentMenuState(data,false);mgActive=true;mgRequest("read");mgShowMessage("reading");
            }
            else if(data.retry===true)
            {
                while(mgTop()!=null && mgTop()!==mgEntry)handleNavigateBack();
                mgRequest("read");mgShowMessage("reading");
            }
            else if(data.apply===true)
            {
                if(mgRead<=0 || mgOptions(data.key).indexOf(data.value)<0)return true;
                mgRequest("apply",data.key,data.value);mgShowMessage("applying");
            }
            else
            {
                storeCurrentMenuState(data,false);setListData(new DataProvider(data.subElements));
            }
            mcInputFeedbackModule.appendButton(ACTION_USE,NavigationCode.GAMEPAD_A,KeyCode.E,"[[panel_button_common_select]]",true);
            mcInputFeedbackModule.appendButton(ACTION_CLOSE,NavigationCode.GAMEPAD_B,-1,"[[panel_mainmenu_back]]",true);
            return true;
        }
