        // Native menu list/stack supplies controller, keyboard and pointer focus.
        private var boSerial:int=0;
        private var boPending:Object=null;
        private var boDraft:Object=null;
        private var boEntry:Object=null;
        private var boQueryWanted:Boolean=false;
        private var boRender:String="";
        private var boCancels:Array=[];
        private var boHelpView:Object=null;
        private var boHelpPanel:Sprite;
        private var boHelpField:TextField;
        private function boText(key:String):String {return CommonUtils.getLocalization("the_traveler_setup_"+key);}
        private function boNode(id:String,label:String,action:String=""):Object
        {var row:Object=mgNode("setup."+id,lbPlain(label));row.travelerSetup=true;row.setupDraft=boDraft;row.action=action;return row;}
        private function boTop():Object
        {if(previousContainers.length==0)return null;var row:Object=previousContainers[previousContainers.length-1];return row!=null && row.travelerSetup===true?row:null;}
        private function boInit():void
        {dispatchEvent(new GameEvent(GameEvent.REGISTER,"planner.setup",[boReceive]));addEventListener(Event.ENTER_FRAME,boFrame,false,0,true);}
        private function boCancel():void
        {
            var token:int=boPending!=null?boPending.token:boDraft!=null?boDraft.read:0;
            boSerial++;boPending=null;boDraft=null;boEntry=null;boRender="";boQueryWanted=false;
            if(token>0 && boCancels.length<8)boCancels.push(token);
            boHelpClose();
        }
        private function boRequest(kind:String):Boolean
        {
            if(boPending!=null)return false;
            var draft:Object=boDraft;var view:Object=boTop();var serial:int=boSerial;
            if(kind=="start" && (draft==null || view==null || psRun(draft.run.join("|"))==null || psShared(boPackShared(draft.shared))==null))return false;
            var started:int=getTimer();var current:Object=boTop();
            if(boSerial!==serial || boPending!=null || boDraft!==draft || view!==current || started<0)return false;
            var token:int=Math.max(boSerial,psSerial)+1;if(token<=0 || token>=2147483647)return false;
            boSerial=token;psSerial=token;
            boPending={token:token,kind:kind,view:view,started:started,sent:false,draft:draft};return true;
        }
        private function boFrame(event:Event):void
        {
            var cancels:Array=boCancels;boCancels=[];
            for(var i:int=0;i<cancels.length;i++)dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerSetupCancel",[cancels[i]]));
            boHelpDraw();
            if(!visible)return;
            if(boDraft!=null && boTop()==null && boRender!="open"){boCancel();return;}
            if(boRender!="")
            {
                var render:String=boRender;boRender="";
                if(render=="open" && boDraft!=null && boEntry!=null && boTop()==null){storeCurrentMenuState(boEntry,false);boHome();}
                else if(render=="home" || render=="done" || render=="retry"){if(boUnwind(render!="home") && render=="retry")boQueryWanted=true;}
                return;
            }
            if(boQueryWanted && boPending==null && boDraft==null && previousContainers.length==0)
            {boQueryWanted=false;boRequest("read");}
            var request:Object=boPending;if(request==null)return;
            var now:int=getTimer();var current:Object=boTop();
            if(boPending!==request)return;
            if(request.view!==current || now<request.started || now-request.started>5000){boCancel();return;}
            if(request.sent===true)return;request.sent=true;
            if(request.kind=="read")dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerSetupRead",[request.token]));
            else
            {
                var draft:Object=request.draft;
                if(boDraft!==draft)return;
                dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerSetupStart",[request.token,draft.read,draft.load,draft.revision,draft.run.join("|"),boPackShared(draft.shared)]));
            }
        }
        private function boUnwind(done:Boolean):Boolean
        {
            var draft:Object=boDraft;var serial:int=boSerial;var entry:Object=boEntry;
            for(var i:int=0;i<8;i++)
            {
                var view:Object=boTop();
                if(boSerial!==serial || boDraft!==draft || boEntry!==entry)return false;
                if(view==null){if(done)boCancel();return done;}
                if(!done && view===entry){boHome();return true;}
                handleNavigateBack();
                var next:Object=boTop();
                if(boSerial!==serial || boDraft!==draft || boEntry!==entry || next===view)return false;
            }
            return false;
        }
        private function boPackShared(values:Array):String
        {var text:String="";for(var i:int=0;i<12;i++)text+=String(values[i].length)+":"+values[i];return text;}
        private function boReceive(data:Object):void
        {
            var request:Object=boPending;if(request==null || request.sent!==true || request.view!==boTop() || data==null)return;
            var schema:Object=data.schemaVersion;var token:Object=data.requestId;var kind:Object=data.kind;var success:Object=data.success;
            if(schema!==1 || token!==request.token || success!==true && success!==false)return;
            if(request.kind=="start")
            {
                var read:Object=data.readRequestId;var durability:Object=data.diskDurabilityVerified;
                if(kind!=="setup_start" || read!==request.draft.read || durability!==false)return;
                var current:Object=boTop();
                if(boPending!==request || boDraft!==request.draft || request.view!==current)return;
                boPending=null;
                if(success===true){boRender="done";return;}
                // Consumed Start may have partially written. Retain the visible
                // draft, but it has no write authority until a fresh Read.
                boDraft.read=0;setListData(new DataProvider([boNode("failed",boText("apply_failed")),boNode("retry",boText("retry"),"retry")]));return;
            }
            var mode:Object=data.mode;
            if(kind!=="setup_read" || success!==true || mode!=="" && mode!=="first" && mode!=="new_run")return;
            if(mode==""){if(boPending===request){boPending=null;boCancels.push(request.token);}return;}
            var sharedPayload:Object=data.shared;var runPayload:Object=data.run;var load:Object=data.loadSerial;var revision:Object=data.checkpointRevision;
            var assigned:Object=data.associationAssigned;var supplied:Object=data.presets;var copies:Object=data.copies;
            if(typeof sharedPayload!="string" || typeof runPayload!="string" || typeof load!="number" || int(load)!==load || load<=0 || typeof revision!="number" || int(revision)!==revision || revision<0 || typeof assigned!="boolean" || !(supplied is Array) || supplied.length>32 || !(copies is Array) || copies.length>32)return;
            var shared:Array=psShared(sharedPayload);var run:Array=psRun(runPayload);
            if(shared==null || run==null)return;
            var choices:Array=[];var sourceRows:Array=[];var count:int=supplied.length;var copyCount:int=copies.length;
            for(var i:int=0;i<count+copyCount;i++)
            {
                var source:Object=i<count?supplied[i]:copies[i-count];if(source==null)return;
                var id:Object=source.id;var label:Object=source.label;var rp:Object=source.run;var sp:Object=i<count?source.shared:sharedPayload;
                if(typeof id!="string" || id.length<1 || id.length>64 || typeof label!="string" || label.length<1 || label.length>96 || typeof rp!="string" || typeof sp!="string")return;
                var r:Array=psRun(rp);var s:Array=psShared(sp);if(r==null || s==null)return;
                var copied:Object={id:id,label:label,run:r,shared:s};if(i<count)choices.push(copied);else sourceRows.push(copied);
            }
            var currentRead:Object=boTop();
            if(supplied.length!=count || copies.length!=copyCount || boPending!==request || request.view!==currentRead)return;
            boDraft={read:request.token,mode:mode,load:load,revision:revision,assigned:assigned,shared:shared,run:run,presets:choices,copies:sourceRows,custom:false};
            boPending=null;boEntry=boNode("home",boText(mode=="first"?"title_first":"title_run"));boRender="open";
        }
        private function boHome():void
        {
            if(boDraft==null)return;
            var rows:Array=[boHelpNode("intro",boText(boDraft.mode=="first"?"intro_first":"intro_run"),boText("intro_help")),boNode("recommend",boText("recommended"),"recommend"),boNode("freely",boText("preset_freely"),"freely"),boNode("more",boText("preset_more"),"more"),boNode("presets",boText("presets"),"presets"),boNode("copy",boText("copy"),"copy")];
            for(var i:int=0;i<3;i++){var module:Object=boNode("module."+i,boText(["goals","travel","display"][i]),"module");module.module=i;if(i<2 || boDraft.mode=="first")rows.push(module);}
            if(boDraft.custom)rows.push(boNode("custom",boText("custom")));
            rows.push(boHelpNode("later",boText("later"),boText("later_help")),boNode("start",boText("start"),"start"));setListData(new DataProvider(rows));
        }
        private function boSelect(data:Object):Boolean
        {
            if(data==null || data.travelerSetup!==true)return false;
            if(boDraft==null || boPending!=null || data.setupDraft!==boDraft)return true;
            if(data.action=="help"){boHelpOpen(data);return true;}
            if(data.action=="help_back"){boHelpBack(data);return true;}
            if(data.action=="help_scroll"){if(boHelpField!=null && data.helpView===boHelpView && boTop()===boHelpView)boHelpField.scrollV=Math.max(1,Math.min(boHelpField.maxScrollV,boHelpField.scrollV+int(data.delta)*3));return true;}
            if(data.action=="start"){if(boDraft.read>0)boRequest("start");return true;}
            if(data.action=="retry"){boRender="retry";return true;}
            if(data.action=="recommend" || data.action=="freely" || data.action=="more")
            {
                boDraft.run=["1","5","0","0","0","1","1","1","0","0","0"];
                if(data.action=="freely"){boDraft.run[0]="0";boDraft.run[10]="1";}
                if(data.action=="more"){boDraft.run[8]="1";boDraft.run[9]="1";}
                if(boDraft.mode=="first")boDraft.shared=["true","true","true","true","true","false","automatic","witcher_senses","witcher_senses","true","checkpoint","5"];
                boDraft.custom=false;boHome();return true;
            }
            if(data.action=="use")
            {boDraft.run=data.source.run.concat();if(boDraft.mode=="first" && data.copy!==true)boDraft.shared=data.source.shared.concat();boDraft.custom=false;boRender="home";return true;}
            var rows:Array=[];
            if(data.action=="presets" || data.action=="copy")
            {var sources:Array=data.action=="copy"?boDraft.copies:boDraft.presets;for(var i:int=0;i<sources.length;i++){var item:Object=boNode("source."+i,sources[i].label,"use");item.source=sources[i];item.copy=data.action=="copy";rows.push(item);}if(rows.length==0)rows.push(boNode("empty",boText("no_sources")));}
            else if(data.action=="module")rows=boModule(int(data.module));
            else if(data.action=="change")
            {if(data.scope=="shared" && boDraft.mode!="first")return true;var values:Array=data.scope=="run"?boDraft.run:boDraft.shared;values[data.index]=data.value;if(data.scope=="shared" && data.index==7 && data.value!="none")values[8]=data.value;boDraft.custom=true;var changedDraft:Object=boDraft;var changedSerial:int=boSerial;handleNavigateBack();
                if(boDraft!==changedDraft || boSerial!==changedSerial || boPending!=null)return true;
                setListData(new DataProvider(boModule(data.module)));return true;}
            else if(data.action=="field")rows=data.subElements;
            else return true;
            storeCurrentMenuState(data,false);setListData(new DataProvider(rows));return true;
        }
        private function boValue(scope:String,index:int,value:String):String
        {
            if(scope=="shared")return index==7?psText("value_"+value):mgValue(["map_planner_enabled","minimap_guidance_enabled","cutoff_alerts_enabled","history_tools_enabled","goal_tools_enabled","show_native_quest_direction","route_detail_view","world_route_mode","world_route_remembered_mode","spoiler_protection_enabled","spoiler_knowledge_basis","minimap_lookahead_visits"][index],value);
            if(index==1 || index==3)return value;
            var key:String=[0,5,6,7,8,10].indexOf(index)>=0?(value=="1"?"runSettingsOn":"runSettingsOff"):index==2?["runSettingsEnabled","runSettingsThresholdMode","runSettingsDisabled"][int(value)]:index==4?["runSettingsFastest","runSettingsCurrent","runSettingsHorse","runSettingsFoot"][int(value)]:["runSettingsNatural","runSettingsFull"][int(value)];
            return CommonUtils.getLocalization("the_traveler_planner_"+key);
        }
        private function boModule(module:int):Array
        {
            var rows:Array=[boHelpNode("module_help",boText("about_module"),boText(["help_goals","help_travel","help_display"][module]))];var keys:Array=["respectLevels","levelMargin","fastTravelMode","fastTravelThresholdMetres","ordinaryTravelMode","allowBoatShortcuts","preserveDestination","allowMeditation","includeRevealedLocations","informationScope","manualOrdering"];
            var groups:Array=[[0,1,8,9,10],[2,3,4,5,6,7]];
            var indexes:Array=module<2?groups[module]:[0,1,2,3,4,5,6,7,9,10,11];
            var scope:String=module<2?"run":"shared";var values:Array=scope=="run"?boDraft.run:boDraft.shared;
            var sharedKeys:Array=["map_planner_enabled","minimap_guidance_enabled","cutoff_alerts_enabled","history_tools_enabled","goal_tools_enabled","show_native_quest_direction","route_detail_view","world_route_mode","world_route_remembered_mode","spoiler_protection_enabled","spoiler_knowledge_basis","minimap_lookahead_visits"];
            for(var i:int=0;i<indexes.length;i++)
            {
                var index:int=indexes[i];var key:String=scope=="run"?keys[index]:sharedKeys[index];var options:Array;
                if(scope=="shared")options=index==7?["none","witcher_senses","always"]:mgOptions(key);
                else if(index==1)options=["0","5","10","20","50","100"];
                else if(index==3)options=["0","100","500","1000","5000","10000","1000000"];
                else options=index==2?["0","1","2"]:index==4?["0","1","2","3"]:["0","1"];
                var label:String=scope=="run"?CommonUtils.getLocalization("the_traveler_planner_runSetting"+key):index==7?psText(key):mgText(key);
                var field:Object=boNode("field."+scope+index,label+": "+boValue(scope,index,values[index]),"field");var choices:Array=[];
                for(var j:int=0;j<options.length;j++){var choice:Object=boNode("change."+scope+index+"."+j,boValue(scope,index,options[j]),"change");choice.scope=scope;choice.index=index;choice.value=options[j];choice.module=module;choices.push(choice);}field.subElements=choices;rows.push(field);
            }
            return rows;
        }

        private function boHelpNode(id:String,label:String,body:String):Object
        {var row:Object=boNode(id,label,"help");row.body=body;return row;}
        private function boHelpClose():void
        {var panel:Sprite=boHelpPanel;boHelpPanel=null;boHelpField=null;boHelpView=null;if(panel!=null && panel.parent!=null)panel.parent.removeChild(panel);}
        private function boHelpOpen(data:Object):void
        {
            var draft:Object=boDraft;var serial:int=boSerial;var view:Object=boTop();var body:Object=data.body;
            if(draft==null || view==null || typeof body!="string" || body.length>4096 || boPending!=null)return;
            storeCurrentMenuState(data,false);boHelpClose();var current:Object=boTop();
            if(current!==data || boDraft!==draft || boSerial!==serial || boHelpView!=null || boPending!=null)return;
            boHelpView=data;
            var up:Object=boNode("scroll_up",boText("scroll_up"),"help_scroll");up.delta=-1;up.helpView=data;
            var down:Object=boNode("scroll_down",boText("scroll_down"),"help_scroll");down.delta=1;down.helpView=data;
            var back:Object=boNode("help_back",boText("back"),"help_back");back.helpView=data;
            current=boTop();if(current!==data || boHelpView!==data || boDraft!==draft || boSerial!==serial || boPending!=null)return;
            setListData(new DataProvider([up,down,back]));
        }
        private function boHelpDraw():void
        {
            var view:Object=boHelpView;var serial:int=boSerial;var draft:Object=boDraft;var current:Object=boTop();
            if(view==null)return;
            if(current!==view || !visible || draft==null || boPending!=null){boHelpClose();return;}
            if(boHelpPanel!=null)return;
            var panel:Sprite=new Sprite();panel.graphics.beginFill(0x080706,0.97);panel.graphics.drawRect(0,0,720,420);panel.graphics.endFill();
            var field:TextField=new TextField();field.defaultTextFormat=new TextFormat("$NormalFont",24,0xddd5c1);field.multiline=field.wordWrap=true;field.selectable=false;
            field.x=24;field.y=24;field.width=672;field.height=372;field.text=view.body;panel.addChild(field);
            current=boTop();if(current!==view || boHelpView!==view || boSerial!==serial || boDraft!==draft || boPending!=null || !visible)return;
            boHelpPanel=panel;boHelpField=field;panel.x=600;panel.y=230;addChild(panel);
        }

        private function boHelpBack(data:Object):void
        {
            var draft:Object=boDraft;var serial:int=boSerial;var view:Object=boHelpView;var current:Object=boTop();
            if(view==null || data.helpView!==view || current!==view || boHelpView!==view || boDraft!==draft || boPending!=null)return;
            boHelpClose();current=boTop();
            if(current!==view || boHelpView!=null || boDraft!==draft || boSerial!==serial || boPending!=null)return;
            handleNavigateBack();
        }
