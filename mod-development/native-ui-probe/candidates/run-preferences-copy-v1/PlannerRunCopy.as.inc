        private var rcRead:int=0;
        private var rcSnapshot:Object=null;
        private function rcText(key:String):String
        {return CommonUtils.getLocalization("the_traveler_run_copy_"+key);}
        private function rcNode(id:String,label:String,action:String="",source:Object=null):Object
        {var node:Object=lbNode("run_copy."+id,label);node.libraryAction="run_copy";node.rcAction=action;node.rcSource=source;node.rcRead=rcRead;node.rcHead=rcSnapshot==null?"":rcSnapshot.head;return node;}
        private function rcControls(rows:Array):void
        {if(lbLoaded!=null && lbLoaded.assigned && lbLoaded.matched && lbRead>0)rows.push(rcNode("open",rcText("title"),"open"));}
        private function rcQueue(action:String,source:Object=null):Boolean
        {
            var serial:int=lbSerial;var pending:Object=lbPending;var read:int=lbRead;var head:String=lbHead;var loaded:Object=lbLoaded;var snapshot:Object=rcSnapshot;var ownRead:int=rcRead;var view:Object=lbTop();
            if(!lbActive || pending!=null || serial==2147483647 || view==null || loaded==null || !loaded.assigned || !loaded.matched)return false;
            if(action!="read" && (snapshot==null || ownRead<=0))return false;
            if(action=="apply" && (source==null || snapshot.rows.indexOf(source)<0 || source.runId===loaded.runId || source.matched!==true))return false;
            if(["read","capture","apply"].indexOf(action)<0)return false;
            if(!lbActive || lbSerial!=serial || lbPending!==pending || lbRead!=read || lbHead!==head || lbLoaded!==loaded || rcSnapshot!==snapshot || rcRead!=ownRead)return false;
            lbSerial++;var token:int=lbSerial;var started:int=getTimer();var top:Object=lbTop();
            if(!lbActive || lbSerial!=token || lbPending!==pending || lbRead!=read || lbHead!==head || lbLoaded!==loaded || rcSnapshot!==snapshot || rcRead!=ownRead || top!==view || started<0)return false;
            lbPending={token:token,kind:"run_copy_"+action,read:action=="read"?read:ownRead,head:head,copyHead:snapshot==null?"":snapshot.head,source:source,load:loaded.load,revision:loaded.revision,runId:loaded.runId,view:view,started:started,sent:false};
            lbMessage(action=="read"?"reading":"applying");return true;
        }
        private function rcDraw():void
        {
            if(rcSnapshot==null)return;
            var rows:Array=[rcNode("scope",rcText("scope"))];rows[0].inert=true;
            rows.push(rcNode("capture",rcText("capture"),"capture_prompt"));
            var targets:Array=[];
            for(var i:int=0;i<rcSnapshot.rows.length;i++)
            {
                var source:Object=rcSnapshot.rows[i];
                if(source.runId===rcSnapshot.runId)continue;
                var row:Object=rcNode("source."+source.runId,source.name,"preview",source);
                if(!source.matched){row.inert=true;row.label+=" · "+lbPlanText("unresolved");}
                targets.push(row);
            }
            if(targets.length==0){var none:Object=rcNode("none",rcText("empty"));none.inert=true;rows.push(none);}
            else{var parent:Object=rcNode("sources",rcText("copy"));parent.libraryAction="";parent.subElements=targets;rows.push(parent);}
            setListData(new DataProvider(rows));
        }
        private function rcSelect(data:Object):void
        {
            var serial:int=lbSerial;var pending:Object=lbPending;var read:int=lbRead;var head:String=lbHead;var loaded:Object=lbLoaded;var snapshot:Object=rcSnapshot;var ownRead:int=rcRead;var view:Object=lbTop();
            if(!lbActive || pending!=null || loaded==null || !loaded.matched || view==null)return;
            var action:Object=data.rcAction;var source:Object=data.rcSource;var renderedRead:Object=data.rcRead;var renderedHead:Object=data.rcHead;
            if(["open","preview","capture_prompt","capture","apply_prompt","apply"].indexOf(action)<0)return;
            if(action!="open" && (snapshot==null || renderedRead!==ownRead || renderedHead!==snapshot.head))return;
            if(["preview","apply_prompt","apply"].indexOf(action)>=0 && (source==null || snapshot.rows.indexOf(source)<0 || source.matched!==true || source.runId===loaded.runId))return;
            var top:Object=lbTop();
            if(!lbActive || lbSerial!=serial || lbPending!==pending || lbLoaded!==loaded || lbRead!=read || lbHead!==head || rcSnapshot!==snapshot || rcRead!=ownRead || top!==view)return;
            if(action=="open")
            {storeCurrentMenuState(data,false);rcSnapshot=null;rcRead=0;rcQueue("read");return;}
            if(action=="capture" || action=="apply"){rcQueue(action,source);return;}
            var rows:Array=[];var notice:Object;var confirm:Object;
            if(action=="preview" || action=="apply_prompt")
            {
                notice=rcNode("provenance",rcText("source")+": "+source.name+" · "+source.load+" / "+source.revision);notice.inert=true;rows.push(notice);
                var preview:Array=psPreview(true,{run:source.preferences});
                for(var i:int=0;i<preview.length;i++){notice=rcNode("value."+i,preview[i].label);notice.inert=true;rows.push(notice);}
                if(action=="preview")confirm=rcNode("apply_prompt",lbText("apply"),"apply_prompt",source);
                else{notice=rcNode("confirm.help",rcText("confirm"));notice.inert=true;rows.push(notice);confirm=rcNode("apply",lbText("apply"),"apply",source);}
            }
            else{notice=rcNode("capture.help",rcText("capture_confirm"));notice.inert=true;rows.push(notice);confirm=rcNode("capture.yes",lbPlanText("confirm"),"capture");}
            rows.push(confirm);storeCurrentMenuState(data,false);top=lbTop();
            if(!lbActive || lbSerial!=serial || lbPending!=null || lbRead!=read || lbHead!==head || lbLoaded!==loaded || rcSnapshot!==snapshot || rcRead!=ownRead || top!==data)return;
            setListData(new DataProvider(rows));
        }
        private function rcReceive(data:Object):void
        {
            var request:Object=lbPending;if(request==null || request.kind.indexOf("run_copy_")!=0 || data==null)return;
            var schema:Object=data.schemaVersion;var token:Object=data.requestId;var kind:Object=data.kind;var success:Object=data.success;var applied:Object=data.applied;var reason:Object=data.reason;
            var durability:Object=data.durabilityVerified;var extraction:Object=data.saveExtractionVerified;
            if(schema!==1 || token!==request.token || kind!==request.kind.substr(9) || typeof success!="boolean" || typeof applied!="boolean" || !lbSafeString(reason,64) || durability!==false || extraction!==false)return;
            var top:Object=lbTop();if(lbPending!==request || !lbActive || top!==request.view)return;
            if(!success || reason!="")
            {lbPending=null;lbRead=0;lbHead="";rcRead=0;rcSnapshot=null;lbMessage("apply_failed");return;}
            var libraryHead:Object=data.libraryHead;var archiveHead:Object=data.head;var load:Object=data.loadSerial;var revision:Object=data.checkpointRevision;var run:Object=data.loadedRunId;var supplied:Object=data.rows;
            if(libraryHead!==request.head || !lbSafeString(archiveHead,40) || !/^1:[01]:(0|[1-9][0-9]*):(0|[1-9][0-9]*)$/.test(archiveHead) || Number(archiveHead.split(":")[2])>2147483647 || Number(archiveHead.split(":")[3])>32 || load!==request.load || revision!==request.revision+(kind=="apply"?1:0) || run!==request.runId || applied!==(kind!="read") || !(supplied is Array) || supplied.length>32 || Number(archiveHead.split(":")[3])!=supplied.length)return;
            var rows:Array=[];var seen:Object={};var count:int=supplied.length;
            for(var i:int=0;i<count;i++)
            {
                var row:Object=supplied[i];if(row==null)return;
                var id:Object=row.runId;var branch:Object=row.branchId;var name:Object=row.runName;var preferences:Object=row.preferences;var sourceLoad:Object=row.sourceLoad;var sourceRevision:Object=row.sourceRevision;var matched:Object=row.sourceMatched;
                if(!lbGroupId(id,"planner-run:") || id=="" || !lbGroupId(branch,"planner-branch:") || branch=="" || !lbSafeString(name,96) || name=="" || !lbSafeString(preferences,96) || psRun(preferences)==null || !lbPlanInteger(sourceLoad,1) || !lbPlanInteger(sourceRevision,1) || typeof matched!="boolean" || seen["$"+id])return;
                seen["$"+id]=true;rows.push({runId:id,branchId:branch,name:name,preferences:preferences,load:sourceLoad,revision:sourceRevision,matched:matched});
            }
            top=lbTop();
            if(supplied.length!=count || lbPending!==request || !lbActive || lbSerial!=request.token || top!==request.view)return;
            lbPending=null;rcRead=0;rcSnapshot=null;
            if(kind=="read")
            {rcRead=request.token;rcSnapshot={head:archiveHead,runId:run,rows:rows};rcDraw();}
            else{lbRead=0;lbHead="";lbRender={kind:"reread",serial:lbSerial,view:request.view};}
        }
        private function rcPresetOpen(data:Object):void
        {
            var serial:int=psSerial;var read:int=psRead;var head:String=psHead;var entry:Object=lbEntry;var pending:Object=psPending;var view:Object=psTop();
            if(!psActive || pending!=null || read<=0 || entry==null || lbPending!=null || view==null)return;
            var suppliedRead:Object=data.read;var suppliedHead:Object=data.head;var top:Object=psTop();
            if(!psActive || psSerial!=serial || psRead!=read || psHead!==head || psPending!==pending || lbEntry!==entry || lbPending!=null || suppliedRead!==read || suppliedHead!==head || top!==view)return;
            psCancel();top=psTop();
            if(psActive || psSerial!=serial || psPending!=null || lbPending!=null || lbEntry!==entry || top!==view)return;
            lbSelect(entry);
        }
