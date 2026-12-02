        private function lbPlanText(key:String):String
        {return CommonUtils.getLocalization("the_traveler_branch_plan_"+key);}
        private function lbPlanInteger(value:Object,minimum:int=0):Boolean
        {return value is Number && value==Math.floor(value) && value>=minimum && value<=2147483647;}
        private function lbPlanMetadata(data:Object,revision:int):Object
        {
            var available:Object=data.loadedGroupAvailable;var plansAvailable:Object=data.planRegistryAvailable;
            var coverage:Object=data.completeGoalPlanCoverage;var planHead:Object=data.planHead;var supplied:Object=data.branchPlans;
            if(typeof available!="boolean" || typeof plansAvailable!="boolean" || coverage!==false || !lbSafeString(planHead,40) || !(supplied is Array) || supplied.length>16)return null;
            var loaded:Object=null;
            if(available===true)
            {
                var load:Object=data.loadedLoadSerial;var checkpoint:Object=data.loadedCheckpointRevision;
                var assigned:Object=data.loadedGroupAssigned;var matched:Object=data.loadedGroupRegistryMatched;
                var run:Object=data.loadedRunId;var branch:Object=data.loadedBranchId;
                if(!lbPlanInteger(load,1) || !lbPlanInteger(checkpoint) || typeof assigned!="boolean" || typeof matched!="boolean" || !lbGroupId(run,"planner-run:") || !lbGroupId(branch,"planner-branch:") || (run!="")!==assigned || (branch!="")!==assigned || (matched===true && assigned!==true))return null;
                loaded={load:load,revision:checkpoint,assigned:assigned,matched:matched,runId:run,branchId:branch};
            }
            if(plansAvailable===true && (!/^1:[01]:(0|[1-9][0-9]*):(0|[1-9][0-9]*)$/.test(planHead) || Number(planHead.split(":")[2])>2147483647 || Number(planHead.split(":")[3])>64))return null;
            if(plansAvailable!==true && supplied.length!=0)return null;
            var rows:Array=[];var seen:Object={};var count:int=supplied.length;
            for(var i:int=0;i<count;i++)
            {
                var row:Object=supplied[i];if(row==null)return null;
                var runId:Object=row.runId;var branchId:Object=row.branchId;var source:Object=row.sourceBranchId;
                var sourceLoad:Object=row.sourceLoadSerial;var sourceRevision:Object=row.sourceCheckpointRevision;
                var stops:Object=row.stopCount;var deferrals:Object=row.deferralCount;var target:Object=row.targetWitnessMatched;
                if(!lbGroupId(runId,"planner-run:") || runId=="" || !lbGroupId(branchId,"planner-branch:") || branchId=="" || !lbGroupId(source,"planner-branch:") || source=="" || source===branchId || Number(runId.substr(12))>revision || Number(branchId.substr(15))>revision || Number(source.substr(15))>revision || !lbPlanInteger(sourceLoad,1) || !lbPlanInteger(sourceRevision,1) || !lbPlanInteger(stops) || stops>64 || !lbPlanInteger(deferrals) || deferrals>64 || typeof target!="boolean" || seen["$"+branchId])return null;
                seen["$"+branchId]=true;rows.push({runId:runId,branchId:branchId,sourceBranchId:source,sourceLoad:sourceLoad,sourceRevision:sourceRevision,stops:stops,deferrals:deferrals,targetMatched:target});
            }
            if(supplied.length!=count)return null;
            return {loaded:loaded,available:plansAvailable,head:planHead,rows:rows};
        }
        private function lbPlanName(runId:String,branchId:String):String
        {
            for(var i:int=0;i<lbRows.length;i++)if(lbRows[i].runId===runId && lbRows[i].branchId===branchId)return lbRows[i].runName+" / "+lbRows[i].branchName;
            return lbPlanText("unresolved");
        }
        private function lbPlanControls(rows:Array):void
        {
            var loaded:Object=lbLoaded;if(loaded==null)return;
            var notice:Object=lbNode("loaded",lbPlanText("loaded")+": "+(loaded.matched?lbPlanName(loaded.runId,loaded.branchId):lbPlanText("unresolved")));notice.inert=true;rows.push(notice);
            var scope:Object=lbNode("plan.scope",lbPlanText("scope"));scope.inert=true;rows.push(scope);
            var targets:Array=[];var seen:Object={};
            for(var i:int=0;i<lbRows.length;i++)
            {
                var row:Object=lbRows[i];if(row.runId=="" || seen["$"+row.branchId])continue;seen["$"+row.branchId]=true;
                var attach:Object=lbNode("loaded.attach."+row.branchId,row.runName+" / "+row.branchName);attach.libraryAction="branch_prompt";attach.branchAction="attach_loaded";attach.runId=row.runId;attach.branchId=row.branchId;targets.push(attach);
            }
            if(targets.length>0)rows.push(lbNode("loaded.attach",lbPlanText("attach"),targets));
            if(!loaded.assigned || !loaded.matched || !lbPlansAvailable)return;
            targets=[];seen={};
            for(i=0;i<lbRows.length;i++)
            {
                row=lbRows[i];if(row.runId!==loaded.runId || row.branchId=="" || row.branchId===loaded.branchId || seen["$"+row.branchId])continue;seen["$"+row.branchId]=true;
                var copy:Object=lbNode("plan.copy."+row.branchId,row.branchName);copy.libraryAction="branch_prompt";copy.branchAction="copy_plan";copy.runId=row.runId;copy.branchId=row.branchId;targets.push(copy);
            }
            if(targets.length>0)rows.push(lbNode("plan.copy",lbPlanText("copy"),targets));
            for(i=0;i<lbPlans.length;i++)
            {
                var plan:Object=lbPlans[i];if(plan.runId!==loaded.runId || plan.branchId!==loaded.branchId || !plan.targetMatched)continue;
                var source:Object=lbNode("plan.source",lbPlanText("source")+": "+lbPlanName(plan.runId,plan.sourceBranchId)+" · "+plan.sourceLoad+" / "+plan.sourceRevision);source.inert=true;rows.push(source);
                var apply:Object=lbNode("plan.apply",lbPlanText("apply"));apply.libraryAction="branch_prompt";apply.branchAction="apply_plan";apply.runId=plan.runId;apply.branchId=plan.branchId;rows.push(apply);
            }
        }
        private function lbPlanSelect(data:Object):void
        {
            var pending:Object=lbPending;var read:int=lbRead;var head:String=lbHead;var planHead:String=lbPlanHead;var serial:int=lbSerial;var loaded:Object=lbLoaded;var view:Object=lbTop();var finalTop:Object;
            if(!lbActive || pending!=null || loaded==null || read<=0 || view==null)return;
            var action:Object=data.branchAction;var run:Object=data.runId;var branch:Object=data.branchId;var confirm:Object=data.libraryAction;
            if(["attach_loaded","copy_plan","apply_plan"].indexOf(action)<0 || !lbGroupId(run,"planner-run:") || run=="" || !lbGroupId(branch,"planner-branch:") || branch=="")return;
            var exists:Boolean=false;for(var i:int=0;i<lbRows.length;i++)if(lbRows[i].runId===run && lbRows[i].branchId===branch)exists=true;
            if(!exists || (action!="attach_loaded" && (!loaded.assigned || !loaded.matched || !lbPlansAvailable)))return;
            if(action=="copy_plan" && (run!==loaded.runId || branch===loaded.branchId))return;
            if(action=="apply_plan")
            {exists=false;for(i=0;i<lbPlans.length;i++)if(lbPlans[i].runId===run && lbPlans[i].branchId===branch && lbPlans[i].targetMatched)exists=true;if(!exists || run!==loaded.runId || branch!==loaded.branchId)return;}
            finalTop=lbTop();
            if(!lbActive || lbPending!==pending || lbLoaded!==loaded || lbRead!=read || lbHead!==head || lbPlanHead!==planHead || lbSerial!=serial || finalTop!==view)return;
            if(confirm==="branch_prompt")
            {
                var notice:Object=lbNode("branch.confirm.help",lbPlanText(action=="attach_loaded"?"attach_confirm":action=="copy_plan"?"copy_confirm":"apply_confirm"));notice.inert=true;
                var yes:Object=lbNode("branch.confirm",lbPlanText("confirm"));yes.libraryAction="branch_confirm";yes.branchAction=action;yes.runId=run;yes.branchId=branch;
                storeCurrentMenuState(data,false);
                finalTop=lbTop();
                if(!lbActive || lbSerial!=serial || lbPending!=null || lbRead!=read || lbLoaded!==loaded || finalTop!==data)return;
                setListData(new DataProvider([notice,yes]));return;
            }
            if(confirm!=="branch_confirm" || lbSerial==2147483647)return;
            lbSerial++;var token:int=lbSerial;var started:int=getTimer();
            finalTop=lbTop();
            if(!lbActive || lbSerial!=token || lbPending!=null || lbLoaded!==loaded || lbRead!=read || lbHead!==head || lbPlanHead!==planHead || finalTop!==view || started<0)return;
            lbPending={token:token,kind:action,read:read,head:head,view:view,started:started,sent:false,runId:run,branchId:branch,load:loaded.load,revision:loaded.revision,planHead:planHead};
            lbMessage("applying");
        }
