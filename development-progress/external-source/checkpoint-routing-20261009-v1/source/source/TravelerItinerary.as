package
{
    /** Pure manual itinerary state. IDs are catalogue identities, never row positions.
     * No persistence, localization, UI, native journal writes or route geometry.
     * One instance belongs to one run. setCatalogue resets membership for a new run.
     * Native stop IDs are exact opaque UTF16 strings, bounded to 1032 code units
     * including a qualified prefix. Caller correlation tokens retain their own
     * 96-unit grammar. No trimming, case folding or delimiter concatenation.
     * Context identifies a snapshot/load generation within that run, not a run ID.
     * This 64-stop catalogue is a bounded prototype, not a full-game catalogue.
     * Guidance halts at an unavailable unfinished stop; it never skips blocked work.
     * Prerequisites are verified mandatory AND dependencies only. requiresAny is
     * unsupported; never infer dependencies from native journal display order.
     * A snapshot must be fresh and authoritative for all catalogue IDs, after
     * reconciliation by the caller. Absent rows are unrevealed. The current native
     * tracked-quest snapshot is partial and cannot be passed directly to this core.
     */
    public final class TravelerItinerary
    {
        private var catalogue:Array = [];
        private var route:Array = [];
        private var states:Object = {};
        private var context:String = "";
        private var revision:int = 0;
        private var proposalSerial:int = 0;
        private var pending:Object = null;

        private function validId(value:Object):Boolean
        {
            return typeof value == "string" && value.length > 0 && value.length <= 1032;
        }

        private function validContext(value:Object):Boolean
        {
            return typeof value == "string" && value.length > 0 && value.length <= 96 && /^[A-Za-z0-9_.:\/-]+$/.test(String(value));
        }

        private function entry(id:String):Object
        {
            for (var i:int = 0; i < catalogue.length; i++)
                if (catalogue[i].id == id) return catalogue[i];
            return null;
        }

        private function state(id:String):Object
        {
            return states["$" + id];
        }

        private function done(id:String):Boolean
        {
            return state(id) != null && state(id).completed === true;
        }

        private function eligible(id:String):Boolean
        {
            return state(id) != null && state(id).eligible === true;
        }

        private function fail(reason:String):Object
        {
            return {applied:false, reason:reason, revision:revision, context:context};
        }

        private function canChange():Boolean
        {
            return revision < 2147483647;
        }

        private function changed():Object
        {
            revision++;
            pending = null;
            return {applied:true, revision:revision, context:context};
        }

        public function setCatalogue(newContext:String, entries:Array):Object
        {
            if (!canChange()) return fail("revision_exhausted");
            if (!validContext(newContext) || entries == null || entries.length > 64) return fail("invalid_catalogue");
            var copied:Array = [];
            var seen:Object = {};
            var item:Object;
            var key:String;
            var i:int;
            var j:int;
            for (i = 0; i < entries.length; i++)
            {
                item = entries[i];
                if (item != null && item.hasOwnProperty("requiresAny")) return fail("unsupported_alternatives");
                if (item == null || !validId(item.id) || seen["$" + item.id] === true || !(item.prerequisites is Array) || item.prerequisites.length > 64) return fail("invalid_catalogue");
                seen["$" + item.id] = true;
                var dependencies:Array = [];
                var dependencySeen:Object = {};
                for (j = 0; j < item.prerequisites.length; j++)
                {
                    key = item.prerequisites[j];
                    if (!validId(item.prerequisites[j]) || dependencySeen["$" + key] === true) return fail("invalid_prerequisite");
                    dependencySeen["$" + key] = true;
                    dependencies.push(key);
                }
                copied.push({id:item.id, prerequisites:dependencies});
            }
            for (i = 0; i < copied.length; i++)
                for (j = 0; j < copied[i].prerequisites.length; j++)
                    if (seen["$" + copied[i].prerequisites[j]] !== true) return fail("unknown_prerequisite");
            var remaining:Array = copied.concat();
            var resolved:Object = {};
            while (remaining.length > 0)
            {
                var progress:Boolean = false;
                for (i = remaining.length - 1; i >= 0; i--)
                {
                    var ready:Boolean = true;
                    for (j = 0; j < remaining[i].prerequisites.length; j++)
                        if (resolved["$" + remaining[i].prerequisites[j]] !== true) ready = false;
                    if (ready)
                    {
                        resolved["$" + remaining[i].id] = true;
                        remaining.splice(i, 1);
                        progress = true;
                    }
                }
                if (!progress) return fail("cycle");
            }
            catalogue = copied;
            context = newContext;
            states = {};
            route = [];
            return changed();
        }

        private function orderingError(ids:Array):String
        {
            for (var i:int = 0; i < ids.length; i++)
            {
                if (done(ids[i])) continue;
                var dependencies:Array = entry(ids[i]).prerequisites;
                for (var j:int = 0; j < dependencies.length; j++)
                    if (!done(dependencies[j]) && (ids.indexOf(dependencies[j]) < 0 || ids.indexOf(dependencies[j]) >= i)) return "prerequisites";
            }
            return "";
        }

        private function appendCorrected(id:String, output:Array, visited:Object):Boolean
        {
            if (visited["$" + id] === true) return true;
            // Unknown/cyclic catalogue inputs were rejected atomically at registration.
            var dependencies:Array = entry(id).prerequisites;
            if (!done(id))
                for (var j:int = 0; j < dependencies.length; j++)
                    if (!done(dependencies[j]))
                    {
                        if (route.indexOf(dependencies[j]) < 0 && !eligible(dependencies[j])) return false;
                        if (!appendCorrected(dependencies[j], output, visited)) return false;
                    }
            visited["$" + id] = true;
            output.push(id);
            return output.length <= 64;
        }

        private function correction(candidate:Array):Object
        {
            if (!canChange()) return fail("revision_exhausted");
            if (proposalSerial == 2147483647) return fail("proposal_exhausted");
            pending = null;
            var output:Array = [];
            var visited:Object = {};
            for (var i:int = 0; i < candidate.length; i++)
                if (!appendCorrected(candidate[i], output, visited)) return fail("unavailable_prerequisite");
            proposalSerial++;
            pending = {id:proposalSerial, revision:revision, context:context, order:output.concat()};
            var result:Object = fail("prerequisites");
            result.proposal = {id:pending.id, revision:revision, context:context, order:output.concat()};
            return result;
        }

        public function applySnapshot(newContext:String, rows:Array):Object
        {
            if (!canChange()) return fail("revision_exhausted");
            if (!validContext(newContext) || rows == null || rows.length > 64 || context == "") return fail("invalid_snapshot");
            var copied:Object = {};
            for (var i:int = 0; i < rows.length; i++)
            {
                var row:Object = rows[i];
                if (row == null || !validId(row.id) || entry(row.id) == null || copied["$" + row.id] != null || typeof row.completed != "boolean" || typeof row.eligible != "boolean") return fail("invalid_snapshot");
                copied["$" + row.id] = {completed:row.completed, eligible:row.eligible};
            }
            states = copied;
            context = newContext;
            var result:Object = changed();
            if (orderingError(route) != "")
            {
                var offer:Object = correction(route);
                result.routeConflict = offer.reason;
                if (offer.proposal != null) result.proposal = offer.proposal;
            }
            return result;
        }

        public function add(id:String):Object
        {
            if (!canChange()) return fail("revision_exhausted");
            if (!validId(id) || entry(id) == null) return fail("unknown_stop");
            if (route.indexOf(id) >= 0) return fail("duplicate_stop");
            if (route.length >= 64) return fail("route_full");
            if (!eligible(id) && !done(id)) return fail("unavailable_stop");
            var candidate:Array = route.concat();
            candidate.push(id);
            if (orderingError(candidate) != "") return correction(candidate);
            if (!canChange()) return fail("revision_exhausted");
            route = candidate;
            return changed();
        }

        public function remove(id:String):Object
        {
            if (!canChange()) return fail("revision_exhausted");
            var index:int = route.indexOf(id);
            if (index < 0) return fail("not_in_route");
            var candidate:Array = route.concat();
            candidate.splice(index, 1);
            if (orderingError(candidate) != "") return fail("dependent_stop");
            if (!canChange()) return fail("revision_exhausted");
            route = candidate;
            return changed();
        }

        public function move(id:String, toIndex:int):Object
        {
            if (!canChange()) return fail("revision_exhausted");
            var index:int = route.indexOf(id);
            if (index < 0) return fail("not_in_route");
            if (toIndex < 0 || toIndex >= route.length) return fail("invalid_index");
            var candidate:Array = route.concat();
            candidate.splice(index, 1);
            candidate.splice(toIndex, 0, id);
            if (orderingError(candidate) != "") return correction(candidate);
            if (index == toIndex) return fail("unchanged");
            if (!canChange()) return fail("revision_exhausted");
            route = candidate;
            return changed();
        }

        public function acceptProposal(id:int, expectedRevision:int, expectedContext:String):Object
        {
            if (!canChange()) return fail("revision_exhausted");
            if (pending == null || id != pending.id || expectedRevision != revision || expectedRevision != pending.revision || expectedContext != context || expectedContext != pending.context) return fail("stale_proposal");
            if (orderingError(pending.order) != "") return fail("prerequisites");
            if (!canChange()) return fail("revision_exhausted");
            route = pending.order.concat();
            return changed();
        }

        /** Validate a full draft without changing membership, pending offers or revision.
         * Caller must first register independently verified mandatory dependencies.
         * A correction is a proposal only, including available missing prerequisites.
         */
        public function previewOrder(ids:Array):Object
        {
            if (ids == null || ids.length > 64 || context == "") return fail("invalid_draft");
            var before:int = revision;
            var beforeContext:String = context;
            var count:int = ids.length;
            var copied:Array = [];
            var seen:Object = {};
            for (var i:int = 0; i < count; i++)
            {
                var id:Object = ids[i];
                if (!validId(id) || entry(String(id)) == null || seen["$" + id] === true) return fail("invalid_draft");
                seen["$" + id] = true;
                copied.push(id);
            }
            if (ids.length != count || revision != before || context != beforeContext) return fail("draft_changed");
            if (orderingError(copied) == "") return {applied:true, valid:true, reason:"", order:copied, correction:[], revision:revision, context:context};
            var corrected:Array = [];
            var visited:Object = {};
            for (i = 0; i < count; i++)
                if (!appendCorrected(copied[i], corrected, visited)) return fail("unavailable_prerequisite");
            return {applied:true, valid:false, reason:"prerequisites", order:copied, correction:corrected, revision:revision, context:context};
        }

        public function getRows():Array
        {
            var result:Array = [];
            for (var i:int = 0; i < route.length; i++) result.push({id:route[i], completed:done(route[i]), eligible:eligible(route[i])});
            return result;
        }

        public function getSuggestions():Array
        {
            var result:Array = [];
            for (var i:int = 0; i < catalogue.length; i++)
                if (eligible(catalogue[i].id) && !done(catalogue[i].id) && route.indexOf(catalogue[i].id) < 0) result.push(catalogue[i].id);
            return result;
        }

        public function getNext():String
        {
            for (var i:int = 0; i < route.length; i++)
            {
                var id:String = route[i];
                if (done(id)) continue;
                if (!eligible(id)) return "";
                var dependencies:Array = entry(id).prerequisites;
                for (var j:int = 0; j < dependencies.length; j++) if (!done(dependencies[j])) return "";
                return id;
            }
            return "";
        }
    }
}
