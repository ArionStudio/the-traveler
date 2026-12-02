package
{
    /** Read-only projection of the actual Known/Selected native pipeline.
     * Keeps all manual rows and their exact native order. No insertion, movement,
     * quest writes, settings persistence, optimization, geometry or renderer calls.
     * Evidence is separately verified authored metadata, scoped to the current
     * accepted native catalogue request. Missing evidence is unknown, never empty
     * prerequisites or fabricated level zero. This owner is a GUI binding, not a
     * durable playthrough identity; no cross-load/run persistence is promised.
     */
    public final class TravelerRouteCandidateAdapter
    {
        private var policy:TravelerRouteEligibility;
        public function TravelerRouteCandidateAdapter()
        {
            super();
            policy = new TravelerRouteEligibility();
        }
        private function fail(reason:String):Object
        {
            return {applied:false, reason:reason, rows:[], nextCandidate:"", canNavigate:false, optimized:false};
        }
        private function emptyEvidence():Object
        {
            return {activityLevel:null, activityLevelVerified:false, transitLevel:null, transitLevelVerified:false, prerequisiteState:"unknown", forcedState:"unknown"};
        }
        private function same(source:TravelerManualSelection, captured:Object, manual:Boolean):Boolean
        {
            var now:Object = source.getView();
            return now.owner === captured.owner && now.bindingGeneration === captured.bindingGeneration && now.bindingEpoch === captured.bindingEpoch &&
                now.known.fresh === true && now.known.requestId === captured.known.requestId && now.known.context === captured.known.context &&
                (!manual || (now.selectedFresh === true && now.runtimeEpoch === captured.runtimeEpoch && now.revision === captured.revision && now.selectedCount === captured.selectedCount));
        }
        public function project(source:TravelerManualSelection, settings:Object, evidence:Array, selectionOnly:Object):Object
        {
            if (source == null || typeof selectionOnly != "boolean" || !policy.validSettings(settings) || evidence == null || evidence.length > 4096) return fail("invalid_projection");
            var manual:Boolean = selectionOnly;
            var scope:int = int(settings.informationScope);
            var current:Object = source.getView();
            if (current.known.fresh !== true || current.owner !== current.known.owner || current.bindingGeneration !== current.known.generation) return fail("fresh_catalogue_required");
            if (manual && (current.selectedFresh !== true || current.selected.length > 64 || current.selectedCount !== current.selected.length)) return fail("fresh_selection_required");
            var known:Object = {};
            var all:Array = [];
            var i:int;
            var row:Object;
            for (var offset:int = 0; offset < current.known.count; offset += 16)
            {
                var page:Object = source.getKnownPage(offset, 16);
                if (page.applied !== true || page.total !== current.known.count || page.rows.length == 0) return fail("catalogue_changed");
                for (i = 0; i < page.rows.length; i++)
                {
                    row = page.rows[i];
                    if (known["$" + row.questId] == null) known["$" + row.questId] = {};
                    known["$" + row.questId]["$" + row.id] = row;
                    all.push(row);
                }
            }
            var metadata:Object = {};
            for (i = 0; i < evidence.length; i++)
            {
                var item:Object = evidence[i];
                if (item == null || item is Array || typeof item.questId != "string" || typeof item.id != "string" ||
                    known["$" + item.questId] == null || known["$" + item.questId]["$" + item.id] == null ||
                    item.owner !== current.owner || item.generation !== current.bindingGeneration || item.catalogueRequestId !== current.known.requestId || item.catalogueContext !== current.known.context ||
                    typeof item.sourceReference != "string" || item.sourceReference.length == 0 || item.sourceReference.length > 1024) return fail("foreign_or_unverified_metadata");
                if (metadata["$" + item.questId] == null) metadata["$" + item.questId] = {};
                if (metadata["$" + item.questId]["$" + item.id] != null) return fail("duplicate_metadata");
                metadata["$" + item.questId]["$" + item.id] = {activityLevel:item.activityLevel, activityLevelVerified:item.activityLevelVerified,
                    transitLevel:item.transitLevel, transitLevelVerified:item.transitLevelVerified, prerequisiteState:item.prerequisiteState, forcedState:item.forcedState};
            }
            var input:Array = manual ? current.selected : all;
            var output:Array = [];
            var next:String = "";
            var reachedFirst:Boolean = false;
            for (i = 0; i < input.length; i++)
            {
                row = input[i];
                var matched:Object = known["$" + row.questId] != null ? known["$" + row.questId]["$" + row.id] : null;
                var facts:Object = metadata["$" + row.questId] != null ? metadata["$" + row.questId]["$" + row.id] : null;
                if (facts == null) facts = emptyEvidence();
                var decision:Object = policy.evaluate({available:manual ? row.nativeAvailable : row.available, completed:row.completed,
                    acquired:true, revealedOnly:false, mutuallyExclusive:matched != null ? matched.mutuallyExclusive : false}, settings, facts);
                if (decision.applied !== true) return fail("invalid_metadata");
                decision.id = row.id;
                decision.questId = row.questId;
                decision.hasNativePin = matched != null ? matched.hasPin : null;
                decision.locationVerified = false;
                decision.orderIndex = i;
                output.push(decision);
                if (!manual && next == "" && decision.automaticSelectable) next = row.id;
                if (manual && !reachedFirst && !row.completed)
                {
                    reachedFirst = true;
                    if (decision.automaticSelectable) next = row.id;
                }
            }
            if (!same(source, current, manual)) return fail("superseded_projection");
            return {applied:true, rows:output, nextCandidate:next, mode:manual ? "manual" : "automatic_candidates", informationScope:scope, owner:current.owner, bindingGeneration:current.bindingGeneration,
                catalogueRequestId:current.known.requestId, catalogueContext:current.known.context,
                runtimeEpoch:manual ? current.runtimeEpoch : null, revision:manual ? current.revision : null,
                manualOrderPreserved:manual, optimized:false, fullCatalogue:false, scope:"activated_quests_revealed_objectives",
                canNavigate:false, nativeNavigationVerified:false, groundVerified:false, persistenceVerified:false};
        }
    }
}
