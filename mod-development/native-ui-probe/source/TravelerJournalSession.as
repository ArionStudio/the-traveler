package
{
    /** Offline reconciliation boundary for a caller-owned playthrough.
     * Native active is availability only. Explicit mandatory-AND edge policy is
     * caller evidence, never inferred from journal order or an empty edge list.
     * Native names are exact opaque strings with a 1024-unit suffix bound.
     * Snapshot identities sum quest.id + objective.id + objective.questId,
     * at most 262144 UTF16 code units. Selected catalogue remains at most 64;
     * the independently bounded native snapshot may contain 4096 objectives.
     * No UI, persistence, journal writes, geometry or native navigation calls.
     */
    public final class TravelerJournalSession
    {
        private var core:TravelerItinerary = null;
        private var catalogue:Array = [];
        private var policyCoverage:String = "unknown";
        private var runId:String = "";
        private var configurationEpoch:int = 0;
        private var loadGeneration:int = 0;
        private var requestId:int = 0;
        private var context:String = "";
        private var phase:String = "unconfigured";
        private var reason:String = "unconfigured";
        private var acceptedRevision:int = 0;
        private var acceptedStates:Object = {};
        private var knownCount:int = 0;
        private var matchedCount:int = 0;
        private var absentCount:int = 0;
        private var extraCount:int = 0;

        private function validContext(value:Object):Boolean
        {
            return typeof value == "string" && value.length > 0 && value.length <= 96 && /^[A-Za-z0-9_.:\/-]+$/.test(String(value));
        }

        private function nativeId(value:Object, prefix:String):Boolean
        {
            return typeof value == "string" && String(value).indexOf(prefix) == 0 && value.length > prefix.length && value.length - prefix.length <= 1024;
        }

        private function integer(value:Object, minimum:Number):Boolean
        {
            return typeof value == "number" && isFinite(Number(value)) && Number(value) >= minimum && Number(value) <= 2147483647 && Math.floor(Number(value)) == Number(value);
        }

        private function reject(error:String):Object
        {
            return {applied:false, reason:error, phase:phase, requestId:requestId, context:context};
        }

        private function failCurrent(error:String):Object
        {
            phase = "failed";
            reason = error;
            return reject(error);
        }

        public function configure(playthrough:String, entries:Array, dependencyPolicy:Object):Object
        {
            if (configurationEpoch == 2147483647) return reject("configuration_epoch_exhausted");
            if (!validContext(playthrough) || entries == null || entries.length > 64) return reject("invalid_configuration");
            if (dependencyPolicy == null || dependencyPolicy.verifiedMandatoryEdges !== true ||
                (dependencyPolicy.coverage != "unknown" && dependencyPolicy.coverage != "verified")) return reject("explicit_dependency_policy_required");
            for (var index:int = 0; index < entries.length; index++)
                if (entries[index] == null || !nativeId(entries[index].id, "journal:")) return reject("invalid_objective_identity");
            var candidate:TravelerItinerary = new TravelerItinerary();
            var result:Object = candidate.setCatalogue("configured", entries);
            if (result.applied !== true) return result;
            var copied:Array = [];
            for (var i:int = 0; i < entries.length; i++) copied.push({id:entries[i].id, prerequisites:entries[i].prerequisites.concat()});
            core = candidate;
            catalogue = copied;
            policyCoverage = dependencyPolicy.coverage;
            runId = playthrough;
            configurationEpoch++;
            loadGeneration = requestId = acceptedRevision = 0;
            context = "";
            acceptedStates = {};
            knownCount = matchedCount = absentCount = extraCount = 0;
            phase = "awaiting_snapshot";
            reason = "snapshot_required";
            return {applied:true, phase:phase};
        }

        public function beginRefresh(generation:Object, nonce:Object):Object
        {
            if (core == null) return reject("unconfigured");
            if (!integer(generation, 1) || !integer(nonce, 1) || Number(generation) < loadGeneration || Number(nonce) <= requestId) return reject("stale_refresh_identity");
            loadGeneration = int(generation);
            requestId = int(nonce);
            context = runId + ":e:" + configurationEpoch + ":g:" + loadGeneration;
            phase = "refreshing";
            reason = "snapshot_pending";
            return {applied:true, requestId:requestId, context:context, loadGeneration:loadGeneration};
        }

        private function currentSnapshot(nonce:int, expectedContext:String, owner:TravelerItinerary):Boolean
        {
            return core === owner && phase == "refreshing" && requestId == nonce && context == expectedContext;
        }

        private function rejectSnapshot(error:String, nonce:int, expectedContext:String, owner:TravelerItinerary):Object
        {
            if (!currentSnapshot(nonce, expectedContext, owner)) return reject("superseded_snapshot");
            return failCurrent(error);
        }

        private function validState(value:Object):Boolean
        {
            return value === "active" || value === "completed" || value === "failed";
        }

        public function acceptSnapshot(envelope:Object):Object
        {
            if (core == null || phase != "refreshing") return reject("no_pending_refresh");
            var owner:TravelerItinerary = core;
            var nonce:int = requestId;
            var expectedContext:String = context;
            // Identify ownership before interpreting failure or payload fields.
            if (envelope == null || typeof envelope != "object" || envelope is Array ||
                !integer(envelope.requestId, 1) || envelope.requestId != requestId || envelope.context !== context) return reject("foreign_snapshot");
            if (envelope.schemaVersion !== 1 || envelope.scope !== "activated_quests_revealed_objectives" ||
                envelope.dependencyCoverage !== "unknown" || envelope.eligibilityMeaning !== "native_active_only" ||
                envelope.maxQuests !== 256 || envelope.maxObjectives !== 4096 || typeof envelope.complete != "boolean" ||
                typeof envelope.reason != "string" || !(envelope.quests is Array) || !(envelope.objectives is Array)) return rejectSnapshot("invalid_envelope", nonce, expectedContext, owner);
            if (envelope.complete === true && envelope.reason != "") return rejectSnapshot("contradictory_completion", nonce, expectedContext, owner);
            if (envelope.complete !== true) return rejectSnapshot("incomplete_snapshot", nonce, expectedContext, owner);
            if (envelope.quests.length > 256 || envelope.objectives.length > 4096) return rejectSnapshot("snapshot_bounds", nonce, expectedContext, owner);
            var quests:Object = {};
            var objectives:Object = {};
            var nativeTags:Object = {};
            var identityUnits:int = 0;
            var i:int;
            var row:Object;
            for (i = 0; i < envelope.quests.length; i++)
            {
                row = envelope.quests[i];
                if (row == null || row is Array || !nativeId(row.id, "quest:") ||
                    quests["$" + row.id] != null || typeof row.title != "string" || !integer(row.nativeStatus, 0) || !validState(row.state)) return rejectSnapshot("invalid_quest", nonce, expectedContext, owner);
                identityUnits += row.id.length;
                if (identityUnits > 262144) return rejectSnapshot("identity_payload_bound", nonce, expectedContext, owner);
                nativeTags["$" + String(row.id).substr(6)] = true;
                quests["$" + row.id] = {state:row.state};
            }
            for (i = 0; i < envelope.objectives.length; i++)
            {
                row = envelope.objectives[i];
                if (row == null || row is Array || !nativeId(row.id, "journal:") ||
                    objectives["$" + row.id] != null || !nativeId(row.questId, "quest:") || quests["$" + row.questId] == null ||
                    typeof row.title != "string" || !validState(row.state) || typeof row.completed != "boolean" ||
                    typeof row.eligible != "boolean" || typeof row.nativeActive != "boolean" || typeof row.hasPin != "boolean" ||
                    typeof row.mutuallyExclusive != "boolean" || !integer(row.nativeStatus, 0) || row.dependencyCoverage !== "unknown") return rejectSnapshot("invalid_objective", nonce, expectedContext, owner);
                if (nativeTags["$" + String(row.id).substr(8)] === true) return rejectSnapshot("duplicate_identity", nonce, expectedContext, owner);
                nativeTags["$" + String(row.id).substr(8)] = true;
                identityUnits += row.id.length + row.questId.length;
                if (identityUnits > 262144) return rejectSnapshot("identity_payload_bound", nonce, expectedContext, owner);
                var nativeActive:Boolean = row.state == "active";
                var available:Boolean = nativeActive && quests["$" + row.questId].state == "active";
                if (row.completed !== (row.state == "completed") || row.eligible !== available || row.nativeActive !== nativeActive) return rejectSnapshot("inconsistent_objective_state", nonce, expectedContext, owner);
                objectives["$" + row.id] = {state:row.state, completed:row.completed, nativeActive:nativeActive, available:available, nativeStatus:row.nativeStatus, hasPin:row.hasPin, mutuallyExclusive:row.mutuallyExclusive};
            }
            var projected:Array = [];
            var selected:Object = {};
            var matched:int = 0;
            for (i = 0; i < catalogue.length; i++)
            {
                var id:String = catalogue[i].id;
                row = objectives["$" + id];
                if (row != null)
                {
                    matched++;
                    projected.push({id:id, completed:row.completed, eligible:row.available});
                    selected["$" + id] = row;
                }
                else selected["$" + id] = {state:"unrevealed", completed:false, nativeActive:false, available:false, nativeStatus:null, hasPin:false, mutuallyExclusive:false};
            }
            if (!currentSnapshot(nonce, expectedContext, owner)) return reject("superseded_snapshot");
            var result:Object = core.applySnapshot("epoch:" + configurationEpoch + ":load:" + loadGeneration + ":request:" + requestId, projected);
            if (result.applied !== true) return rejectSnapshot("reconciliation_rejected", nonce, expectedContext, owner);
            acceptedStates = selected;
            acceptedRevision = result.revision;
            knownCount = envelope.objectives.length;
            matchedCount = matched;
            absentCount = catalogue.length - matched;
            extraCount = knownCount - matched;
            phase = "ready";
            reason = "snapshot_accepted";
            // Core proposals from a refresh are not navigation evidence when
            // the configured dependency coverage remains unknown.
            if (policyCoverage != "verified" && result.hasOwnProperty("proposal")) delete result.proposal;
            return result;
        }

        public function failRefresh(nonce:Object, expectedContext:String):Object
        {
            if (phase != "refreshing" || !integer(nonce, 1) || nonce != requestId || expectedContext != context) return reject("foreign_failure");
            return failCurrent("refresh_failed");
        }

        private function editable():Boolean
        {
            return core != null && phase == "ready";
        }

        private function editResult(result:Object):Object
        {
            acceptedRevision = result.revision;
            return result;
        }

        public function add(id:String):Object
        {
            if (!editable()) return reject("fresh_snapshot_required");
            return editResult(core.add(id));
        }

        public function remove(id:String):Object
        {
            if (!editable()) return reject("fresh_snapshot_required");
            return editResult(core.remove(id));
        }

        public function move(id:String, index:int):Object
        {
            if (!editable()) return reject("fresh_snapshot_required");
            return editResult(core.move(id, index));
        }

        public function acceptProposal(id:int, revision:int, expectedContext:String):Object
        {
            if (!editable()) return reject("fresh_snapshot_required");
            return editResult(core.acceptProposal(id, revision, expectedContext));
        }

        private function dependencyReady(id:String):Boolean
        {
            if (!editable() || policyCoverage != "verified" || acceptedStates["$" + id] == null || acceptedStates["$" + id].available !== true) return false;
            for (var i:int = 0; i < catalogue.length; i++)
                if (catalogue[i].id == id)
                    for (var j:int = 0; j < catalogue[i].prerequisites.length; j++)
                    {
                        var dependency:Object = acceptedStates["$" + catalogue[i].prerequisites[j]];
                        if (dependency == null || dependency.completed !== true) return false;
                    }
            return true;
        }

        public function getView():Object
        {
            var fresh:Boolean = editable();
            var rows:Array = [];
            var saved:Array = core != null ? core.getRows() : [];
            for (var i:int = 0; i < saved.length; i++)
            {
                var data:Object = fresh ? acceptedStates["$" + saved[i].id] : null;
                rows.push({id:saved[i].id, completed:fresh ? saved[i].completed : null, nativeActive:data != null ? data.nativeActive : null,
                    state:data != null ? data.state : "unknown", nativeStatus:data != null ? data.nativeStatus : null, hasPin:data != null ? data.hasPin : null, mutuallyExclusive:data != null ? data.mutuallyExclusive : null, available:data != null ? data.available : null, dependencyReady:dependencyReady(saved[i].id), stale:!fresh});
            }
            var candidate:String = fresh ? core.getNext() : "";
            var next:String = dependencyReady(candidate) ? candidate : "";
            return {runId:runId, configurationEpoch:configurationEpoch, loadGeneration:loadGeneration, requestId:requestId, context:context, phase:phase, reason:reason,
                fresh:fresh, canEdit:fresh, canSuggestNext:next != "", canNavigate:false, rows:rows, suggestions:fresh ? core.getSuggestions() : [], next:next,
                candidateNext:candidate, revision:acceptedRevision, configuredCount:catalogue.length, catalogueBound:64,
                scope:"activated_quests_revealed_objectives", nativeDependencyCoverage:"unknown", configuredDependencyCoverage:policyCoverage,
                verifiedMandatoryEdges:core != null, knownObjectiveCount:fresh ? knownCount : null, matchedCount:fresh ? matchedCount : null,
                absentCount:fresh ? absentCount : null, extraObjectiveCount:fresh ? extraCount : null, absentAuthoritative:fresh,
                nativeStatusSemantics:"opaque_native_enum", persistenceVerified:false, nativeNavigationVerified:false};
        }
    }
}
