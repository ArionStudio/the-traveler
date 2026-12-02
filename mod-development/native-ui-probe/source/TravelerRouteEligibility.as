package
{
    /** Pure routing policy. Native acquisition/activation is not a proof of
     * prerequisites, interruption safety, levels, hazards or traversable geometry.
     * Unknown acquired objectives stay candidates; certification stays separate.
     * Verified metadata comes from the caller's independently audited evidence.
     */
    public final class TravelerRouteEligibility
    {
        public function TravelerRouteEligibility() { super(); }

        private function level(value:Object):Boolean
        {
            return typeof value == "number" && isFinite(Number(value)) && Number(value) >= 1 && Number(value) <= 1000 && Math.floor(Number(value)) == Number(value);
        }

        public function validSettings(settings:Object):Boolean
        {
            return settings != null && !(settings is Array) &&
                (settings.informationScope === 0 || settings.informationScope === 1) &&
                typeof settings.respectLevels == "boolean" && typeof settings.includeRevealedLocations == "boolean" &&
                (settings.geraltLevel === null || level(settings.geraltLevel)) &&
                typeof settings.levelMargin == "number" && isFinite(Number(settings.levelMargin)) && settings.levelMargin >= 0 && settings.levelMargin <= 100 && Math.floor(settings.levelMargin) == settings.levelMargin;
        }

        public function evaluate(row:Object, settings:Object, evidence:Object):Object
        {
            if (!validSettings(settings) || row == null || evidence == null ||
                typeof row.available != "boolean" || typeof row.completed != "boolean" ||
                typeof row.acquired != "boolean" || typeof row.revealedOnly != "boolean" ||
                typeof row.mutuallyExclusive != "boolean" ||
                typeof evidence.activityLevelVerified != "boolean" || typeof evidence.transitLevelVerified != "boolean" ||
                (evidence.activityLevelVerified ? !level(evidence.activityLevel) : evidence.activityLevel !== null) ||
                (evidence.transitLevelVerified ? !level(evidence.transitLevel) : evidence.transitLevel !== null) ||
                (evidence.prerequisiteState !== "unknown" && evidence.prerequisiteState !== "met" && evidence.prerequisiteState !== "blocked") ||
                (evidence.forcedState !== "unknown" && evidence.forcedState !== "ready" && evidence.forcedState !== "blocked"))
                return {applied:false, reason:"invalid_policy_input"};
            var knowledge:Boolean = row.acquired || settings.informationScope === 1 || (row.revealedOnly && settings.includeRevealedLocations);
            var suitable:Boolean = true;
            var activity:String = "unknown";
            if (evidence.activityLevelVerified && settings.geraltLevel !== null)
            {
                suitable = evidence.activityLevel <= Number(settings.geraltLevel) + Number(settings.levelMargin);
                activity = suitable ? "within_margin" : "above_margin";
            }
            var postponed:Boolean = settings.respectLevels && !suitable;
            var blocked:Boolean = evidence.prerequisiteState == "blocked" || evidence.forcedState == "blocked";
            var candidate:Boolean = row.available && !row.completed && knowledge && !blocked && !postponed;
            var transit:String = "unknown";
            if (evidence.transitLevelVerified && settings.geraltLevel !== null)
                transit = evidence.transitLevel > Number(settings.geraltLevel) + Number(settings.levelMargin) ? "above_margin" : "within_margin";
            var reason:String = row.completed ? "completed" : !row.available ? "native_unavailable" : !knowledge ? "outside_knowledge_scope" : blocked ? "verified_constraint_blocked" : postponed ? "postponed_level" : "candidate";
            return {applied:true, reason:reason, candidateIncluded:candidate, conditional:row.mutuallyExclusive,
                automaticSelectable:candidate && !row.mutuallyExclusive, nativeAvailable:row.available,
                completed:row.completed, postponed:postponed, activityLevel:evidence.activityLevel,
                activityLevelStatus:activity, transitRisk:transit, transitChangesEligibility:false,
                prerequisiteState:evidence.prerequisiteState, forcedState:evidence.forcedState,
                dependencyCertified:evidence.prerequisiteState == "met", interruptionCertified:false, stageConstraintsKnown:evidence.forcedState != "unknown",
                canNavigate:false, nativeNavigationVerified:false, groundVerified:false};
        }
    }
}
