package
{
    /** Owned data adapter only. No map display, itinerary membership or journal writes.
     * Caller supplies a real owner/load generation; these strings do not detect saves.
     * Complete means the bounded activated/revealed journal query, not future coverage.
     * Return values are plain text/data. The native UI caller owns safe text rendering.
     */
    public final class TravelerJournalBrowser
    {
        private var owner:String = "";
        private var generation:int = 0;
        private var epoch:int = 0;
        private var lastNonce:int = 0;
        private var requestId:int = 0;
        private var context:String = "";
        private var phase:String = "closed";
        private var reason:String = "closed";
        private var rows:Array = [];
        private var selectedId:String = "";
        private var selectedQuestId:String = "";
        private var detailId:int = 0;
        private var detailContext:String = "";
        private var detailPhase:String = "unrequested";
        private var detailReason:String = "";
        private var detailNativeReason:String = "";
        private var details:Object = null;

        private function integer(value:Object, minimum:Number):Boolean
        {
            return typeof value == "number" && isFinite(Number(value)) && Number(value) >= minimum && Number(value) <= 2147483647 && Math.floor(Number(value)) == Number(value);
        }

        private function identity(value:Object, prefix:String):Boolean
        {
            // A native script tag is an opaque engine name, not an identifier
            // grammar. Typed Flash strings preserve punctuation and Unicode.
            return typeof value == "string" && value.length > prefix.length && value.length - prefix.length <= 1024 && String(value).indexOf(prefix) == 0;
        }

        private function state(value:Object):Boolean
        {
            return value === "active" || value === "completed" || value === "failed";
        }

        private function text(value:Object, maximum:int):Boolean
        {
            return typeof value == "string" && value.length <= maximum;
        }

        private function reject(error:String):Object
        {
            return {applied:false, reason:error, phase:phase};
        }

        private function cancelDetails():void
        {
            detailId = 0;
            detailContext = "";
            detailPhase = "unrequested";
            detailReason = "";
            detailNativeReason = "";
            details = null;
        }

        public function open(sourceOwner:Object, loadGeneration:Object):Object
        {
            if (epoch == 2147483647) return reject("epoch_exhausted");
            if (!text(sourceOwner, 80) || sourceOwner.length == 0 || !/^[A-Za-z0-9_.:\/-]+$/.test(String(sourceOwner)) || !integer(loadGeneration, 1)) return reject("invalid_owner");
            if (sourceOwner === owner && Number(loadGeneration) < generation) return reject("stale_generation");
            if (sourceOwner !== owner)
            {
                rows = [];
                selectedId = selectedQuestId = "";
            }
            owner = String(sourceOwner);
            generation = int(loadGeneration);
            epoch++;
            requestId = 0;
            context = "";
            phase = "awaiting_snapshot";
            reason = "snapshot_required";
            cancelDetails();
            return {applied:true, epoch:epoch, generation:generation};
        }

        public function close():Object
        {
            phase = "closed";
            reason = "closed";
            requestId = 0;
            context = "";
            cancelDetails();
            return {applied:true, phase:phase};
        }

        public function beginRefresh(nonce:Object):Object
        {
            if (phase == "closed") return reject("closed");
            if (!integer(nonce, 1) || Number(nonce) <= lastNonce) return reject("stale_nonce");
            lastNonce = requestId = int(nonce);
            context = owner + ":e:" + epoch + ":g:" + generation + ":catalogue";
            phase = "refreshing";
            reason = "snapshot_pending";
            cancelDetails();
            return {applied:true, requestId:requestId, context:context};
        }

        private function currentSnapshot(nonce:int, expectedContext:String):Boolean
        {
            return phase == "refreshing" && requestId == nonce && context == expectedContext;
        }

        private function failSnapshot(error:String, nonce:int, expectedContext:String):Object
        {
            if (!currentSnapshot(nonce, expectedContext)) return reject("superseded_snapshot");
            phase = "failed";
            reason = error;
            cancelDetails();
            return reject(error);
        }

        public function failRefresh(nonce:Object, expectedContext:Object):Object
        {
            if (!integer(nonce, 1) || typeof expectedContext != "string" || !currentSnapshot(int(nonce), String(expectedContext))) return reject("foreign_failure");
            return failSnapshot("refresh_failed", int(nonce), String(expectedContext));
        }

        public function acceptSnapshot(envelope:Object):Object
        {
            if (phase != "refreshing") return reject("no_pending_refresh");
            var nonce:int = requestId;
            var expectedContext:String = context;
            if (envelope == null || typeof envelope != "object" || envelope is Array || !integer(envelope.requestId, 1) || envelope.requestId !== nonce || envelope.context !== expectedContext) return reject("foreign_snapshot");
            if (envelope.schemaVersion !== 1 || envelope.scope !== "activated_quests_revealed_objectives" || envelope.dependencyCoverage !== "unknown" || envelope.eligibilityMeaning !== "native_active_only" || envelope.maxQuests !== 256 || envelope.maxObjectives !== 4096 || typeof envelope.complete != "boolean" || !text(envelope.reason, 128) || !(envelope.quests is Array) || !(envelope.objectives is Array)) return failSnapshot("invalid_envelope", nonce, expectedContext);
            if (envelope.complete !== true) return failSnapshot("incomplete_snapshot", nonce, expectedContext);
            if (envelope.reason != "") return failSnapshot("contradictory_completion", nonce, expectedContext);
            if (envelope.quests.length > 256 || envelope.objectives.length > 4096) return failSnapshot("snapshot_bounds", nonce, expectedContext);
            var quests:Object = {};
            var seen:Object = {};
            var seenTags:Object = {};
            var candidate:Array = [];
            var i:int;
            var row:Object;
            var totalText:int = 0;
            var totalIdentity:int = 0;
            for (i = 0; i < envelope.quests.length; i++)
            {
                row = envelope.quests[i];
                if (row == null || typeof row != "object" || row is Array || !identity(row.id, "quest:") || quests["$" + row.id] != null || !text(row.title, 4096) || !state(row.state) || !integer(row.nativeStatus, 0)) return failSnapshot("invalid_quest", nonce, expectedContext);
                seenTags["$" + String(row.id).substr(6)] = true;
                totalIdentity += row.id.length;
                if (totalIdentity > 262144) return failSnapshot("identity_payload_bound", nonce, expectedContext);
                totalText += row.title.length;
                if (totalText > 1048576) return failSnapshot("text_bound", nonce, expectedContext);
                quests["$" + row.id] = {title:row.title, state:row.state, nativeStatus:row.nativeStatus};
            }
            for (i = 0; i < envelope.objectives.length; i++)
            {
                row = envelope.objectives[i];
                if (row == null || typeof row != "object" || row is Array || !identity(row.id, "journal:") || seen["$" + row.id] != null || seenTags["$" + String(row.id).substr(8)] != null || !identity(row.questId, "quest:") || quests["$" + row.questId] == null || !text(row.title, 4096) || !state(row.state) || !integer(row.nativeStatus, 0) || typeof row.completed != "boolean" || typeof row.eligible != "boolean" || typeof row.nativeActive != "boolean" || typeof row.hasPin != "boolean" || typeof row.mutuallyExclusive != "boolean" || row.dependencyCoverage !== "unknown") return failSnapshot("invalid_objective", nonce, expectedContext);
                var parent:Object = quests["$" + row.questId];
                totalIdentity += row.id.length + row.questId.length;
                if (totalIdentity > 262144) return failSnapshot("identity_payload_bound", nonce, expectedContext);
                var active:Boolean = row.state == "active";
                var available:Boolean = active && parent.state == "active";
                if (row.completed !== (row.state == "completed") || row.nativeActive !== active || row.eligible !== available) return failSnapshot("inconsistent_state", nonce, expectedContext);
                totalText += row.title.length;
                if (totalText > 1048576) return failSnapshot("text_bound", nonce, expectedContext);
                seen["$" + row.id] = true;
                seenTags["$" + String(row.id).substr(8)] = true;
                candidate.push({id:row.id, questId:row.questId, title:row.title, questTitle:parent.title, state:row.state, questState:parent.state, nativeStatus:row.nativeStatus, questNativeStatus:parent.nativeStatus, completed:row.completed, nativeActive:active, available:available, hasPin:row.hasPin, mutuallyExclusive:row.mutuallyExclusive});
            }
            if (!currentSnapshot(nonce, expectedContext)) return reject("superseded_snapshot");
            rows = candidate;
            var found:Boolean = false;
            for (i = 0; i < rows.length; i++)
                if (rows[i].id === selectedId && rows[i].questId === selectedQuestId) { found = true; break; }
            if (!found)
            {
                selectedId = rows.length > 0 ? rows[0].id : "";
                selectedQuestId = rows.length > 0 ? rows[0].questId : "";
            }
            phase = "ready";
            reason = "snapshot_accepted";
            return {applied:true, count:rows.length, selectedId:selectedId, selectedQuestId:selectedQuestId};
        }

        private function selection():Object
        {
            for (var i:int = 0; i < rows.length; i++)
                if (rows[i].id === selectedId && rows[i].questId === selectedQuestId) return rows[i];
            return null;
        }

        public function select(questId:Object, objectiveId:Object):Object
        {
            if (phase != "ready") return reject("fresh_snapshot_required");
            if (!identity(questId, "quest:") || !identity(objectiveId, "journal:")) return reject("invalid_selection");
            for (var i:int = 0; i < rows.length; i++)
                if (rows[i].id === objectiveId && rows[i].questId === questId)
                {
                    if (selectedId !== objectiveId || selectedQuestId !== questId) cancelDetails();
                    selectedId = String(objectiveId);
                    selectedQuestId = String(questId);
                    return {applied:true, selectedId:selectedId, selectedQuestId:selectedQuestId};
                }
            return reject("unknown_selection");
        }

        public function beginDetails(nonce:Object):Object
        {
            if (phase != "ready" || selection() == null) return reject("fresh_selection_required");
            if (!integer(nonce, 1) || Number(nonce) <= lastNonce) return reject("stale_nonce");
            lastNonce = detailId = int(nonce);
            detailContext = owner + ":e:" + epoch + ":g:" + generation + ":details";
            detailPhase = "pending";
            detailReason = "";
            detailNativeReason = "";
            details = null;
            return {applied:true, requestId:detailId, context:detailContext, questId:selectedQuestId, objectiveId:selectedId};
        }

        private function currentDetails(nonce:int, expectedContext:String, questId:String, objectiveId:String):Boolean
        {
            return phase == "ready" && detailPhase == "pending" && detailId == nonce && detailContext == expectedContext && selectedQuestId == questId && selectedId == objectiveId;
        }

        private function failDetails(error:String, nonce:int, expectedContext:String, questId:String, objectiveId:String, nativeError:String=""):Object
        {
            if (!currentDetails(nonce, expectedContext, questId, objectiveId)) return reject("superseded_details");
            detailPhase = "failed";
            detailReason = error;
            detailNativeReason = nativeError;
            details = null;
            return reject(error);
        }

        public function failDetailsRefresh(nonce:Object, expectedContext:Object):Object
        {
            if (!integer(nonce, 1) || typeof expectedContext != "string" || !currentDetails(int(nonce), String(expectedContext), selectedQuestId, selectedId)) return reject("foreign_details_failure");
            return failDetails("details_failed", int(nonce), String(expectedContext), selectedQuestId, selectedId);
        }

        public function acceptDetails(envelope:Object):Object
        {
            if (phase != "ready" || detailPhase != "pending") return reject("no_pending_details");
            var nonce:int = detailId;
            var expectedContext:String = detailContext;
            var questId:String = selectedQuestId;
            var objectiveId:String = selectedId;
            if (envelope == null || typeof envelope != "object" || envelope is Array || !integer(envelope.requestId, 1) || envelope.requestId !== nonce || envelope.context !== expectedContext || envelope.questId !== questId || envelope.id !== objectiveId) return reject("foreign_details");
            if (envelope.schemaVersion !== 1 || typeof envelope.success != "boolean" || !text(envelope.reason, 128)) return failDetails("invalid_details", nonce, expectedContext, questId, objectiveId);
            if (envelope.success !== true) return failDetails("native_details_failed", nonce, expectedContext, questId, objectiveId, envelope.reason);
            if (envelope.reason != "" || !text(envelope.questTitle, 4096) || !text(envelope.title, 4096) || !text(envelope.description, 262144) || !state(envelope.state) || !state(envelope.questState) || !integer(envelope.nativeStatus, 0) || typeof envelope.hasPin != "boolean" || typeof envelope.tracked != "boolean" || typeof envelope.focusRequested != "boolean" || typeof envelope.focusSubmitted != "boolean" || (envelope.focusSubmitted === true && envelope.focusRequested !== true)) return failDetails("invalid_details", nonce, expectedContext, questId, objectiveId);
            var selected:Object = selection();
            if (selected == null || selected.state !== envelope.state || selected.questState !== envelope.questState || selected.nativeStatus !== envelope.nativeStatus || selected.hasPin !== envelope.hasPin)
            {
                if (!currentDetails(nonce, expectedContext, questId, objectiveId)) return reject("superseded_details");
                phase = "failed";
                reason = "selection_changed";
                cancelDetails();
                return reject("selection_changed");
            }
            var candidate:Object = {questId:questId, id:objectiveId, questTitle:envelope.questTitle, title:envelope.title, description:envelope.description, state:envelope.state, questState:envelope.questState, nativeStatus:envelope.nativeStatus, hasPin:envelope.hasPin, tracked:envelope.tracked, focusRequested:envelope.focusRequested, focusSubmitted:envelope.focusSubmitted};
            if (!currentDetails(nonce, expectedContext, questId, objectiveId)) return reject("superseded_details");
            details = candidate;
            detailPhase = "ready";
            detailReason = "details_accepted";
            return {applied:true};
        }

        private function copyRow(row:Object):Object
        {
            return {id:row.id, questId:row.questId, title:row.title, questTitle:row.questTitle, state:row.state, questState:row.questState, nativeStatus:row.nativeStatus, questNativeStatus:row.questNativeStatus, completed:row.completed, nativeActive:row.nativeActive, available:row.available, hasPin:row.hasPin, mutuallyExclusive:row.mutuallyExclusive};
        }

        public function getPage(offset:Object, count:Object):Object
        {
            if (!integer(offset, 0) || !integer(count, 1) || Number(count) > 16) return {applied:false, reason:"invalid_page", rows:[]};
            if (phase != "ready") return {applied:false, reason:"fresh_snapshot_required", rows:[]};
            var page:Array = [];
            for (var i:int = int(offset); i < rows.length && page.length < int(count); i++) page.push(copyRow(rows[i]));
            return {applied:true, rows:page, total:rows.length, offset:int(offset)};
        }

        public function getView():Object
        {
            var fresh:Boolean = phase == "ready";
            var selected:Object = fresh ? selection() : null;
            var copiedDetails:Object = null;
            if (fresh && detailPhase == "ready" && details != null)
                copiedDetails = {questId:details.questId, id:details.id, questTitle:details.questTitle, title:details.title, description:details.description, state:details.state, questState:details.questState, nativeStatus:details.nativeStatus, hasPin:details.hasPin, tracked:details.tracked, focusRequested:details.focusRequested, focusSubmitted:details.focusSubmitted};
            return {owner:owner, generation:generation, epoch:epoch, phase:phase, reason:reason, fresh:fresh, count:fresh ? rows.length : null,
                selectedId:selectedId, selectedQuestId:selectedQuestId, selected:selected != null ? copyRow(selected) : null,
                requestId:requestId, context:context, detailsPhase:detailPhase, detailsReason:detailReason, detailsNativeReason:detailNativeReason, details:copiedDetails,
                canRequestDetails:fresh && selected != null, canRequestFocus:false, canNavigate:false, nativeFocusVerified:false,
                scope:"activated_quests_revealed_objectives", dependencyCoverage:"unknown", fullQuestCoverage:false,
                nativeStatusSemantics:"opaque_native_enum", ownerIdentityDetected:false, persistenceVerified:false, itineraryChanged:false};
        }
    }
}
