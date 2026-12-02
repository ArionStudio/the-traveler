        private function lbGroupId(value:Object,prefix:String):Boolean
        {
            if(typeof value!="string" || value.length>64)return false;
            if(value=="")return true;
            if(value.indexOf(prefix)!=0)return false;
            var suffix:String=value.substr(prefix.length);
            return /^[1-9][0-9]{0,9}$/.test(suffix) && Number(suffix)<=2147483647;
        }
        private function lbGroupRowsConsistent(rows:Array,revision:int):Boolean
        {
            if(rows.length>576)return false;
            for(var i:int=0;i<rows.length;i++)
            {
                var row:Object=rows[i];if(row.runId=="")continue;
                if(Number(row.runId.substr(12))>revision || Number(row.branchId.substr(15))>revision)return false;
                for(var j:int=0;j<i;j++)
                {
                    if(row.runId===rows[j].runId && row.runName!==rows[j].runName)return false;
                    if(row.branchId===rows[j].branchId && (row.runId!==rows[j].runId || row.branchName!==rows[j].branchName))return false;
                }
            }
            return true;
        }
        private function lbFilterExists(runId:String,branchId:String):Boolean
        {
            if(runId=="")return branchId=="";
            for(var i:int=0;i<lbRows.length;i++)if(lbRows[i].runId===runId && (branchId=="" || lbRows[i].branchId===branchId))return true;
            return false;
        }
        private function lbGroupTargets():Array
        {
            var targets:Array=[];var seen:Object={};
            for(var i:int=0;i<lbRows.length;i++)
            {
                var row:Object=lbRows[i];if(row.runId=="" || seen["$"+row.branchId])continue;
                seen["$"+row.branchId]=true;
                var node:Object=lbNode("target."+row.branchId,row.runName+" / "+row.branchName);node.libraryAction="move_group";node.runId=row.runId;node.branchId=row.branchId;node.runName=row.runName;node.branchName=row.branchName;targets.push(node);
            }
            return targets;
        }
        private function lbFiltered():void
        {
            var rows:Array=[];var branches:Object={};
            var all:Object=lbNode("filter.all",lbText("all_saves"));all.libraryAction="all_saves";rows.push(all);
            for(var i:int=0;i<lbRows.length;i++)
            {
                var row:Object=lbRows[i];if(row.runId!==lbRunFilter || (lbBranchFilter!="" && row.branchId!==lbBranchFilter))continue;
                if(lbBranchFilter=="" && !branches["$"+row.branchId])
                {
                    branches["$"+row.branchId]=true;
                    var branch:Object=lbNode("filter."+row.branchId,row.branchName);branch.libraryFilterRun=row.runId;branch.libraryFilterBranch=row.branchId;rows.push(branch);
                }
                var node:Object=lbNode("save."+row.index,row.title!=""?row.title:row.displayName!=""?row.displayName:row.filename);node.libraryRow=row;rows.push(node);
            }
            setListData(new DataProvider(rows));
        }
        private function lbShowFilter(runId:String,branchId:String):void
        {
            var serial:int=lbSerial;var read:int=lbRead;var head:String=lbHead;
            if(!lbActive || lbPending!=null || read<=0 || !lbFilterExists(runId,branchId))return;
            lbHomeBoundary();
            if(!lbActive || lbPending!=null || lbSerial!=serial || lbRead!=read || lbHead!==head || lbTop()!==lbEntry)return;
            lbRunFilter=runId;lbBranchFilter=branchId;lbHome();
        }
        private function lbGroupDraftAction(data:Object):void
        {
            var draft:Object=lbDraft;var serial:int=lbSerial;var read:int=lbRead;var head:String=lbHead;
            if(draft==null || !lbActive || lbPending!=null || read<=0)return;
            var mode:Object=data.groupMode;var action:Object=data.libraryAction;
            var runId:Object=data.runId;var branchId:Object=data.branchId;
            if(action=="group_mode")
            {
                if(["preserve","create_run","create_branch"].indexOf(mode)<0)return;
                if(mode=="create_branch" && draft.originalRunId=="")return;
            }
            else if(action=="move_group")
            {if(!lbGroupId(runId,"planner-run:") || !lbGroupId(branchId,"planner-branch:") || runId=="" || branchId=="")return;}
            else return;
            if(lbDraft!==draft || !lbActive || lbPending!=null || lbSerial!=serial || lbRead!=read || lbHead!==head)return;
            if(action=="group_mode")
            {draft.groupAction=mode;draft.runId=draft.originalRunId;draft.branchId=draft.originalBranchId;}
            else
            {
                var target:Object=null;
                for(var i:int=0;i<lbRows.length;i++)if(lbRows[i].runId===runId && lbRows[i].branchId===branchId)target=lbRows[i];
                if(target==null)return;
                draft.groupAction="move";draft.runId=runId;draft.branchId=branchId;draft.runName=target.runName;draft.branchName=target.branchName;
            }
            lbDetail();
        }
