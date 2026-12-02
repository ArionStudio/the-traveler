        // The original save objects and tags remain the native load authority.
        // Observed metadata is not an immutable save-file identifier.
        private var nsGeneration:int=0;
        private var nsActive:Boolean=false;
        private var nsPending:Object=null;
        private var nsNative:Array=[];
        private var nsWitness:Array=[];
        private var nsRows:Array=[];
        private var nsDetached:Array=[];
        private var nsGroups:Array=[];
        private var nsScope:int=0;
        private var nsType:int=0;
        private var nsNote:int=0;
        private var nsHistory:int=-1;
        private var nsFocus:int=-1;
        private var nsReady:Boolean=false;
        private var nsStatus:String="reading";
        private var nsPanel:Sprite;
        private var nsBody:TextField;
        private var nsButtons:Array=[];
        private var nsRead:int=0;
        private var nsDirty:Boolean=false;
        private var nsMouse:Boolean=true;
        private var nsChildren:Boolean=true;
        private function nsText(key:String):String
        {return CommonUtils.getLocalization("the_traveler_native_saves_"+key);}
        private function nsInit():void
        {addEventListener(Event.ENTER_FRAME,nsFrame,false,0,true);}
        private function nsCurrent():Boolean
        {return nsActive && visible && inPanel && mcSaveSlotListModule!=null && mcSaveSlotListModule.visible && mcSaveSlotListModule.slotMode==SaveSlotListModule.SLOT_MODE_LOAD;}
        private function nsBlocked():Boolean
        {
            if(_ignoreInput || (switchFeaturesPopUp!=null && switchFeaturesPopUp.isSwitchFeaturesPopUpOpen))return true;
            var popups:Array=[mcCustomDialogEp1,mcCustomDialogEp2,getCustomDialogByIndex(3),mcErrorDialog,mcTermsOfUseDialog,mcCustomDialogGalaxySignIn,mcCustomDialogMarketing,mcCustomDialogLicenseAgreement,mcCustomDialogReminder,mcCustomDialogMod,mcMyRewardsPanel,mcCloudSavesModalDialog];
            for(var i:int=0;i<popups.length;i++)if(popups[i]!=null && popups[i].visible)return true;
            return false;
        }
        private function nsClose():void
        {
            var token:int=nsPending==null?nsRead:nsPending.token;var panel:Sprite=nsPanel;
            if(nsFocus>=0 && mcSaveSlotListModule!=null){mcSaveSlotListModule.mouseEnabled=nsMouse;mcSaveSlotListModule.mouseChildren=nsChildren;}
            nsGeneration++;nsActive=false;nsPending=null;nsRead=0;nsPanel=null;nsBody=null;nsButtons=[];
            nsNative=[];nsWitness=[];nsRows=[];nsDetached=[];nsGroups=[];nsReady=false;nsDirty=false;nsFocus=-1;nsHistory=-1;
            if(token>0 && lbCancels.length<8)lbCancels.push(token);
            if(panel!=null && panel.parent!=null)panel.parent.removeChild(panel);
        }
        private function nsBegin(supplied:Array):void
        {
            var generation:int=nsGeneration+1;nsClose();if(nsGeneration!=generation)return;
            if(supplied==null || supplied.length>512 || supplied.length==0 || lbSerial==2147483647)return;
            var count:int=supplied.length;var rows:Array=[];var witness:Array=[];
            for(var i:int=0;i<count;i++)
            {
                var row:Object=supplied[i];if(row==null)return;
                var filename:Object=row.filename;var tag:Object=row.tag;var type:Object=row.saveType;var label:Object=row.label;
                if(!lbSafeString(filename,512) || filename=="" || tag!==i || !lbSafeString(label,512) || !(type is Number) || type!=Math.floor(type))return;
                rows.push(row);witness.push({filename:filename,tag:tag,type:type,label:label});
            }
            if(nsGeneration!=generation || supplied.length!=count)return;
            nsNative=rows;nsWitness=witness;nsActive=true;nsType=0;nsNote=0;nsScope=0;nsStatus="reading";
            lbSerial++;var token:int=lbSerial;var started:int=getTimer();
            if(nsGeneration!=generation || !nsActive || nsPending!=null || lbSerial!=token)return;
            nsPending={token:token,generation:generation,sent:false,started:started};
        }
        private function nsBack():Boolean
        {if(nsCurrent() && !nsBlocked() && nsFocus>=0){nsFocusSet(-1);return true;}return false;}
        private function nsTypeName(type:int):String
        {return type==1?"auto":type==2?"quick":type==3?"manual":type==4?"checkpoint":type==5?"forced_checkpoint":"native_unknown";}
        private function nsReceive(data:Object):void
        {
            var request:Object=nsPending;var generation:int=nsGeneration;var witness:Array=nsWitness;
            if(request==null || !nsCurrent() || request.sent!==true || data==null)return;
            var schema:Object=data.schemaVersion;var token:Object=data.requestId;var kind:Object=data.kind;var success:Object=data.success;
            var bytes:Object=data.byteIdentityVerified;var history:Object=data.historyAvailable;var ancestry:Object=data.ancestryVerified;var revision:Object=data.revision;
            if(schema!==3 || token!==request.token || kind!=="read" || typeof success!="boolean" || bytes!==false || history!==false || ancestry!==false || !(revision is Number) || revision!=Math.floor(revision) || revision<0 || revision>2147483647)return;
            if(success!==true)
            {var failedCurrent:Boolean=nsCurrent();if(failedCurrent && nsGeneration==generation && nsPending===request){nsPending=null;nsStatus="unavailable";nsDirty=true;}return;}
            var supplied:Object=data.rows;var detached:Object=data.detached;
            var loaded:Object=data.loadedGroupAvailable;var assigned:Object=data.loadedGroupAssigned;var loadedRun:Object=data.loadedRunId;var loadedBranch:Object=data.loadedBranchId;
            if(!(supplied is Array) || !(detached is Array) || supplied.length!=witness.length || detached.length>64)return;
            var count:int=supplied.length;var lostCount:int=detached.length;var rows:Array=[];var lost:Array=[];var groups:Array=[{run:"*",branch:"*",label:lbText("all_saves")},{run:"",branch:"",label:lbText("unassigned")}];var seen:Object={};var scope:int=0;
            for(var i:int=0;i<count;i++)
            {
                var row:Object=lbValidateRow(supplied[i],i,false);var native:Object=witness[i];
                if(row==null || row.filename!==native.filename || row.displayName!==native.label || row.saveType!==nsTypeName(native.type))return;
                rows.push(row);
                if(row.runId!="")
                {
                    if(!seen["r"+row.runId]){seen["r"+row.runId]=true;groups.push({run:row.runId,branch:"*",label:row.runName});}
                    if(!seen["b"+row.branchId]){seen["b"+row.branchId]=true;groups.push({run:row.runId,branch:row.branchId,label:row.runName+" / "+row.branchName});}
                }
            }
            for(i=0;i<lostCount;i++){row=lbValidateRow(detached[i],i,true);if(row==null)return;lost.push(row);}
            if(!lbGroupRowsConsistent(rows.concat(lost),revision))return;
            if(loaded===true && assigned===true && lbGroupId(loadedRun,"planner-run:") && lbGroupId(loadedBranch,"planner-branch:"))
                for(i=2;i<groups.length;i++)if(groups[i].run===loadedRun && groups[i].branch===loadedBranch)scope=i;
            var current:Boolean=nsCurrent();
            if(!current || supplied.length!=count || detached.length!=lostCount || nsGeneration!=generation || nsPending!==request || nsWitness!==witness)return;
            nsPending=null;nsRead=request.token;nsRows=rows;nsDetached=lost;nsGroups=groups;nsScope=scope;nsReady=true;nsStatus="";nsDirty=true;
        }
        private function nsFiltered():Array
        {
            var result:Array=[];if(!nsReady)return nsNative.concat();
            var scope:Object=nsGroups[nsScope];
            for(var i:int=0;i<nsRows.length;i++)
            {
                var row:Object=nsRows[i];
                if(scope.run!="*" && row.runId!==scope.run)continue;
                if(scope.branch!="*" && row.branchId!==scope.branch)continue;
                if(nsType!=0 && nsWitness[i].type!=nsType)continue;
                if(nsNote==1 && row.note=="" || nsNote==2 && row.note!="")continue;
                result.push(nsNative[i]);
            }
            return result;
        }
        private function nsApply():void
        {
            if(!nsCurrent() || !nsReady)return;
            var generation:int=nsGeneration;var rows:Array=nsFiltered();
            mcSaveSlotListModule.mcScrollingList.selectedIndex=-1;
            if(nsGeneration!=generation || !nsCurrent())return;
            mcSaveSlotListModule.mcScrollingList.dataProvider=new DataProvider(rows);
            mcSaveSlotListModule.mcScrollingList.validateNow();
            if(nsGeneration!=generation || !nsCurrent())return;
            // A changed filter never silently carries an old highlighted row.
            mcSaveSlotListModule.mcScrollingList.selectedIndex=-1;nsMaskPreview();nsPreview();
        }
        private function nsMaskPreview():void
        {
            if(nsCurrent() && mcSaveSlotListModule.mcScrollingList.selectedIndex<0)
            {mcSaveSlotListModule.mcSlotPreview.visible=false;mcSaveSlotListModule.mcModioBorder.visible=false;}
        }
        private function nsFocusSet(value:int):void
        {
            if(!nsCurrent())return;
            if(value>=0 && nsFocus<0){nsMouse=mcSaveSlotListModule.mouseEnabled;nsChildren=mcSaveSlotListModule.mouseChildren;mcSaveSlotListModule.mouseEnabled=false;mcSaveSlotListModule.mouseChildren=false;}
            else if(value<0 && nsFocus>=0){mcSaveSlotListModule.mouseEnabled=nsMouse;mcSaveSlotListModule.mouseChildren=nsChildren;}
            nsFocus=value;if(value<0)nsHistory=-1;nsPreview();
        }
        private function nsAction(index:int,delta:int=1):void
        {
            if(!nsCurrent() || !nsReady)return;
            if(index==0)nsScope=(nsScope+delta+nsGroups.length)%nsGroups.length;
            if(index==1)nsType=(nsType+delta+6)%6;
            if(index==2)nsNote=(nsNote+delta+3)%3;
            if(index==3){if(nsDetached.length>0)nsHistory=(nsHistory+delta+nsDetached.length)%nsDetached.length;nsFocusSet(3);return;}
            nsHistory=-1;nsApply();
        }
        private function nsClick(event:MouseEvent):void
        {
            var field:TextField=event.currentTarget as TextField;var index:int=nsButtons.indexOf(field);
            if(index<0 || !nsCurrent() || nsBlocked())return;
            event.stopImmediatePropagation();nsFocusSet(index);nsAction(index);
        }
        private function nsInput(event:InputEvent):Boolean
        {
            if(!nsCurrent() || nsBlocked() || event.handled)return false;
            var details:InputDetails=event.details;var up:Boolean=details.value==InputValue.KEY_UP;
            if(details.code==KeyCode.C || details.navEquivalent==NavigationCode.GAMEPAD_L2){if(nsFocus>=0)nsFocusSet(-1);return false;}
            if(nsFocus<0)
            {
                if(up && (details.code==KeyCode.F || details.navEquivalent==NavigationCode.GAMEPAD_L1)){nsFocusSet(0);event.handled=true;return true;}
                if(mcSaveSlotListModule.mcScrollingList.selectedIndex<0 && (details.code==KeyCode.DELETE || details.code==KeyCode.E || details.navEquivalent==NavigationCode.GAMEPAD_A || details.navEquivalent==NavigationCode.GAMEPAD_X || details.navEquivalent==NavigationCode.GAMEPAD_Y)){event.handled=true;return true;}
                return false;
            }
            event.handled=true;
            if(!up)return true;
            if(details.code==KeyCode.ESCAPE || details.navEquivalent==NavigationCode.GAMEPAD_B || details.code==KeyCode.F || details.navEquivalent==NavigationCode.GAMEPAD_L1){nsFocusSet(-1);return true;}
            if(details.code==KeyCode.UP || details.navEquivalent==NavigationCode.UP)nsFocusSet((nsFocus+3)%4);
            else if(details.code==KeyCode.DOWN || details.navEquivalent==NavigationCode.DOWN)nsFocusSet((nsFocus+1)%4);
            else if(details.code==KeyCode.LEFT || details.navEquivalent==NavigationCode.LEFT)nsAction(nsFocus,-1);
            else if(details.code==KeyCode.RIGHT || details.navEquivalent==NavigationCode.RIGHT || details.code==KeyCode.E || details.navEquivalent==NavigationCode.GAMEPAD_A)nsAction(nsFocus,1);
            else if(nsBody!=null && (details.code==KeyCode.PAGE_UP || details.code==KeyCode.PAGE_DOWN || details.navEquivalent==NavigationCode.GAMEPAD_R1 || details.navEquivalent==NavigationCode.GAMEPAD_R2))nsBody.scrollV+=(details.code==KeyCode.PAGE_UP || details.navEquivalent==NavigationCode.GAMEPAD_R1)?-5:5;
            return true;
        }
        private function nsWheel(event:MouseEvent):void
        {if(nsCurrent() && !nsBlocked() && nsBody!=null){event.stopImmediatePropagation();nsBody.scrollV+=event.delta>0?-3:3;}}
        private function nsPreview():void
        {
            if(!nsCurrent() || nsBody==null)return;
            var row:Object=null;var title:String="";
            if(nsHistory>=0 && nsHistory<nsDetached.length){row=nsDetached[nsHistory];title=nsText("unavailable_record")+" "+(nsHistory+1)+" / "+nsDetached.length+"\n";}
            else
            {
                var selected:Object=mcSaveSlotListModule.mcScrollingList.getSelectedRenderer();
                if(selected!=null && selected.data!=null)
                {var index:int=nsNative.indexOf(selected.data);if(index>=0 && index<nsRows.length)row=nsRows[index];}
            }
            var body:String=nsStatus!=""?lbText(nsStatus):nsReady?nsGroups[nsScope].label:"";
            if(row!=null)body=title+(row.title!=""?row.title+"\n":"")+(row.runName!=""?row.runName+"\n"+row.branchName:lbText("unassigned"))+"\n\n"+lbText("note")+"\n"+(row.note!=""?row.note:"—")+"\n\n"+lbText("history_unavailable");
            nsBody.text=body;
            for(var i:int=0;i<nsButtons.length;i++)
            {
                var label:String=i==0?(nsReady?nsGroups[nsScope].label:lbText("all_saves")):i==1?nsTypeLabel():i==2?nsText(nsNote==0?"any_note":nsNote==1?"has_note":"no_note"):lbText("detached")+" ("+nsDetached.length+")";
                nsButtons[i].text=(nsFocus==i?"› ":"")+nsFit(label);nsButtons[i].textColor=nsFocus==i?0xffffff:0xddd5c1;
            }
        }
        private function nsFit(label:String):String
        {
            var meter:TextField=new TextField();meter.defaultTextFormat=new TextFormat("$NormalFont",22,0xddd5c1);meter.text=label;
            if(meter.textWidth<=374)return label;
            var low:int=0;var high:int=label.length;
            while(low<high){var middle:int=Math.ceil((low+high)/2);meter.text=label.substr(0,middle)+"…";if(meter.textWidth<=374)low=middle;else high=middle-1;}
            if(low>0 && label.charCodeAt(low-1)>=55296 && label.charCodeAt(low-1)<=56319)low--;
            return label.substr(0,low)+"…";
        }
        private function nsTypeLabel():String
        {
            if(nsType==0)return nsText("all_types");
            if(nsType==5)return nsText("forced_checkpoint");
            var key:String=nsType==1?"auto":nsType==2?"quick":nsType==3?"manual":"checkpoint";
            return CommonUtils.getLocalization("save_slot_type_"+key);
        }
        private function nsFrame(event:Event):void
        {
            if(!nsActive)return;
            if(!nsCurrent()){nsClose();return;}
            var request:Object=nsPending;
            if(request!=null)
            {
                var generationBeforeClock:int=nsGeneration;var now:int=getTimer();
                if(nsGeneration!=generationBeforeClock || nsPending!==request || !nsActive)return;
                if(now<request.started || now-request.started>30000){nsPending=null;nsStatus="unavailable";nsPreview();if(lbCancels.length<8)lbCancels.push(request.token);}
                else if(request.sent!==true){request.sent=true;dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerLibraryRead",[request.token]));}
            }
            if(nsPanel!=null)nsPanel.visible=!nsBlocked();
            if(nsDirty && nsCurrent()){nsDirty=false;if(nsReady)nsApply();else nsPreview();}
            if(!nsCurrent() || nsPanel!=null)return;
            var generation:int=nsGeneration;var panel:Sprite=new Sprite();
            panel.graphics.beginFill(0x080706,0.94);panel.graphics.drawRect(0,0,440,680);panel.graphics.endFill();
            var buttons:Array=[];
            for(var i:int=0;i<4;i++)
            {
                var field:TextField=new TextField();field.defaultTextFormat=new TextFormat("$NormalFont",22,0xddd5c1);field.x=18;field.y=18+i*58;field.width=404;field.height=54;field.multiline=field.wordWrap=true;field.selectable=false;field.addEventListener(MouseEvent.CLICK,nsClick,false,0,true);panel.addChild(field);buttons.push(field);
            }
            var hint:TextField=new TextField();hint.defaultTextFormat=new TextFormat("$NormalFont",18,0xaaa18e);hint.x=18;hint.y=252;hint.width=404;hint.height=74;hint.multiline=hint.wordWrap=true;hint.selectable=false;hint.text=nsText("controls");panel.addChild(hint);
            var body:TextField=new TextField();body.defaultTextFormat=new TextFormat("$NormalFont",22,0xddd5c1);body.x=18;body.y=336;body.width=404;body.height=326;body.multiline=body.wordWrap=true;body.selectable=false;body.addEventListener(MouseEvent.MOUSE_WHEEL,nsWheel,false,0,true);panel.addChild(body);
            if(nsGeneration!=generation || !nsCurrent() || nsPanel!=null)return;
            nsPanel=panel;nsBody=body;nsButtons=buttons;panel.x=64;panel.y=170;addChild(panel);panel.visible=!nsBlocked();nsPreview();
        }
