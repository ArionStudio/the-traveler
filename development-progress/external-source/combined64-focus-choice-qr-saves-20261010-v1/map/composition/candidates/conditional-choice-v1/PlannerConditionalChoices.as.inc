        // Read-only choice projections. Production has no reviewed native choice
        // producer yet. Raw catalogue rules never enter this contract.
        private var ccSerial:int=0;
        private var ccState:Object=null;
        private var ccRemember:Object=null;
        private function ccReset(clear:Boolean=false):void {if(ccSerial<2147483647)ccSerial++;ccState=null;if(clear)ccRemember=null;}
        private function ccString(value:Object,limit:int):Boolean
        {return typeof value=="string" && value.length>0 && value.length<=limit;}
        private function ccPair(rows:Array,questId:Object,id:Object):int
        {for(var i:int=0;i<rows.length;i++)if(rows[i].questId===questId && rows[i].id===id)return i;return -1;}
        private function ccScope(p:Object,e:Object):Boolean
        {return p!=null && e!=null && p.owner===e.owner && p.bindingGeneration===e.bindingGeneration && p.catalogueRequestId===e.catalogueRequestId && p.catalogueContext===e.catalogueContext && p.checkpointLoadSerial===e.checkpointLoadSerial && p.checkpointRevision===e.checkpointRevision;}
        private function ccFail(reason:String):Object
        {return {applied:false,reason:reason,rows:[],canNavigate:false};}
        private function ccCopyRow(row:Object):Object
        {var copy:Object={};for(var key:String in row)copy[key]=row[key];return copy;}
        private function ccDefinitions(projection:Object,evidence:Object):Object
        {
            if(evidence==null)return {applied:true,coverage:"unavailable",decisions:[]};
            if(evidence is Array || !ccScope(projection,evidence) || evidence.schemaVersion!==1 || evidence.coverage!=="reviewed_partial" || !(evidence.decisions is Array) || evidence.decisions.length>32)return ccFail("unverified_choice_contract");
            var input:Array=evidence.decisions;var count:int=input.length;var output:Array=[];var ids:Object={};var assigned:Object={};
            for(var i:int=0;i<count;i++)
            {
                var src:Object=input[i];if(src==null || src is Array)return ccFail("invalid_decision");
                var id:Object=src.id;var reference:Object=src.sourceReference;var options:Object=src.options;var actual:Object=src.actual;
                if(!ccString(id,128) || ids["$"+id]===true || !ccString(reference,1024) || src.mappingVerification!=="reviewed_branch_mapping" || !(options is Array) || options.length<2 || options.length>16)return ccFail("unverified_decision");
                ids["$"+id]=true;var optionCount:int=options.length;var copied:Array=[];var optionIds:Object={};
                for(var j:int=0;j<optionCount;j++)
                {
                    var option:Object=options[j];if(option==null || option is Array)return ccFail("invalid_option");
                    var optionId:Object=option.id;var stops:Object=option.stops;var effects:Object=option.practicalEffects;
                    if(!ccString(optionId,128) || optionIds["$"+optionId]===true || !(stops is Array) || stops.length>64 || !(effects is Array) || effects.length>16 || option.effectCoverage!=="partial")return ccFail("invalid_option");
                    optionIds["$"+optionId]=true;var stopCount:int=stops.length;var effectCount:int=effects.length;var pairs:Array=[];var practical:Array=[];
                    for(var k:int=0;k<stopCount;k++)
                    {
                        var stop:Object=stops[k];if(stop==null || stop is Array)return ccFail("invalid_branch_stop");
                        var questId:Object=stop.questId;var objectiveId:Object=stop.id;var at:int=ccPair(projection.rows,questId,objectiveId);
                        if(at<0 || assigned["$"+at]===true)return ccFail("hidden_or_duplicate_branch_stop");
                        assigned["$"+at]=true;pairs.push({questId:questId,id:objectiveId});
                    }
                    for(k=0;k<effectCount;k++)
                    {
                        var effect:Object=effects[k];if(effect==null || effect is Array)return ccFail("invalid_effect");
                        var kind:Object=effect.kind;var textKey:Object=effect.textKey;var source:Object=effect.sourceReference;
                        if(["content","reward","relationship","availability"].indexOf(kind)<0 || !ccString(textKey,128) || !/^the_traveler_choice_[A-Za-z0-9_]+$/.test(String(textKey)) || !ccString(source,1024) || effect.verification!=="reviewed")return ccFail("unverified_effect");
                        practical.push({kind:kind,textKey:textKey,sourceReference:source,verification:"reviewed"});
                    }
                    if(stops.length!==stopCount || effects.length!==effectCount)return ccFail("choice_contract_changed");
                    copied.push({id:optionId,stops:pairs,practicalEffects:practical,effectCoverage:"partial"});
                }
                var observed:Object=null;
                if(actual!=null)
                {
                    var observedOption:Object=actual.optionId;var evidenceKind:Object=actual.evidenceKind;var actualSource:Object=actual.sourceReference;
                    if(actual is Array || optionIds["$"+observedOption]!==true || (evidenceKind!=="native_verified" && evidenceKind!=="confirmed_by_user") || !ccString(actualSource,1024))return ccFail("unverified_actual_choice");
                    observed={optionId:observedOption,evidenceKind:evidenceKind,sourceReference:actualSource};
                }
                if(options.length!==optionCount)return ccFail("choice_contract_changed");
                output.push({id:id,sourceReference:reference,options:copied,actual:observed});
            }
            if(input.length!==count || !ccScope(projection,evidence))return ccFail("choice_contract_changed");
            return {applied:true,coverage:"reviewed_partial",decisions:output};
        }
        private function ccProject(base:Object,definitions:Object,plans:Array,planned:Boolean):Object
        {
            var output:Object=ccCopyRow(base);output.rows=[];var decisions:Array=definitions.decisions;
            for(var i:int=0;i<base.rows.length;i++)output.rows.push(ccCopyRow(base.rows[i]));
            var conflicts:Array=[];
            for(i=0;i<decisions.length;i++)
            {
                var decision:Object=decisions[i];var intended:String="";
                for(var p:int=0;p<plans.length;p++)if(plans[p].decisionId===decision.id)intended=plans[p].optionId;
                var chosen:String=decision.actual!=null?decision.actual.optionId:planned?intended:"";
                if(decision.actual!=null && intended!="" && intended!==chosen)conflicts.push({decisionId:decision.id,plannedOptionId:intended,actualOptionId:chosen});
                for(var j:int=0;j<decision.options.length;j++)
                {
                    var option:Object=decision.options[j];
                    for(var k:int=0;k<option.stops.length;k++)
                    {
                        var stop:Object=option.stops[k];var at:int=ccPair(output.rows,stop.questId,stop.id);var row:Object=output.rows[at];
                        row.choiceDecisionId=decision.id;row.choiceOptionId=option.id;
                        row.choiceState=chosen==""?"conditional":chosen===option.id?"selected":"excluded";
                        row.choiceBasis=decision.actual!=null?decision.actual.evidenceKind:chosen!=""?"planned":"unselected";
                        // Completed entries and native state stay authoritative.
                        if(row.completed)continue;
                        if(chosen==""){row.conditional=true;row.automaticSelectable=false;}
                        else if(chosen!==option.id){row.conditional=false;row.automaticSelectable=false;row.candidateIncluded=false;}
                        else {row.conditional=false;row.automaticSelectable=row.candidateIncluded===true && row.nativeAvailable && !row.postponed && row.reason=="candidate";}
                    }
                }
            }
            output.choiceCoverage=definitions.coverage;output.choiceProjection=planned?"planned":"actual";output.choiceConflicts=conflicts;output.actualPrerequisitesUnchanged=true;
            output.canNavigate=false;output.nextCandidate="";
            for(i=0;i<output.rows.length;i++)if(output.rows[i].automaticSelectable){output.nextCandidate=output.rows[i].id;break;}
            return output;
        }
        private function ccAccept(projection:Object,evidence:Object):Object
        {
            var serial:int=ccSerial;
            if(ccSerial>=2147483647 || projection==null || !(projection.rows is Array) || projection.rows.length>64)return ccFail("choice_projection_bound");
            var definitions:Object=ccDefinitions(projection,evidence);
            if(!definitions.applied || serial!==ccSerial)return ccFail("choice_contract_rejected");
            var base:Object=ccCopyRow(projection);base.rows=[];var rowCount:int=projection.rows.length;
            for(var index:int=0;index<rowCount;index++)base.rows.push(ccCopyRow(projection.rows[index]));
            if(projection.rows.length!==rowCount || serial!==ccSerial)return ccFail("choice_contract_retired");
            var live:Object=ccProject(base,definitions,[],false);
            if(serial!==ccSerial)return ccFail("choice_contract_retired");
            var plans:Array=[];
            if(ccRemember!=null && ccRemember.owner===projection.owner && ccRemember.bindingGeneration===projection.bindingGeneration && ccRemember.loadSerial===projection.checkpointLoadSerial)
                for(var i:int=0;i<ccRemember.plans.length;i++)for(var j:int=0;j<definitions.decisions.length;j++)if(ccRemember.plans[i].decisionId===definitions.decisions[j].id)
                    for(var k:int=0;k<definitions.decisions[j].options.length;k++)if(ccRemember.plans[i].optionId===definitions.decisions[j].options[k].id)plans.push(ccRemember.plans[i]);
            ccSerial++;ccState={base:base,live:live,definitions:definitions,plans:plans,revision:ccSerial,loadSerial:live.checkpointLoadSerial,checkpointRevision:live.checkpointRevision};
            ccRemember={owner:projection.owner,bindingGeneration:projection.bindingGeneration,loadSerial:projection.checkpointLoadSerial,plans:plans};return live;
        }
        private function ccCurrent(state:Object):Boolean
        {
            if(state==null || ccState!==state || rpProjection!==state.live || state.live.checkpointLoadSerial!==state.loadSerial || state.live.checkpointRevision!==state.checkpointRevision || !wpOpen || !wjLive || stage==null)return false;
            var view:Object=wmAdapter.getView();
            return state.live.checkpointLoadSerial===state.loadSerial && state.live.checkpointRevision===state.checkpointRevision && view.known.fresh===true && view.owner===state.live.owner && view.bindingGeneration===state.live.bindingGeneration && view.known.requestId===state.live.catalogueRequestId && view.known.context===state.live.catalogueContext &&
                (state.live.mode!=="manual" || (view.selectedFresh===true && view.runtimeEpoch===state.live.runtimeEpoch && view.revision===state.live.revision)) && ccState===state && rpProjection===state.live;
        }
        public function ccPlan(decisionId:Object,optionId:Object,expectedRevision:Object):Object
        {
            var state:Object=ccState;var serial:int=ccSerial;
            if(!ccCurrent(state) || expectedRevision!==state.revision || state.revision>=2147483647 || !ccString(decisionId,128) || (optionId!==null && !ccString(optionId,128)))return ccFail("stale_choice_plan");
            var found:Boolean=false;
            for(var i:int=0;i<state.definitions.decisions.length;i++)
            {
                var decision:Object=state.definitions.decisions[i];
                if(decision.id!==decisionId)continue;
                for(var j:int=0;j<decision.options.length;j++)if(optionId===null || decision.options[j].id===optionId)found=true;
            }
            if(!found)return ccFail("unknown_choice_option");
            var plans:Array=[];
            for(i=0;i<state.plans.length;i++)if(state.plans[i].decisionId!==decisionId)plans.push(state.plans[i]);
            if(optionId!==null)plans.push({decisionId:decisionId,optionId:optionId});
            if(!ccCurrent(state) || ccSerial!==serial || ccState!==state)return ccFail("stale_choice_plan");
            ccSerial++;state.plans=plans;state.revision=ccSerial;ccRemember.plans=plans;jpResult=null;ccReplan(state);wjRenderWanted=true;
            return {applied:true,revision:state.revision,actualHistoryChanged:false,nativeStateChanged:false,insertionRequiresAcceptance:true};
        }
        private function ccPlanned(projection:Object):Object
        {return ccState!=null && ccState.live===projection?ccProject(ccState.base,ccState.definitions,ccState.plans,true):projection;}
        private function ccReplan(state:Object):void
        {
            if(!ccCurrent(state) || state.options==null || jpPlanner==null)return;
            var serial:int=ccSerial;var result:Object=jpPlanner.plan(ccJourney(state.live),null,null,state.options);
            result.routeRows=result.rows;result.choiceRows=ccPlanned(state.live).rows;if(state.live.mode=="manual")result.rows=result.choiceRows;result.choiceCoverage=state.definitions.coverage;result.choicePlanDoesNotUnlockNativeState=true;
            if(ccCurrent(state) && ccSerial===serial && ccState===state)jpResult=result;
        }
        // Excluded rows stay visible in the plan; guidance skips only exact
        // actual exclusions. Native state and manual membership are unchanged.
        private function ccJourney(projection:Object):Object
        {
            var planned:Object=ccPlanned(projection);var result:Object=ccCopyRow(planned);result.rows=[];
            // Route policy supplies checkpointLoadSerial; JourneyPlanner uses
            // loadSerial. Normalize the copied snapshot for initial and later plans.
            result.loadSerial=result.checkpointLoadSerial;
            for(var i:int=0;i<planned.rows.length;i++)
            {var row:Object=planned.rows[i];if(row.completed || (!row.conditional && row.choiceState!=="excluded"))result.rows.push(row);}
            return result;
        }
        private function ccGuidance(projection:Object):Object
        {
            if(projection==null || projection.choiceProjection!=="actual")return projection;
            var copy:Object=ccCopyRow(projection);copy.rows=[];
            for(var i:int=0;i<projection.rows.length;i++)
            {var row:Object=projection.rows[i];if(row.completed || row.choiceState!=="excluded")copy.rows.push(row);}
            return copy;
        }
        public function ccView():Object
        {
            var state:Object=ccState;var serial:int=ccSerial;
            if(!ccCurrent(state))return ccFail("fresh_choice_projection_required");
            var result:Object={applied:true,revision:state.revision,coverage:state.definitions.coverage,decisions:state.definitions.decisions,plans:state.plans,
                projection:ccPlanned(state.live),fullStoryExpanded:false,storyCoverage:"unavailable",persistenceVerified:false,policyFreshnessVerified:false,requiresFreshPolicyRequest:true,insertionRequiresAcceptance:true};
            var copy:Object=jpCopy(result,0);
            if(!ccCurrent(state) || ccSerial!==serial || ccState!==state)return ccFail("fresh_choice_projection_required");
            return copy;
        }
