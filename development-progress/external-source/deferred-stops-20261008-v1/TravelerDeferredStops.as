package
{
    /** Activity deferral metadata for ONE declared run/load owner. No native
     * writes, clock advancement, persistence, visit detection or route geometry.
     * A caller must invalidate stale data and supply fresh, reconciled snapshots.
     * Region visit serials require separately verified visit evidence: entering a
     * world, panning a map or refreshing a panel does not establish a revisit.
     * Unknown dependencies remain unknown; skipping is guidance, never safety
     * certification. Cutoff warnings are deliberately outside this filter.
     * Grouped-visit actions are unsupported until real visit membership exists.
     */
    public final class TravelerDeferredStops
    {
        private var selector:TravelerNextDestination;
        private var owner:String = "";
        private var loadSerial:int = 0;
        private var revision:int = 0;
        private var sequence:int = 0;
        private var ready:Boolean = false;
        private var rows:Array = [];
        private var records:Array = [];
        private var evidence:Array = [];
        private var visits:Array = [];
        private var visitHistory:Array = [];
        private var playerLevel:Object = null;
        private var mode:String = "";

        public function TravelerDeferredStops()
        {
            super();
            selector = new TravelerNextDestination();
        }
        private function fail(reason:String):Object
        { return {applied:false,reason:reason,revision:revision,sequence:sequence,canNavigate:false}; }
        private function positive(value:Object):Boolean
        { return typeof value=="number" && isFinite(Number(value)) && Number(value)==int(value) && value>0 && value<=2147483647; }
        private function text(value:Object,max:int):Boolean
        { return typeof value=="string" && value.length>0 && value.length<=max; }
        private function identity(value:Object,prefix:String):Boolean
        { return text(value,prefix.length+1024) && value.indexOf(prefix)==0 && value.length>prefix.length; }
        private function pair(a:Object,b:Object):Boolean
        { return a.questId===b.questId && a.id===b.id; }
        private function index(list:Array,item:Object):int
        {
            for(var i:int=0;i<list.length;i++) if(pair(list[i],item)) return i;
            return -1;
        }
        private function visit(list:Array,id:String):Object
        {
            for(var i:int=0;i<list.length;i++) if(list[i].regionId===id) return list[i];
            return null;
        }
        private function facts(item:Object):Object
        {
            var at:int=index(evidence,item);
            return at<0 ? {prerequisite:"unknown",forced:"unknown",regionId:null,regionVerified:false} : evidence[at];
        }
        private function conflict(row:Object,fact:Object):Boolean
        { return row.reason==="verified_constraint_blocked" || fact.prerequisite==="conflict" || fact.forced==="required"; }
        private function current(expectedSequence:Object,expectedRevision:Object):Boolean
        { return ready && expectedSequence===sequence && expectedRevision===revision && revision<2147483647; }

        public function start(runOwner:String,nativeLoadSerial:int):Object
        {
            if(owner!="" || !text(runOwner,96) || !positive(nativeLoadSerial)) return fail("invalid_or_existing_owner");
            owner=runOwner;loadSerial=nativeLoadSerial;revision=1;
            return {applied:true,reason:"",revision:revision,sequence:sequence,persistenceVerified:false};
        }
        public function invalidate():Object
        {
            if(revision>=2147483647) return fail("revision_exhausted");
            ready=false;revision++;
            return {applied:true,reason:"",revision:revision,sequence:sequence};
        }
        public function refresh(snapshot:Object):Object
        {
            var before:int=revision;
            if(owner=="" || before>=2147483647 || snapshot==null || snapshot is Array ||
                snapshot.runOwner!==owner || snapshot.loadSerial!==loadSerial || !positive(snapshot.sequence) || snapshot.sequence<=sequence)
                return fail("foreign_or_stale_snapshot");
            var nextSequence:int=int(snapshot.sequence);
            var projection:Object=snapshot.projection;
            if(projection==null || projection is Array) return fail("invalid_projection");
            var nextMode:Object=projection.mode;
            var projectionRows:Object=projection.rows;
            if(projection.applied!==true || !(projectionRows is Array) || projectionRows.length>(nextMode==="manual"?64:4096))
                return fail("invalid_projection");
            var rowCount:int=projectionRows.length;
            var nextLevel:Object=snapshot.playerLevel;
            if(nextLevel!==null && (!positive(nextLevel) || nextLevel>1000)) return fail("invalid_player_level");
            var suppliedVisits:Object=snapshot.regionVisits;
            var suppliedFacts:Object=snapshot.constraints;
            if(!(suppliedVisits is Array) || suppliedVisits.length>256 || !(suppliedFacts is Array) || suppliedFacts.length>4096)
                return fail("invalid_progress_or_constraints");
            var visitCount:int=suppliedVisits.length;
            var factCount:int=suppliedFacts.length;
            var nextRows:Array=[];
            var nextVisits:Array=[];
            var nextFacts:Array=[];
            var nextHistory:Array=visitHistory.concat();
            var units:int=0;
            var i:int;
            var value:Object;
            for(i=0;i<rowCount;i++)
            {
                value=projectionRows[i];
                if(value==null || value is Array) return fail("invalid_projection");
                nextRows.push({questId:value.questId,id:value.id,completed:value.completed,nativeAvailable:value.nativeAvailable,
                    postponed:value.postponed,conditional:value.conditional,automaticSelectable:value.automaticSelectable,reason:value.reason});
            }
            var checked:Object=selector.select({applied:true,mode:nextMode,rows:nextRows});
            if(checked.applied!==true) return fail("invalid_projection");
            for(i=0;i<visitCount;i++)
            {
                value=suppliedVisits[i];
                if(value==null || value is Array) return fail("invalid_region_visit");
                var visitCopy:Object={regionId:value.regionId,visitSerial:value.visitSerial,sourceReference:value.sourceReference};
                if(!text(visitCopy.regionId,1024) || !positive(visitCopy.visitSerial) ||
                    !text(visitCopy.sourceReference,1024) || visit(nextVisits,visitCopy.regionId)!=null) return fail("invalid_region_visit");
                var previous:Object=visit(visitHistory,visitCopy.regionId);
                if(previous!=null && visitCopy.visitSerial<previous.visitSerial) return fail("region_visit_regressed");
                units+=visitCopy.regionId.length+visitCopy.sourceReference.length;
                nextVisits.push(visitCopy);
                previous=visit(nextHistory,visitCopy.regionId);
                if(previous!=null) nextHistory[nextHistory.indexOf(previous)]=visitCopy;
                else nextHistory.push(visitCopy);
            }
            if(nextHistory.length>256) return fail("region_history_bound");
            for(i=0;i<factCount;i++)
            {
                value=suppliedFacts[i];
                if(value==null || value is Array) return fail("invalid_constraint_evidence");
                var factCopy:Object={questId:value.questId,id:value.id,prerequisite:value.prerequisite,forced:value.forced,
                    regionId:value.regionId,regionVerified:value.regionVerified,sourceReference:value.sourceReference};
                if(!identity(factCopy.questId,"quest:") || !identity(factCopy.id,"journal:") ||
                    index(nextRows,factCopy)<0 || index(nextFacts,factCopy)>=0 || !text(factCopy.sourceReference,1024) ||
                    (factCopy.prerequisite!=="clear" && factCopy.prerequisite!=="conflict" && factCopy.prerequisite!=="unknown") ||
                    (factCopy.forced!=="interruptible" && factCopy.forced!=="required" && factCopy.forced!=="unknown") ||
                    typeof factCopy.regionVerified!="boolean" || (factCopy.regionVerified ? !text(factCopy.regionId,1024) : factCopy.regionId!==null))
                    return fail("invalid_constraint_evidence");
                units+=factCopy.questId.length+factCopy.id.length+factCopy.sourceReference.length+(factCopy.regionVerified?factCopy.regionId.length:0);
                nextFacts.push(factCopy);
            }
            if(units>262144) return fail("evidence_payload_bound");
            var nextRecords:Array=[];
            var restored:int=0;
            for(i=0;i<records.length;i++)
            {
                value=records[i];
                var currentVisit:Object=visit(nextVisits,value.regionId);
                var returned:Boolean=(value.condition==="next_level" && nextLevel!==null && nextLevel>value.level) ||
                    (value.condition==="next_region_visit" && currentVisit!=null && currentVisit.visitSerial>value.visitSerial);
                if(returned) restored++;
                else nextRecords.push(value);
            }
            // Object getters may re-enter this pure core. Never overwrite newer
            // metadata, an invalidation, or a separately accepted snapshot.
            var finalOwner:Object=snapshot.runOwner;
            var finalLoad:Object=snapshot.loadSerial;
            var finalSequence:Object=snapshot.sequence;
            if(revision!==before || finalOwner!==owner || finalLoad!==loadSerial || finalSequence!==nextSequence ||
                projectionRows.length!==rowCount || suppliedVisits.length!==visitCount || suppliedFacts.length!==factCount)
                return fail("superseded_snapshot");
            rows=nextRows;evidence=nextFacts;visits=nextVisits;visitHistory=nextHistory;records=nextRecords;
            playerLevel=nextLevel;mode=nextMode;sequence=nextSequence;ready=true;revision++;
            return {applied:true,reason:"",revision:revision,sequence:sequence,restored:restored,canNavigate:false};
        }
        public function deferActivity(questId:String,id:String,condition:String,expectedSequence:int,expectedRevision:int):Object
        {
            if(!current(expectedSequence,expectedRevision)) return fail("stale_context");
            if(condition!=="next_level" && condition!=="next_region_visit" && condition!=="manual") return fail("invalid_condition");
            var key:Object={questId:questId,id:id};
            var at:int=index(rows,key);
            if(at<0) return fail("unknown_activity");
            var row:Object=rows[at];
            var fact:Object=facts(row);
            if(row.completed || !row.nativeAvailable) return fail("activity_not_available");
            if(conflict(row,fact)) return fail("verified_constraint_conflict");
            if(row.conditional) return fail("choice_required");
            if(condition==="next_level" && playerLevel===null) return fail("player_level_unknown");
            var knownVisit:Object=visit(visits,fact.regionId);
            if(condition==="next_region_visit" && (!fact.regionVerified || knownVisit==null)) return fail("verified_region_visit_required");
            var existing:int=index(records,key);
            if(existing<0 && records.length>=64) return fail("deferral_capacity");
            var record:Object={questId:questId,id:id,condition:condition,level:playerLevel,
                regionId:condition==="next_region_visit"?fact.regionId:null,visitSerial:condition==="next_region_visit"?knownVisit.visitSerial:0};
            if(existing>=0) records[existing]=record;else records.push(record);
            revision++;
            return {applied:true,reason:"",revision:revision,sequence:sequence,
                constraintCoverage:fact.prerequisite==="clear" && fact.forced==="interruptible"?"verified":"unknown",
                gameFactsChanged:false,warningsUnaffected:true,canNavigate:false};
        }
        public function restoreActivity(questId:String,id:String,expectedSequence:int,expectedRevision:int):Object
        {
            if(!current(expectedSequence,expectedRevision)) return fail("stale_context");
            var at:int=index(records,{questId:questId,id:id});
            if(at<0) return fail("not_deferred");
            records.splice(at,1);revision++;
            return {applied:true,reason:"",revision:revision,sequence:sequence,gameFactsChanged:false};
        }
        public function getView():Object
        {
            var copy:Array=[];
            for(var i:int=0;i<records.length;i++)
            {
                var record:Object=records[i];
                copy.push({questId:record.questId,id:record.id,condition:record.condition,level:record.level,regionId:record.regionId,visitSerial:record.visitSerial});
            }
            return {runOwner:owner,loadSerial:loadSerial,revision:revision,sequence:sequence,ready:ready,records:copy,
                scope:"activity_metadata_only",groupedVisitsSupported:false,persistenceVerified:false,canNavigate:false};
        }
        public function guidance(expectedSequence:int,expectedRevision:int):Object
        {
            if(!current(expectedSequence,expectedRevision)) return fail("stale_context");
            var filtered:Array=[];
            var output:Array=[];
            var skipped:int=0;
            var unknown:int=0;
            for(var i:int=0;i<rows.length;i++)
            {
                var row:Object=rows[i];
                var fact:Object=facts(row);
                var deferred:Boolean=index(records,row)>=0;
                var blocked:Boolean=deferred && conflict(row,fact);
                var skip:Boolean=deferred && !row.completed && row.nativeAvailable && !row.conditional && !blocked;
                var uncertain:Boolean=deferred && (fact.prerequisite!=="clear" || fact.forced!=="interruptible");
                output.push({questId:row.questId,id:row.id,orderIndex:i,completed:row.completed,nativeAvailable:row.nativeAvailable,
                    deferred:deferred,skippedForGuidance:skip,constraintConflict:blocked,constraintsUnknown:uncertain});
                if(uncertain) unknown++;
                if(skip) {skipped++;continue;}
                filtered.push({questId:row.questId,id:row.id,completed:row.completed,nativeAvailable:row.nativeAvailable,
                    postponed:row.postponed,conditional:row.conditional,automaticSelectable:blocked?false:row.automaticSelectable,
                    reason:blocked && !row.completed && row.nativeAvailable?"verified_constraint_blocked":row.reason});
            }
            var selected:Object=selector.select({applied:true,mode:mode,rows:filtered});
            if(selected.applied!==true) return fail("invalid_guidance");
            if(selected.destination!=null) selected.destination.orderIndex=index(rows,selected.destination);
            return {applied:true,reason:selected.reason,destination:selected.destination,rows:output,skippedDeferred:skipped,
                unknownConstraintCount:unknown,revision:revision,sequence:sequence,manualOrderPreserved:mode==="manual",
                warningsUnaffected:true,dependencyCertified:false,gameFactsChanged:false,optimized:false,canNavigate:false,persistenceVerified:false};
        }
    }
}
