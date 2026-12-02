package
{
    /** Pure protocol adapter. No Flash events/rendering, native calls or persistence.
     * Owner/generation are caller binding identities, never detected save identities.
     * Known journal rows and manually selected native-order stops are separate.
     * Native active availability does not certify dependencies or navigation.
     */
    public final class TravelerManualSelection
    {
        private var browser:TravelerJournalBrowser;
        public function TravelerManualSelection()
        {
            super();
            browser = new TravelerJournalBrowser();
        }
        private var knownIndex:Object = {};
        private var owner:String = "";
        private var generation:int = 0;
        private var bindingEpoch:int = 0;
        private var lastNonce:int = 0;
        private var phase:String = "closed";
        private var reason:String = "closed";
        private var pending:Object = null;
        private var metadataKnown:Boolean = false;
        private var runtimeEpoch:int = 0;
        private var revision:int = 0;
        private var initialized:Boolean = false;
        private var selectedCount:int = 0;
        private var selectedFresh:Boolean = false;
        private var selected:Array = [];
        private var mutationMayHaveApplied:Boolean = false;

        private function integer(value:Object, minimum:Number):Boolean
        {
            return typeof value == "number" && isFinite(Number(value)) && Number(value) >= minimum && Number(value) <= 2147483647 && Math.floor(Number(value)) == Number(value);
        }
        private function identity(value:Object, prefix:String):Boolean
        {
            return typeof value == "string" && value.length > prefix.length && value.length - prefix.length <= 1024 && String(value).indexOf(prefix) == 0;
        }
        private function pair(questId:Object, id:Object):Boolean
        {
            return identity(questId, "quest:") && identity(id, "journal:") && String(questId).substr(6) !== String(id).substr(8);
        }
        private function state(value:Object):Boolean
        {
            return value === "active" || value === "completed" || value === "failed" || value === "unrevealed";
        }
        private function reject(error:String):Object { return {applied:false, reason:error, phase:phase}; }
        private function copyPairs(rows:Array):Array
        {
            var result:Array = [];
            for (var i:int = 0; i < rows.length; i++) result.push({questId:rows[i].questId, id:rows[i].id});
            return result;
        }
        private function forget(error:String):void
        {
            metadataKnown = selectedFresh = false;
            selected = [];
            phase = "failed";
            reason = error;
        }
        private function fail(error:String, request:Object, trustedOutcome:Boolean=false):Object
        {
            if (pending !== request) return reject("superseded_response");
            // Validation failure cannot establish whether an explicit native
            // mutation committed. Only a validated failure can say it did not.
            if (!trustedOutcome && request.action != "describe" && request.action != "read") mutationMayHaveApplied = true;
            pending = null;
            forget(error);
            return reject(error);
        }
        private function next(nonce:Object):Boolean
        {
            return integer(nonce, 1) && Number(nonce) > lastNonce;
        }
        private function knownRow(questId:String, id:String):Object
        {
            var view:Object = browser.getView();
            if (!view.fresh) return null;
            var quest:Object = knownIndex["$" + questId];
            return quest != null && quest["$" + id] != null ? quest["$" + id] : null;
        }
        private function indexOfPair(questId:String, id:String):int
        {
            for (var i:int = 0; i < selected.length; i++)
                if (selected[i].questId === questId && selected[i].id === id) return i;
            return -1;
        }

        public function open(sourceOwner:Object, loadGeneration:Object):Object
        {
            if (pending != null) return reject("cancel_pending_first");
            if (bindingEpoch == 2147483647) return reject("binding_epoch_exhausted");
            var opened:Object = browser.open(sourceOwner, loadGeneration);
            if (!opened.applied) return reject(opened.reason);
            owner = String(sourceOwner);
            generation = int(loadGeneration);
            bindingEpoch++;
            metadataKnown = selectedFresh = initialized = false;
            selected = [];
            knownIndex = {};
            runtimeEpoch = revision = selectedCount = 0;
            mutationMayHaveApplied = false;
            phase = "awaiting_metadata";
            reason = "describe_required";
            return {applied:true, bindingEpoch:bindingEpoch};
        }

        public function beginCatalogue(nonce:Object):Object
        {
            if (phase == "closed") return reject("closed");
            if (pending != null) return reject("request_pending");
            if (!next(nonce)) return reject("stale_nonce");
            var request:Object = browser.beginRefresh(nonce);
            if (!request.applied) return reject(request.reason);
            lastNonce = int(nonce);
            knownIndex = {};
            return {applied:true, event:"OnPlannerRequestJournalCatalogue", args:[request.requestId, request.context], requestId:request.requestId, context:request.context};
        }
        public function acceptCatalogue(envelope:Object):Object
        {
            var savedOwner:String=owner;var savedGeneration:int=generation;var savedBinding:int=bindingEpoch;
            var result:Object = browser.acceptSnapshot(envelope);
            if (!result.applied) return result;
            // One <=4096-row pass per complete accepted catalogue. Separate
            // exact fields avoid delimiter collisions; prefixed keys avoid
            // Object prototype names. Only fresh browser data permits joins.
            var index:Object = {};
            var view:Object = browser.getView();
            for (var offset:int = 0; offset < view.count; offset += 16)
            {
                var page:Object = browser.getPage(offset, 16);
                for (var i:int = 0; i < page.rows.length; i++)
                {
                    var row:Object = page.rows[i];
                    if (index["$" + row.questId] == null) index["$" + row.questId] = {};
                    index["$" + row.questId]["$" + row.id] = row;
                }
            }
            var fresh:Object=browser.getView();
            if(owner!==savedOwner || generation!==savedGeneration || bindingEpoch!==savedBinding || fresh.fresh!==true || fresh.requestId!==view.requestId || fresh.context!==view.context)return reject("catalogue_scope_changed");
            knownIndex = index;
            return result;
        }
        public function failCatalogue(nonce:Object, context:Object):Object { return browser.failRefresh(nonce, context); }

        private function command(action:String, nonce:Object, questId:String="", id:String="", target:int=-1, discard:Boolean=false):Object
        {
            var beforeOwner:String=owner;var beforeGeneration:int=generation;var beforeBinding:int=bindingEpoch;var beforeNonce:int=lastNonce;
            if (phase == "closed") return reject("closed");
            if (pending != null) return reject("request_pending");
            if (!next(nonce)) return reject("stale_nonce");
            if (action != "describe" && !metadataKnown) return reject("describe_required");
            if (action != "describe" && action != "read" && (runtimeEpoch == 2147483647 || revision == 2147483647)) return reject("version_exhausted");
            var expected:Array = null;
            var e:int = runtimeEpoch;
            var r:int = revision;
            if (action == "describe") e = r = -1;
            else if (action == "begin")
            {
                if (initialized && selectedCount > 0) return reject("selection_not_empty");
                if (!initialized && selectedCount > 0 && !discard) return reject("discard_confirmation_required");
                expected = [];
            }
            else if (!initialized) return reject("explicit_begin_required");
            else if (action != "read")
            {
                if (!selectedFresh) return reject("fresh_selection_required");
                var found:int = indexOfPair(questId, id);
                expected = copyPairs(selected);
                if (action == "add" || action == "insert")
                {
                    if (selected.length >= 64) return reject("selection_bound");
                    for (var j:int = 0; j < selected.length; j++)
                        if (selected[j].id === id) return reject("duplicate_stop");
                    var known:Object = knownRow(questId, id);
                    if (known == null) return reject("fresh_known_stop_required");
                    if (!known.available && !known.completed) return reject("unavailable_stop");
                    if(action=="insert")
                    {
                        if(target<0 || target>selected.length || insertionSuggestion(questId,id)==null)return reject("fresh_insertion_suggestion_required");
                        expected.splice(target,0,{questId:questId,id:id});
                    }
                    else expected.push({questId:questId, id:id});
                }
                else
                {
                    if (found < 0) return reject("not_selected");
                    var moved:Object = expected.splice(found, 1)[0];
                    if (action == "move")
                    {
                        if (target < 0 || target >= selected.length) return reject("invalid_target");
                        expected.splice(target, 0, moved);
                    }
                }
            }
            else if (selectedFresh) expected = copyPairs(selected);
            var insertCatalogue:Object=null;
            if(action=="insert")
            {
                insertCatalogue=browser.getView();
                if(insertCatalogue.fresh!==true || owner!==beforeOwner || generation!==beforeGeneration || bindingEpoch!==beforeBinding ||
                   lastNonce!==beforeNonce || pending!=null || !selectedFresh || !initialized || runtimeEpoch!==e || revision!==r)return reject("insertion_scope_changed");
            }
            lastNonce = int(nonce);
            var context:String = owner + ":e:" + bindingEpoch + ":g:" + generation + ":manual";
            pending = {action:action, requestId:lastNonce, context:context, epoch:e, revision:r, expected:expected};
            phase = "pending";
            reason = "response_required";
            selectedFresh = false;
            mutationMayHaveApplied = false;
            var event:String;
            var args:Array = [lastNonce, context];
            if (action == "describe") event = "OnPlannerDescribeManualSelection";
            else
            {
                args.push(e, r);
                if (action == "begin") { event = "OnPlannerBeginManualSelection"; args.push(discard); }
                else if (action == "read") event = "OnPlannerReadManualSelection";
                else
                {
                    args.push(questId, id);
                    if (action == "add") event = "OnPlannerAddManualSelection";
                    else if(action=="insert"){event="OnPlannerInsertManualSelection";args.push(target,insertCatalogue.requestId,insertCatalogue.context);}
                    else if (action == "remove") event = "OnPlannerRemoveManualSelection";
                    else { event = "OnPlannerMoveManualSelection"; args.push(target); }
                }
            }
            return {applied:true, event:event, args:args, requestId:lastNonce, context:context};
        }
        public function describe(nonce:Object):Object { return command("describe", nonce); }
        public function beginEmpty(nonce:Object, discardInvalidated:Object):Object
        {
            if (typeof discardInvalidated != "boolean") return reject("explicit_discard_choice_required");
            return command("begin", nonce, "", "", -1, Boolean(discardInvalidated));
        }
        public function read(nonce:Object):Object { return command("read", nonce); }
        public function add(nonce:Object, questId:Object, id:Object):Object
        {
            if (!pair(questId, id)) return reject("invalid_pair");
            return command("add", nonce, String(questId), String(id));
        }
        public function insertionSuggestion(questId:Object,id:Object):Object
        {
            var savedOwner:String=owner;var savedGeneration:int=generation;var savedBinding:int=bindingEpoch;var savedEpoch:int=runtimeEpoch;var savedRevision:int=revision;var savedNonce:int=lastNonce;
            var catalogue:Object=browser.getView();
            if(!pair(questId,id) || !selectedFresh || pending!=null || !initialized || selected.length>=64 || catalogue.fresh!==true)return null;
            var row:Object=knownRow(String(questId),String(id));
            if(row==null || row.available!==true || row.completed!==false)return null;
            var position:int=selected.length;var sameQuest:Boolean=false;
            for(var i:int=0;i<selected.length;i++)
            {if(selected[i].id===id)return null;if(selected[i].questId===questId){position=i+1;sameQuest=true;}}
            var finalCatalogue:Object=browser.getView();
            if(finalCatalogue.fresh!==true || finalCatalogue.requestId!==catalogue.requestId || finalCatalogue.context!==catalogue.context ||
               owner!==savedOwner || generation!==savedGeneration || bindingEpoch!==savedBinding || runtimeEpoch!==savedEpoch || revision!==savedRevision ||
               lastNonce!==savedNonce || !selectedFresh || pending!=null || !initialized)return null;
            return {questId:questId,id:id,target:position,recommendedTarget:position,maxTarget:selected.length,owner:owner,generation:generation,bindingEpoch:bindingEpoch,runtimeEpoch:runtimeEpoch,revision:revision,
                catalogueRequestId:finalCatalogue.requestId,catalogueContext:finalCatalogue.context,reason:sameQuest?"after_same_quest":"append_preserving_order",dependencyCoverage:"unknown",routeCostVerified:false,suggestionScope:"fresh_known_not_selected",acquisitionTimeVerified:false};
        }
        public function insert(nonce:Object,questId:Object,id:Object,target:Object):Object
        {
            if(!pair(questId,id) || !integer(target,0))return reject("invalid_insertion");
            return command("insert",nonce,String(questId),String(id),int(target));
        }

        public function remove(nonce:Object, questId:Object, id:Object):Object
        {
            if (!pair(questId, id)) return reject("invalid_pair");
            return command("remove", nonce, String(questId), String(id));
        }
        public function move(nonce:Object, questId:Object, id:Object, target:Object):Object
        {
            if (!pair(questId, id) || !integer(target, 0)) return reject("invalid_move");
            return command("move", nonce, String(questId), String(id), int(target));
        }

        public function cancel():Object
        {
            if (pending == null) return reject("no_pending_request");
            var result:Object = {applied:true, event:"OnPlannerCancelManualSelectionRequest", args:[pending.requestId, pending.context]};
            mutationMayHaveApplied = pending.action != "describe" && pending.action != "read";
            pending = null;
            forget("cancelled_outcome_unknown");
            return result;
        }
        public function failRequest(nonce:Object, context:Object):Object
        {
            if (pending == null || nonce !== pending.requestId || context !== pending.context) return reject("foreign_failure");
            mutationMayHaveApplied = pending.action != "describe" && pending.action != "read";
            return fail("request_outcome_unknown", pending);
        }
        public function close():Object
        {
            var cancelled:Object = pending != null ? cancel() : {applied:true};
            browser.close();
            knownIndex = {};
            metadataKnown = selectedFresh = false;
            selected = [];
            phase = "closed";
            reason = "closed";
            return cancelled;
        }

        public function accept(envelope:Object):Object
        {
            var p:Object = pending;
            if (p == null) return reject("no_pending_request");
            if (envelope == null || typeof envelope != "object" || envelope is Array || envelope.requestId !== p.requestId || envelope.context !== p.context || envelope.owner !== owner || envelope.bindingGeneration !== generation || envelope.action !== p.action) return reject("foreign_response");
            if (envelope.schemaVersion !== 1 || envelope.scope !== "selected_stops_same_gui_session" || envelope.requestEpoch !== p.epoch || envelope.requestRevision !== p.revision || !integer(envelope.runtimeEpoch, 0) || !integer(envelope.revision, 0) || !integer(envelope.selectedCount, 0) || envelope.selectedCount > 64 || typeof envelope.initialized != "boolean" || typeof envelope.complete != "boolean" || typeof envelope.mutationApplied != "boolean" || typeof envelope.reason != "string" || envelope.reason.length > 128 || envelope.maxStops !== 64 || envelope.dependencyCoverage !== "unknown" || envelope.navigationAvailable !== false || !(envelope.rows is Array) || envelope.snapshotKind !== (p.action == "describe" ? "metadata" : "rows")) return fail("invalid_envelope", p);
            if (envelope.complete !== (envelope.reason == "") || envelope.rows.length > 64) return fail("contradictory_completion", p);
            var mutation:Boolean = p.action != "describe" && p.action != "read";
            if (!mutation && envelope.mutationApplied) return fail("inconsistent_mutation", p);
            if (!envelope.complete)
            {
                if (envelope.rows.length != 0) return fail("failure_rows_not_empty", p);
                var failedMutation:Boolean = envelope.mutationApplied;
                if (pending !== p) return reject("superseded_response");
                mutationMayHaveApplied = failedMutation;
                return fail("native_request_failed", p, true);
            }
            if (envelope.mutationApplied !== mutation) return fail("inconsistent_mutation", p);
            if (p.action != "describe")
            {
                if (envelope.runtimeEpoch !== p.epoch + (p.action == "begin" ? 1 : 0) || envelope.revision !== p.revision + (mutation ? 1 : 0) || envelope.initialized !== true || envelope.rows.length !== envelope.selectedCount) return fail("unexpected_version", p);
            }
            else if (envelope.rows.length != 0) return fail("metadata_has_rows", p);
            var candidate:Array = [];
            var seen:Object = {};
            for (var i:int = 0; i < envelope.rows.length; i++)
            {
                var row:Object = envelope.rows[i];
                if (row == null || typeof row != "object" || row is Array || !pair(row.questId, row.id) || seen["$" + row.id] != null || !state(row.state) || !state(row.questState) || typeof row.resolved != "boolean" || typeof row.completed != "boolean" || typeof row.available != "boolean" || typeof row.nativeStatusKnown != "boolean") return fail("invalid_row", p);
                if (row.nativeStatusKnown)
                {
                    if (!integer(row.nativeStatus, 0) || !integer(row.questNativeStatus, 0)) return fail("invalid_native_status", p);
                }
                else if (row.state != "unrevealed" || row.questState != "unrevealed" || row.nativeStatus != null || row.questNativeStatus != null) return fail("unknown_status_with_data", p);
                var resolved:Boolean = row.nativeStatusKnown && row.state != "unrevealed" && row.questState != "unrevealed";
                if (row.resolved !== resolved || row.completed !== (resolved && row.state == "completed") || row.available !== (resolved && row.state == "active" && row.questState == "active")) return fail("inconsistent_row", p);
                if (p.expected != null && (i >= p.expected.length || row.questId !== p.expected[i].questId || row.id !== p.expected[i].id)) return fail("unexpected_selection_order", p);
                seen["$" + row.id] = true;
                candidate.push({questId:row.questId, id:row.id, state:row.state, questState:row.questState, resolved:row.resolved, completed:row.completed, available:row.available, nativeStatusKnown:row.nativeStatusKnown, nativeStatus:row.nativeStatusKnown ? row.nativeStatus : null, questNativeStatus:row.nativeStatusKnown ? row.questNativeStatus : null});
            }
            if (p.expected != null && candidate.length != p.expected.length) return fail("unexpected_selection_count", p);
            var acceptedEpoch:int = int(envelope.runtimeEpoch);
            var acceptedRevision:int = int(envelope.revision);
            var acceptedInitialized:Boolean = envelope.initialized;
            var acceptedCount:int = int(envelope.selectedCount);
            var acceptedMutation:Boolean = envelope.mutationApplied;
            if (pending !== p) return reject("superseded_response");
            runtimeEpoch = acceptedEpoch;
            revision = acceptedRevision;
            initialized = acceptedInitialized;
            selectedCount = acceptedCount;
            metadataKnown = true;
            selected = candidate;
            selectedFresh = p.action != "describe";
            mutationMayHaveApplied = acceptedMutation;
            pending = null;
            phase = selectedFresh ? "ready" : "metadata";
            reason = selectedFresh ? "selection_accepted" : "explicit_begin_or_read_required";
            return {applied:true, count:selectedCount, mutationApplied:mutationMayHaveApplied};
        }

        public function getKnownPage(offset:Object, count:Object):Object { return browser.getPage(offset, count); }
        public function getView():Object
        {
            var rows:Array = [];
            if (selectedFresh && pending == null && phase == "ready")
                for (var i:int = 0; i < selected.length; i++)
                {
                    var row:Object = selected[i];
                    var known:Object = row.resolved ? knownRow(row.questId, row.id) : null;
                    rows.push({questId:row.questId, id:row.id, state:row.state, questState:row.questState, resolved:row.resolved, completed:row.completed, nativeAvailable:row.available, title:known != null ? known.title : "", questTitle:known != null ? known.questTitle : "", proseFresh:known != null, dependencyCoverage:"unknown", dependencyReady:false, canNavigate:false});
                }
            return {owner:owner, bindingGeneration:generation, bindingEpoch:bindingEpoch, phase:phase, reason:reason,
                requestId:pending != null ? pending.requestId : 0, context:pending != null ? pending.context : "",
                metadataFresh:metadataKnown && pending == null, selectedFresh:selectedFresh && pending == null,
                runtimeEpoch:metadataKnown ? runtimeEpoch : null, revision:metadataKnown ? revision : null,
                initialized:metadataKnown ? initialized : null, selectedCount:metadataKnown ? selectedCount : null,
                selected:rows, known:browser.getView(), maxStops:64, mutationMayHaveApplied:mutationMayHaveApplied,
                dependencyCoverage:"unknown", dependencyReady:false, canNavigate:false, ownerIdentityDetected:false,
                persistenceVerified:false, scope:"selected_stops_same_gui_session"};
        }
    }
}
