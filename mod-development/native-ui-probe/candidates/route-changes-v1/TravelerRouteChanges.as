package
{
    // Compact/expanded Map metadata. Never cutoff suppression or routing authority.
    public final class TravelerRouteChanges
    {
        private var scope:Object=null;
        private var pending:int=0;
        private var lastRequest:int=0;
        private var epoch:int=0;
        private var rows:Array=[];
        public function TravelerRouteChanges() { super(); }
        private function integer(v:Object,lo:int,hi:int):Boolean
        { return typeof v=="number" && isFinite(Number(v)) && Math.floor(Number(v))==Number(v) && Number(v)>=lo && Number(v)<=hi; }
        private function identity(v:Object,prefix:String):Boolean
        { return typeof v=="string" && v.length>prefix.length && v.length<=prefix.length+1024 && v.indexOf(prefix)==0; }
        private function reason(v:Object):Boolean
        { return typeof v=="string" && ["native_selected_order_reconciled","fresh_native_geometry","previous_stop_completed","previous_stop_unavailable","choice_required","region_producer_unavailable","no_remaining_destination","no_pin","ambiguous_native_markers","no_visible_native_pin","objective_unavailable","outside_current_world_or_unresolved","outside_streamed_range","no_path_within_streamed_corridor","endpoint_not_walkable","endpoint_floor_mismatch","endpoint_unavailable","endpoint_changed","search_area_or_invalid_radius","search_area_or_invalid_position","native_pin_identity_mismatch","checkpoint_or_player_changed","native_context_changed","job_expired","search_expired","selection_change_cap","start_drift_restart_cap","frame_budget","frame_budget_or_context","adoption_failed","coverage_unavailable"].indexOf(v)>=0; }
        public function open(owner:String,generation:int,load:int,revision:int,deferralRevision:int):Boolean
        {
            if(owner==null || owner.length==0 || owner.length>96 || generation<=0 || load<=0 || revision<0 || deferralRevision<0 || epoch>=2147483647)return false;
            epoch++;scope={owner:owner,generation:generation,load:load,revision:revision,deferralRevision:deferralRevision};rows=[];pending=0;return true;
        }
        public function close():void { if(epoch<2147483647)epoch++;scope=null;rows=[];pending=0; }
        public function begin(requestId:int):Object
        {
            if(scope==null || requestId<=lastRequest)return null;
            lastRequest=requestId;pending=requestId;
            return {requestId:requestId,context:scope.owner+":g:"+scope.generation+":route-changes",owner:scope.owner,generation:scope.generation,loadSerial:scope.load,checkpointRevision:scope.revision,deferralRevision:scope.deferralRevision};
        }
        public function receive(data:Object):Boolean
        {
            var bound:Object=scope;var request:int=pending;var before:int=epoch;
            if(bound==null || request<=0 || data==null || data is Array)return false;
            var envelope:Object={schemaVersion:data.schemaVersion,requestId:data.requestId,context:data.context,owner:data.owner,bindingGeneration:data.bindingGeneration,loadSerial:data.loadSerial,checkpointRevision:data.checkpointRevision,deferralRevision:data.deferralRevision,historySerial:data.historySerial,success:data.success,authority:data.authority,records:data.records};
            if(envelope.schemaVersion!==1 || envelope.requestId!==request || envelope.context!==bound.owner+":g:"+bound.generation+":route-changes" || envelope.owner!==bound.owner || envelope.bindingGeneration!==bound.generation || envelope.loadSerial!==bound.load || envelope.checkpointRevision!==bound.revision || envelope.deferralRevision!==bound.deferralRevision || envelope.success!==true || envelope.authority!==false || !integer(envelope.historySerial,0,2147483647) || !(envelope.records is Array) || envelope.records.length>16)return false;
            var count:int=envelope.records.length;var copy:Array=[];var last:int=0;var units:int=0;
            for(var i:int=0;i<count;i++)
            {
                var source:Object=envelope.records[i];if(source==null || source is Array)return false;
                var row:Object={sequence:source.sequence,loadSerial:source.loadSerial,checkpointRevision:source.checkpointRevision,deferralRevision:source.deferralRevision,fromOrdinal:source.fromOrdinal,ordinal:source.ordinal,kind:source.kind,reason:source.reason,fromQuestId:source.fromQuestId,fromObjectiveId:source.fromObjectiveId,questId:source.questId,objectiveId:source.objectiveId};
                if(!integer(row.sequence,last+1,int(envelope.historySerial)) || row.loadSerial!==bound.load || !integer(row.checkpointRevision,0,bound.revision) || !integer(row.deferralRevision,0,bound.deferralRevision) || !integer(row.fromOrdinal,0,63) || !integer(row.ordinal,-1,63) || !identity(row.fromQuestId,"quest:") || !identity(row.fromObjectiveId,"journal:") || !reason(row.reason))return false;
                if(row.kind!="destination_changed" && row.kind!="geometry_refreshed" && row.kind!="guidance_unavailable")return false;
                if(row.kind=="guidance_unavailable") { if(row.questId!=="" || row.objectiveId!=="" || row.ordinal!==-1)return false; }
                else if(!identity(row.questId,"quest:") || !identity(row.objectiveId,"journal:") || row.ordinal<0)return false;
                if(row.kind=="geometry_refreshed" && (row.fromQuestId!==row.questId || row.fromObjectiveId!==row.objectiveId || row.reason!=="fresh_native_geometry"))return false;
                if(row.kind=="destination_changed" && row.fromQuestId===row.questId && row.fromObjectiveId===row.objectiveId)return false;
                var destinationReason:Boolean=["native_selected_order_reconciled","previous_stop_completed","previous_stop_unavailable"].indexOf(row.reason)>=0;
                if(row.kind=="destination_changed" && !destinationReason)return false;
                if(row.kind=="guidance_unavailable" && (destinationReason || row.reason=="fresh_native_geometry"))return false;
                units+=row.fromQuestId.length+row.fromObjectiveId.length+row.questId.length+row.objectiveId.length;if(units>262144)return false;
                last=row.sequence;copy.push(row);
            }
            var finalCount:int=envelope.records.length;
            if(finalCount!=count || scope!==bound || pending!==request || epoch!=before)return false;
            rows=copy;pending=0;return true;
        }
        public function view(expanded:Boolean=false):Object
        {
            var copy:Array=[];
            for(var i:int=0;i<rows.length;i++)
            {
                var row:Object=rows[i];copy.push({sequence:row.sequence,kind:row.kind,reason:row.reason,fromQuestId:row.fromQuestId,fromObjectiveId:row.fromObjectiveId,questId:row.questId,objectiveId:row.objectiveId,fromOrdinal:row.fromOrdinal,ordinal:row.ordinal});
            }
            return {available:scope!=null,pending:pending>0,latest:copy.length>0?copy[copy.length-1]:null,records:expanded?copy:[],routingAuthority:false,cutoffAlertsSuppressed:false,storyCoverageVerified:false};
        }
    }
}
