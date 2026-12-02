package
{
    /** Ordered candidate selection only. No geometry, optimization, membership,
     * completion inference, tracking or game writes. Callers own live freshness.
     */
    public final class TravelerNextDestination
    {
        public function TravelerNextDestination() { super(); }
        private function fail(reason:String):Object
        {
            return {applied:false,reason:reason,destination:null,canNavigate:false};
        }
        private function identity(value:Object,prefix:String):Boolean
        {
            return typeof value=="string" && value.indexOf(prefix)==0 && value.length>prefix.length && value.length<=prefix.length+1024;
        }
        public function select(projection:Object):Object
        {
            if(projection==null || projection is Array || projection.applied!==true ||
                (projection.mode!=="manual" && projection.mode!=="automatic_candidates") || !(projection.rows is Array) ||
                projection.rows.length>(projection.mode=="manual"?64:4096)) return fail("invalid_projection");
            var rows:Array=[];
            var seen:Object={};
            var identityUnits:int=0;
            for(var i:int=0;i<projection.rows.length;i++)
            {
                var source:Object=projection.rows[i];
                if(source==null || source is Array) return fail("invalid_row");
                var questId:Object=source.questId;
                var id:Object=source.id;
                var completed:Object=source.completed;
                var available:Object=source.nativeAvailable;
                var postponed:Object=source.postponed;
                var conditional:Object=source.conditional;
                var selectable:Object=source.automaticSelectable;
                var reason:Object=source.reason;
                if(!identity(questId,"quest:") || !identity(id,"journal:") || typeof completed!="boolean" || typeof available!="boolean" ||
                    typeof postponed!="boolean" || typeof conditional!="boolean" || typeof selectable!="boolean" || typeof reason!="string" ||
                    (reason!="completed" && reason!="native_unavailable" && reason!="outside_knowledge_scope" && reason!="verified_constraint_blocked" && reason!="postponed_level" && reason!="candidate")) return fail("invalid_row");
                identityUnits+=questId.length+id.length;
                if(identityUnits>262144) return fail("identity_payload_bound");
                if(seen["$"+questId]==null) seen["$"+questId]={};
                if(seen["$"+questId]["$"+id]===true) return fail("duplicate_pair");
                seen["$"+questId]["$"+id]=true;
                if((completed && reason!="completed") || (!completed && reason=="completed") ||
                    (!completed && !available && reason!="native_unavailable") || ((completed || available) && reason=="native_unavailable") ||
                    (selectable && (completed || !available || postponed || conditional || reason!="candidate")) ||
                    (!completed && available && postponed && reason!=="postponed_level" && reason!=="verified_constraint_blocked")) return fail("inconsistent_row");
                rows.push({questId:questId,id:id,completed:completed,available:available,postponed:postponed,conditional:conditional,selectable:selectable,reason:reason,orderIndex:i});
            }
            var completedCount:int=0;
            var unavailableCount:int=0;
            var deferredCount:int=0;
            var destination:Object=null;
            var outcome:String="no_remaining_candidate";
            for(i=0;i<rows.length;i++)
            {
                var row:Object=rows[i];
                if(row.completed) {completedCount++;continue;}
                if(!row.available) {unavailableCount++;continue;}
                if(row.postponed && row.reason=="postponed_level") {deferredCount++;continue;}
                if(row.reason=="verified_constraint_blocked") {outcome="verified_constraint_blocked";break;}
                if(row.conditional) {outcome="choice_required";break;}
                if(!row.selectable) {outcome=row.reason=="verified_constraint_blocked"?"verified_constraint_blocked":"candidate_not_selected";break;}
                destination={questId:row.questId,id:row.id,orderIndex:row.orderIndex};
                outcome="ordered_candidate";
                break;
            }
            return {applied:true,reason:outcome,destination:destination,skippedCompleted:completedCount,skippedUnavailable:unavailableCount,
                skippedDeferred:deferredCount,manualOrderPreserved:projection.mode=="manual",optimized:false,canNavigate:false,groundVerified:false};
        }
    }
}
