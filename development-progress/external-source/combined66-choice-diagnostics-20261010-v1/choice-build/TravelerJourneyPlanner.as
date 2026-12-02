package
{
    /** Cost/order planning over explicit current evidence. No native writes or movement.
     * Actual candidate adapter owns journal eligibility; itinerary owns mandatory AND
     * validation. Caller supplies audited directed traversal durations and access.
     * Missing graph/dependencies produce unknowns, never straight lines/free travel.
     * Graph scope is one owner/catalogue/load/revision. Maximum64 activities,
     *128 graph nodes/768 edges. Exact total-travel ordering at most8 activities;
     * larger sets keep stable prerequisite order, with no optimality claim.
     * Transport-only nodes do not insert content visits. Geometry/navigation,
     * activity-duration/wait scheduling and full authored coverage stay separate.
     */
    public final class TravelerJourneyPlanner
    {
        public function TravelerJourneyPlanner() { super(); }
        private function fail(reason:String):Object
        { return {applied:false,reason:reason,rows:[],legs:[],travelSeconds:null,canNavigate:false,globalRouteVerified:false}; }
        private function integer(value:Object,low:int,high:int):Boolean
        { return typeof value=="number" && isFinite(Number(value)) && Number(value)>=low && Number(value)<=high && Math.floor(Number(value))==Number(value); }
        private function bounded(value:Object,limit:int):Boolean
        { return typeof value=="string" && value.length>0 && value.length<=limit; }
        private function identity(value:Object,prefix:String):Boolean
        { return bounded(value,prefix.length+1024) && value.indexOf(prefix)==0 && value.length>prefix.length; }
        private function pairIndex(rows:Array,questId:String,id:String):int
        { for(var i:int=0;i<rows.length;i++)if(rows[i].questId===questId && rows[i].id===id)return i;return -1; }
        private function scope(input:Object,projection:Object):Boolean
        { return input!=null && !(input is Array) && input.owner===projection.owner && input.bindingGeneration===projection.bindingGeneration && input.catalogueRequestId===projection.catalogueRequestId && input.catalogueContext===projection.catalogueContext && input.loadSerial===projection.loadSerial && input.checkpointRevision===projection.checkpointRevision; }
        private function validOptions(options:Object):Boolean
        {
            return options!=null && !(options is Array) && (options.questFocusMode==null || integer(options.questFocusMode,0,1)) && integer(options.fastTravelMode,0,2) && integer(options.fastTravelThresholdMetres,0,1000000) &&
                (options.fastTravelMode!=1 || options.fastTravelThresholdMetres>0) && integer(options.ordinaryTravelMode,0,3) &&
                typeof options.allowBoatShortcuts=="boolean" && typeof options.preserveDestination=="boolean" &&
                (options.currentMode=="foot" || options.currentMode=="horse" || options.currentMode=="unknown") &&
                (options.destination==null || (identity(options.destination.questId,"quest:") && identity(options.destination.id,"journal:")));
        }
        private function copyOptions(options:Object):Object
        { return {questFocusMode:options.questFocusMode==null?0:options.questFocusMode,fastTravelMode:options.fastTravelMode,fastTravelThresholdMetres:options.fastTravelThresholdMetres,ordinaryTravelMode:options.ordinaryTravelMode,allowBoatShortcuts:options.allowBoatShortcuts,preserveDestination:options.preserveDestination,currentMode:options.currentMode,destination:options.destination==null?null:{questId:options.destination.questId,id:options.destination.id}}; }
        private function copyRows(projection:Object):Object
        {
            if(projection==null || projection is Array || projection.applied!==true || (projection.mode!="manual" && projection.mode!="automatic_candidates") ||
                !(projection.rows is Array) || projection.rows.length>64 || !bounded(projection.owner,128) || !integer(projection.bindingGeneration,1,2147483647) ||
                !integer(projection.catalogueRequestId,1,2147483647) || !bounded(projection.catalogueContext,128) || !integer(projection.loadSerial,1,2147483647) || !integer(projection.checkpointRevision,0,2147483647))return fail("invalid_projection");
            var count:int=projection.rows.length;
            var output:Array=[];
            var units:int=0;
            for(var i:int=0;i<count;i++)
            {
                var input:Object=projection.rows[i];
                if(input==null || input is Array)return fail("invalid_row");
                var row:Object={questId:input.questId,id:input.id,completed:input.completed,nativeAvailable:input.nativeAvailable,postponed:input.postponed,conditional:input.conditional,automaticSelectable:input.automaticSelectable,reason:input.reason,prerequisiteState:input.prerequisiteState,forcedState:input.forcedState};
                if(!identity(row.questId,"quest:") || !identity(row.id,"journal:") || typeof row.completed!="boolean" || typeof row.nativeAvailable!="boolean" || typeof row.postponed!="boolean" || typeof row.conditional!="boolean" || typeof row.automaticSelectable!="boolean" || !bounded(row.reason,64) ||
                    (row.prerequisiteState!="unknown" && row.prerequisiteState!="met" && row.prerequisiteState!="blocked") || (row.forcedState!="unknown" && row.forcedState!="ready" && row.forcedState!="blocked") || pairIndex(output,row.questId,row.id)>=0)return fail("invalid_row");
                if(row.automaticSelectable && (row.completed || !row.nativeAvailable || row.postponed || row.conditional || row.reason!="candidate"))return fail("inconsistent_row");
                if(row.completed && row.reason!="completed")return fail("inconsistent_row");
                units+=row.questId.length+row.id.length;if(units>262144)return fail("identity_payload_bound");
                output.push(row);
            }
            if(projection.rows.length!=count)return fail("projection_changed");
            return {applied:true,rows:output};
        }
        private function dependencies(rows:Array,evidence:Object,projection:Object,membershipCount:int):Object
        {
            if(evidence==null)return {applied:true,known:false,parents:[],correction:[],order:[]};
            if(!scope(evidence,projection) || evidence.coverage!=="verified_mandatory_and" || !(evidence.rows is Array) || evidence.rows.length!=rows.length)return fail("invalid_dependencies");
            var count:int=evidence.rows.length;
            var catalogue:Array=[];
            var states:Array=[];
            var parents:Array=[];
            var order:Array=[];
            for(var i:int=0;i<rows.length;i++){parents.push([]);catalogue.push(null);states.push({id:"stop:"+i,completed:rows[i].completed,eligible:rows[i].nativeAvailable && !rows[i].postponed && !rows[i].conditional});if(i<membershipCount)order.push("stop:"+i);}
            for(i=0;i<count;i++)
            {
                var input:Object=evidence.rows[i];
                if(input==null || input is Array)return fail("invalid_dependencies");
                var questId:Object=input.questId; var id:Object=input.id; var required:Object=input.prerequisites; var reference:Object=input.sourceReference;
                if(!identity(questId,"quest:") || !identity(id,"journal:") || !bounded(reference,1024) || !(required is Array) || required.length>64 || input.hasOwnProperty("requiresAny"))return fail("invalid_dependencies");
                var at:int=pairIndex(rows,questId,id);if(at<0 || catalogue[at]!=null)return fail("invalid_dependencies");
                var n:int=required.length;var ids:Array=[];
                for(var j:int=0;j<n;j++)
                {
                    var dep:Object=required[j];
                    if(dep==null || dep is Array || !identity(dep.questId,"quest:") || !identity(dep.id,"journal:"))return fail("invalid_dependencies");
                    var index:int=pairIndex(rows,dep.questId,dep.id);if(index<0 || parents[at].indexOf(index)>=0)return fail("unknown_or_duplicate_prerequisite");
                    parents[at].push(index);ids.push("stop:"+index);
                }
                if(required.length!=n)return fail("dependencies_changed");
                catalogue[at]={id:"stop:"+at,prerequisites:ids};
            }
            if(evidence.rows.length!=count)return fail("dependencies_changed");
            var core:TravelerItinerary=new TravelerItinerary();
            var registered:Object=core.setCatalogue("journey:current",catalogue);if(!registered.applied)return fail(registered.reason);
            core.applySnapshot("journey:current",states);
            var preview:Object=core.previewOrder(order);if(!preview.applied)return fail(preview.reason);
            var corrected:Array=[];
            for(i=0;i<preview.correction.length;i++)corrected.push(int(String(preview.correction[i]).substr(5)));
            return {applied:true,known:true,parents:parents,valid:preview.valid,correction:corrected};
        }
        private function nodeIndex(nodes:Array,id:String):int
        { for(var i:int=0;i<nodes.length;i++)if(nodes[i].id===id)return i;return -1; }
        private function graph(input:Object,projection:Object,rows:Array):Object
        {
            if(input==null)return {applied:true,known:false,nodes:[],edges:[],start:-1,targets:[]};
            if(!scope(input,projection) || !bounded(input.sourceReference,1024) || !(input.nodes is Array) || !(input.edges is Array) || input.nodes.length<1 || input.nodes.length>128 || input.edges.length>768)return fail("invalid_graph");
            var nc:int=input.nodes.length; var ec:int=input.edges.length;var nodes:Array=[]; var edges:Array=[]; var targets:Array=[]; var adjacency:Array=[];
            for(var i:int=0;i<rows.length;i++)targets.push(-1);
            for(i=0;i<nc;i++)
            {
                var src:Object=input.nodes[i];if(src==null || src is Array)return fail("invalid_node");
                var node:Object={id:src.id,world:src.world,kind:src.kind,questId:src.questId,objectiveId:src.objectiveId};
                if(!bounded(node.id,128) || !bounded(node.world,128) || nodeIndex(nodes,node.id)>=0 || (node.kind!="player" && node.kind!="land" && node.kind!="boat" && node.kind!="signpost" && node.kind!="objective"))return fail("invalid_node");
                if(node.kind=="objective")
                {
                    if(!identity(node.questId,"quest:") || !identity(node.objectiveId,"journal:"))return fail("invalid_endpoint");
                    var at:int=pairIndex(rows,node.questId,node.objectiveId);if(at<0 || targets[at]>=0)return fail("ambiguous_endpoint");targets[at]=i;
                }
                else if(node.questId!=null || node.objectiveId!=null)return fail("invalid_endpoint");
                nodes.push(node);adjacency.push([]);
            }
            var start:int=nodeIndex(nodes,input.startNode);if(start<0 || nodes[start].kind!="player")return fail("invalid_start");
            for(i=0;i<ec;i++)
            {
                src=input.edges[i];if(src==null || src is Array)return fail("invalid_edge");
                var edge:Object={from:src.from,to:src.to,mode:src.mode,status:src.status,seconds:src.seconds,metres:src.metres,accessVerified:src.accessVerified,necessary:src.necessary,ordinaryConnectionAbsentVerified:src.ordinaryConnectionAbsentVerified,sourceReference:src.sourceReference};
                if(!bounded(edge.from,128) || !bounded(edge.to,128))return fail("invalid_edge");
                var from:int=nodeIndex(nodes,edge.from); var to:int=nodeIndex(nodes,edge.to);
                if(from<0 || to<0 || from==to || !bounded(edge.sourceReference,1024) || typeof edge.accessVerified!="boolean" || typeof edge.necessary!="boolean" || typeof edge.ordinaryConnectionAbsentVerified!="boolean" ||
                    (edge.status!="verified" && edge.status!="unknown" && edge.status!="unavailable") ||
                    (edge.mode!="foot" && edge.mode!="horse" && edge.mode!="boat" && edge.mode!="board" && edge.mode!="disembark" && edge.mode!="fast_travel" && edge.mode!="transition"))return fail("invalid_edge");
                if(edge.status=="verified")
                { if(typeof edge.seconds!="number" || !isFinite(Number(edge.seconds)) || edge.seconds<0 || edge.seconds>10000000 || typeof edge.metres!="number" || !isFinite(Number(edge.metres)) || edge.metres<0 || edge.metres>10000000 || !edge.accessVerified)return fail("invalid_verified_cost"); }
                else if(edge.seconds!==null || edge.metres!==null)return fail("unknown_cost_must_be_null");
                var boatFrom:Boolean=nodes[from].kind=="boat"; var boatTo:Boolean=nodes[to].kind=="boat";
                if((edge.mode=="boat" && (!boatFrom || !boatTo)) || (edge.mode=="board" && (boatFrom || !boatTo)) || (edge.mode=="disembark" && (!boatFrom || boatTo)) || ((edge.mode=="foot" || edge.mode=="horse") && (boatFrom || boatTo)) ||
                    (edge.mode=="fast_travel" && (nodes[from].kind!="signpost" || nodes[to].kind!="signpost")) || (edge.mode=="transition" && (nodes[from].world===nodes[to].world || !edge.necessary || !edge.ordinaryConnectionAbsentVerified)))return fail("invalid_transport_structure");
                if((edge.mode=="foot" || edge.mode=="horse" || edge.mode=="board" || edge.mode=="disembark") && nodes[from].world!==nodes[to].world)return fail("unverified_world_connection");
                edge.from=from;edge.to=to;adjacency[from].push(edges.length);edges.push(edge);
            }
            if(input.nodes.length!=nc || input.edges.length!=ec)return fail("graph_changed");
            return {applied:true,known:true,nodes:nodes,edges:edges,start:start,targets:targets,adjacency:adjacency,cache:{}};
        }
        private function allowed(edge:Object,g:Object,options:Object,fast:Boolean):Boolean
        {
            if(edge.status!="verified" || !edge.accessVerified)return false;
            if(edge.mode=="fast_travel")
            {
                var required:Boolean=edge.necessary && edge.ordinaryConnectionAbsentVerified && g.nodes[edge.from].world!==g.nodes[edge.to].world;
                return required || (fast && options.fastTravelMode!=2);
            }
            if(edge.mode=="boat" && !options.allowBoatShortcuts && !edge.necessary)return false;
            if(edge.mode=="foot" || edge.mode=="horse")
            {
                if(edge.mode=="foot" && edge.necessary)return true;
                if(options.ordinaryTravelMode==0)return true;
                var selected:String=options.ordinaryTravelMode==1?options.currentMode:options.ordinaryTravelMode==2?"horse":"foot";
                if(edge.mode!=selected)return false;
            }
            return true;
        }
        private function path(g:Object,source:int,target:int,options:Object,fast:Boolean,ordinaryOnly:Boolean):Object
        {
            if(!g.known || source<0 || target<0)return {known:false,reason:"location_or_traversal_unknown",seconds:null,metres:null,edges:[]};
            if(source==target)return {known:true,seconds:0,metres:0,edges:[]};
            var n:int=g.nodes.length;
            var cacheKey:String="$"+source+":"+fast+":"+ordinaryOnly;
            var saved:Object=g.cache[cacheKey];
            var dist:Array; var metres:Array; var parent:Array;
            var i:int; var round:int; var at:int;
            if(saved==null)
            {
                dist=[];metres=[];parent=[];var used:Array=[];
                for(i=0;i<n;i++){dist.push(1e30);metres.push(0);parent.push(-1);used.push(false);}dist[source]=0;
                for(round=0;round<n;round++)
                {
                    at=-1;for(i=0;i<n;i++)if(!used[i] && (at<0 || dist[i]<dist[at]))at=i;
                    if(at<0 || dist[at]>=1e30)break;used[at]=true;
                    for(i=0;i<g.adjacency[at].length;i++)
                    {
                        var edgeIndex:int=g.adjacency[at][i];var edge:Object=g.edges[edgeIndex];
                        if(!allowed(edge,g,options,fast) || (ordinaryOnly && (edge.mode=="fast_travel" || edge.mode=="transition")))continue;
                        var value:Number=dist[at]+Number(edge.seconds);
                        if(value<dist[edge.to]){dist[edge.to]=value;metres[edge.to]=metres[at]+Number(edge.metres);parent[edge.to]=edgeIndex;}
                    }
                }
                saved={dist:dist,metres:metres,parent:parent};g.cache[cacheKey]=saved;
            }
            else{dist=saved.dist;metres=saved.metres;parent=saved.parent;}
            if(dist[target]>=1e30)return {known:false,reason:"no_supported_path",seconds:null,metres:null,edges:[]};
            var chain:Array=[];at=target;
            for(round=0;round<n && at!=source;round++){var e:int=parent[at];if(e<0)return {known:false,reason:"invalid_path",seconds:null,metres:null,edges:[]};chain.unshift(e);at=g.edges[e].from;}
            if(at!=source)return {known:false,reason:"invalid_path",seconds:null,metres:null,edges:[]};
            return {known:true,seconds:dist[target],metres:metres[target],edges:chain};
        }
        private function leg(g:Object,source:int,target:int,options:Object):Object
        {
            var ordinary:Object=path(g,source,target,options,false,true);
            var consider:Boolean=options.fastTravelMode==0 || (options.fastTravelMode==1 && ordinary.known && ordinary.metres>options.fastTravelThresholdMetres);
            var selected:Object=path(g,source,target,options,consider,false);
            // Equal cost retains ordinary travel rather than gratuitous transitions.
            if(ordinary.known && (!selected.known || ordinary.seconds<=selected.seconds))selected=ordinary;
            return {known:selected.known,reason:selected.known?"":"no_supported_path",seconds:selected.seconds,metres:selected.metres,edges:selected.edges,ordinarySeconds:ordinary.seconds,ordinaryMetres:ordinary.metres,thresholdKnown:ordinary.known};
        }
        private function ready(at:int,chosen:Array,parents:Array,rows:Array):Boolean
        { for(var i:int=0;i<parents[at].length;i++){var p:int=parents[at][i];if(!rows[p].completed && chosen.indexOf(p)<0)return false;}return true; }
        private function total(order:Array,legs:Array):Number
        { var sum:Number=0; var from:int=0;for(var i:int=0;i<order.length;i++){var value:Object=legs[from][order[i]];if(!value.known)return 1e30;sum+=Number(value.seconds);from=order[i]+1;}return sum; }
        // Sequence evidence is a separate authored fact. Native activation,
        // child order and common quest identity never imply a forced chain.
        private function sequences(rows:Array,evidence:Object,projection:Object):Object
        {
            var next:Array=[];var previous:Array=[];
            for(var i:int=0;i<rows.length;i++){next.push(-1);previous.push(-1);}
            if(evidence==null)return {applied:true,known:false,coverage:"unknown",next:next,previous:previous};
            var coverage:Object=evidence.coverage;var chains:Object=evidence.chains;
            if(!scope(evidence,projection) || (coverage!=="verified_complete_sequences" && coverage!=="verified_partial_sequences") || !(chains is Array) || chains.length>64)return fail("invalid_sequences");
            var count:int=chains.length;var visits:int=0;
            for(i=0;i<count;i++)
            {
                var chain:Object=chains[i];if(chain==null || chain is Array)return fail("invalid_sequence");
                var kind:Object=chain.kind;var reference:Object=chain.sourceReference;var members:Object=chain.members;
                if((kind!=="non_interruptible" && kind!=="time_critical") || !bounded(reference,1024) || !(members is Array) || members.length<2 || members.length>64)return fail("invalid_sequence");
                var n:int=members.length;var seen:Array=[];var prior:int=-1;
                for(var j:int=0;j<n;j++)
                {
                    if(++visits>4096)return fail("sequence_bound");
                    var member:Object=members[j];if(member==null || member is Array)return fail("invalid_sequence_member");
                    var quest:Object=member.questId;var id:Object=member.id;
                    if(!identity(quest,"quest:") || !identity(id,"journal:"))return fail("invalid_sequence_member");
                    var at:int=pairIndex(rows,quest,id);if(at<0 || seen.indexOf(at)>=0)return fail("unknown_or_duplicate_sequence_member");seen.push(at);
                    if(rows[at].completed){if(prior>=0)return fail("sequence_completion_conflict");continue;}
                    if(prior>=0)
                    {
                        if((next[prior]>=0 && next[prior]!=at) || (previous[at]>=0 && previous[at]!=prior))return fail("conflicting_sequences");
                        next[prior]=at;previous[at]=prior;
                    }
                    prior=at;
                }
                if(members.length!=n)return fail("sequences_changed");
            }
            if(chains.length!=count || !scope(evidence,projection) || evidence.coverage!==coverage)return fail("sequences_changed");
            for(i=0;i<rows.length;i++)
            {
                var cursor:int=i;
                for(j=0;j<=rows.length && cursor>=0;j++)cursor=next[cursor];
                if(cursor>=0)return fail("sequence_cycle");
            }
            return {applied:true,known:coverage=="verified_complete_sequences",coverage:coverage,next:next,previous:previous};
        }
        private function sequenceReady(at:int,order:Array,sequence:Object):Boolean
        {
            var last:int=order.length>0?order[order.length-1]:-1;
            if(sequence.previous[at]>=0 && last!=sequence.previous[at])return false;
            return last<0 || sequence.next[last]<0 || sequence.next[last]==at;
        }
        private function sequenceOrder(order:Array,sequence:Object):Boolean
        {
            var prefix:Array=[];
            for(var i:int=0;i<order.length;i++){if(!sequenceReady(order[i],prefix,sequence))return false;prefix.push(order[i]);}
            return order.length==0 || sequence.next[order[order.length-1]]<0;
        }
        private function questSwitches(order:Array,rows:Array):int
        { var count:int=0;for(var i:int=1;i<order.length;i++)if(rows[order[i-1]].questId!==rows[order[i]].questId)count++;return count; }
        private function search(order:Array,remaining:Array,parents:Array,rows:Array,legs:Array,locked:int,best:Object,sequence:Object,focus:int):void
        {
            if(remaining.length==0)
            {
                var cost:Number=total(order,legs);var switches:int=questSwitches(order,rows);
                if(cost<1e30 && (best.order==null || (focus==1 && switches<best.switches) || ((focus==0 || switches==best.switches) && cost<best.cost)))
                {best.cost=cost;best.switches=switches;best.order=order.concat();}return;
            }
            for(var i:int=0;i<remaining.length;i++)
            {
                var at:int=remaining[i];
                if((order.length==0 && locked>=0 && at!=locked) || !ready(at,order,parents,rows) || !sequenceReady(at,order,sequence))continue;
                var next:Array=order.concat();next.push(at);var partial:Number=total(next,legs);var changes:int=questSwitches(next,rows);
                if(partial>=1e30 || (best.order!=null && ((focus==0 && partial>=best.cost) || (focus==1 && (changes>best.switches || (changes==best.switches && partial>=best.cost))))))continue;
                var rest:Array=remaining.concat();rest.splice(i,1);search(next,rest,parents,rows,legs,locked,best,sequence,focus);
            }
        }
        public function plan(projection:Object,dependencyEvidence:Object,traversalEvidence:Object,options:Object,sequenceEvidence:Object=null):Object
        {
            if(!validOptions(options))return fail("invalid_options");
            var captured:Object={owner:projection!=null?projection.owner:null,bindingGeneration:projection!=null?projection.bindingGeneration:null,catalogueRequestId:projection!=null?projection.catalogueRequestId:null,catalogueContext:projection!=null?projection.catalogueContext:null,loadSerial:projection!=null?projection.loadSerial:null,checkpointRevision:projection!=null?projection.checkpointRevision:null};
            var opt:Object=copyOptions(options);if(!validOptions(opt))return fail("invalid_options");
            if(projection==null || !(projection.rows is Array) || (projection.supportRows!=null && !(projection.supportRows is Array)))return fail("invalid_projection");
            var membershipCount:int=projection.rows.length;var support:Array=projection.supportRows!=null?projection.supportRows:[];
            var supportCount:int=support.length;
            if(membershipCount+supportCount>64)return fail("planning_capacity");
            var combined:Object={applied:projection.applied,mode:projection.mode,owner:captured.owner,bindingGeneration:captured.bindingGeneration,catalogueRequestId:captured.catalogueRequestId,catalogueContext:captured.catalogueContext,loadSerial:captured.loadSerial,checkpointRevision:captured.checkpointRevision,rows:projection.rows.concat(support)};
            var copy:Object=copyRows(combined);if(!copy.applied)return copy;var rows:Array=copy.rows;
            var deps:Object=dependencies(rows,dependencyEvidence,captured,membershipCount);if(!deps.applied)return deps;
            var sequence:Object=sequences(rows,sequenceEvidence,captured);if(!sequence.applied)return sequence;
            var g:Object=graph(traversalEvidence,captured,rows);if(!g.applied)return g;
            var order:Array=[]; var active:Array=[]; var correction:Array=[];var blocked:String="";var constraintKnown:Boolean=deps.known && sequence.known;
            for(var i:int=0;i<membershipCount;i++)
            {
                order.push({questId:rows[i].questId,id:rows[i].id,completed:rows[i].completed,nativeAvailable:rows[i].nativeAvailable,originalIndex:i});
                if(rows[i].forcedState!=="ready" || rows[i].prerequisiteState=="unknown")constraintKnown=false;
                if(!rows[i].completed && rows[i].nativeAvailable && !rows[i].postponed)
                {
                    if(rows[i].conditional)blocked="choice_required";
                    if(rows[i].reason=="verified_constraint_blocked")blocked="verified_constraint_blocked";
                    if(rows[i].automaticSelectable)active.push(i);
                }
            }
            if(deps.known && !deps.valid)
            {
                for(i=0;i<deps.correction.length;i++)correction.push({questId:rows[deps.correction[i]].questId,id:rows[deps.correction[i]].id});
                if(projection.mode=="manual")blocked="prerequisites";
                else{active=[];for(i=0;i<deps.correction.length;i++)if(rows[deps.correction[i]].automaticSelectable)active.push(deps.correction[i]);}
            }
            if(correction.length>0)
            {
                var proposedActive:Array=[];
                for(i=0;i<deps.correction.length;i++)if(!rows[deps.correction[i]].completed)proposedActive.push(deps.correction[i]);
                if(!sequenceOrder(proposedActive,sequence)){correction=[];blocked="verified_sequence_conflict";}
            }
            if(deps.known && blocked=="")for(i=0;i<active.length;i++)for(var dependency:int=0;dependency<deps.parents[active[i]].length;dependency++)
            { var required:int=deps.parents[active[i]][dependency];if(!rows[required].completed && active.indexOf(required)<0)blocked="required_prerequisite_not_eligible"; }
            for(i=0;i<active.length;i++)
                if((sequence.next[active[i]]>=0 && active.indexOf(sequence.next[active[i]])<0) || (sequence.previous[active[i]]>=0 && active.indexOf(sequence.previous[active[i]])<0))blocked="sequence_member_not_eligible";
            var costs:Array=[];
            for(var source:int=0;source<=rows.length;source++)
            {
                var list:Array=[];
                for(var target:int=0;target<rows.length;target++)list.push(leg(g,source==0?g.start:g.targets[source-1],g.targets[target],opt));
                costs.push(list);
            }
            var locked:int=-1;
            if(opt.preserveDestination && opt.destination!=null)
            { locked=pairIndex(rows,opt.destination.questId,opt.destination.id);if(active.indexOf(locked)<0)return fail("destination_not_eligible"); }
            var optimized:Boolean=false; var optimal:Boolean=false;
            if(projection.mode=="automatic_candidates" && constraintKnown && blocked=="" && active.length<=8)
            {
                var best:Object={cost:1e30,switches:2147483647,order:null};search([],active,deps.parents,rows,costs,locked,best,sequence,opt.questFocusMode);
                if(best.order!=null){active=best.order;optimized=true;optimal=true;}
                else if(locked>=0)blocked="destination_prerequisite_or_traversal_unknown";
            }
            if(projection.mode=="automatic_candidates" && opt.preserveDestination && locked>=0 && active.length>0 && active[0]!=locked && !optimized)blocked="destination_preservation_requires_supported_order";
            if(blocked=="" && !sequenceOrder(active,sequence))blocked="verified_sequence_conflict";
            var resultRows:Array=order.concat();
            if(projection.mode=="automatic_candidates" && (optimized || (deps.known && !deps.valid)))
            { resultRows=[];for(i=0;i<active.length;i++)resultRows.push({questId:rows[active[i]].questId,id:rows[active[i]].id,completed:rows[active[i]].completed,nativeAvailable:rows[active[i]].nativeAvailable,originalIndex:active[i]});for(i=0;i<order.length;i++)if(active.indexOf(i)<0)resultRows.push(order[i]); }
            var output:Array=[]; var from:int=0; var travel:Number=0; var known:Boolean=true;
            if(blocked=="")for(i=0;i<active.length;i++)
            {
                var segment:Object=costs[from][active[i]];var steps:Array=[];
                for(var j:int=0;j<segment.edges.length;j++){var e:Object=g.edges[segment.edges[j]];steps.push({mode:e.mode,seconds:e.seconds,metres:e.metres,from:g.nodes[e.from].id,to:g.nodes[e.to].id,sourceReference:e.sourceReference,necessary:e.necessary});}
                output.push({questId:rows[active[i]].questId,id:rows[active[i]].id,known:segment.known,reason:segment.reason,seconds:segment.seconds,metres:segment.metres,ordinarySeconds:segment.ordinarySeconds,ordinaryMetres:segment.ordinaryMetres,steps:steps});
                if(segment.known)travel+=Number(segment.seconds);else known=false;from=active[i]+1;
            }
            if((options.questFocusMode==null?0:options.questFocusMode)!==opt.questFocusMode)return fail("focus_options_changed");
            if(sequenceEvidence!=null && !scope(sequenceEvidence,captured))return fail("sequences_changed");
            if(projection.rows.length!=membershipCount || support.length!=supportCount || !scope(projection,captured))return fail("projection_changed");
            return {applied:true,questFocusMode:opt.questFocusMode,questFocusApplied:optimized && opt.questFocusMode==1,sequenceCoverage:sequence.coverage,sequenceConstraintsEnforced:sequence.coverage!="unknown" && blocked=="",interruptionSafetyKnown:constraintKnown,reason:blocked,rows:resultRows,legs:output,correction:correction,correctionRequiresAcceptance:correction.length>0 && projection.mode=="manual",manualOrderPreserved:projection.mode=="manual",dependencyCoverage:deps.known?"verified_mandatory_and":"unknown",constraintsKnown:constraintKnown,travelCostKnown:known && blocked=="",travelSeconds:known && blocked==""?travel:null,optimized:optimized,optimalWithinProvidedGraph:optimal,optimizationLimit:8,canNavigate:false,globalRouteVerified:false,geometryVerified:false,fullCatalogue:false,waitingAndActivityDurationKnown:false,totalElapsedSeconds:null};
        }
        /** Integrate current native-owned selection/catalogue policy; no cached DTO.
         * Caller passes exact checkpoint policy correlation, not a fabricated run ID.
         */
        public function projectAndPlan(source:TravelerManualSelection,settings:Object,policyEvidence:Array,selectionOnly:Boolean,checkpoint:Object,dependencyEvidence:Object,traversalEvidence:Object,options:Object,sequenceEvidence:Object=null):Object
        {
            if(source==null || checkpoint==null || !integer(checkpoint.loadSerial,1,2147483647) || !integer(checkpoint.revision,0,2147483647))return fail("invalid_checkpoint_scope");
            var before:Object=source.getView();var load:int=checkpoint.loadSerial; var revision:int=checkpoint.revision;
            var adapter:TravelerRouteCandidateAdapter=new TravelerRouteCandidateAdapter();var projection:Object=adapter.project(source,settings,policyEvidence,selectionOnly);if(!projection.applied)return projection;
            projection.loadSerial=load;projection.checkpointRevision=revision;
            projection.supportRows=[];
            if(selectionOnly && dependencyEvidence!=null && dependencyEvidence.rows is Array && dependencyEvidence.rows.length<=64)
            {
                var known:Object=adapter.project(source,settings,policyEvidence,false);if(!known.applied)return known;
                var evidenceCount:int=dependencyEvidence.rows.length;
                for(var k:int=0;k<evidenceCount;k++)
                {
                    var item:Object=dependencyEvidence.rows[k];if(item==null)return fail("invalid_dependencies");
                    var questId:Object=item.questId; var id:Object=item.id;
                    if(!identity(questId,"quest:") || !identity(id,"journal:"))return fail("invalid_dependencies");
                    if(pairIndex(projection.rows,questId,id)<0 && pairIndex(projection.supportRows,questId,id)<0)
                    {
                        var found:int=pairIndex(known.rows,questId,id);if(found<0)return fail("unknown_prerequisite");
                        projection.supportRows.push(known.rows[found]);
                    }
                }
                if(dependencyEvidence.rows.length!=evidenceCount)return fail("dependencies_changed");
            }
            var result:Object=plan(projection,dependencyEvidence,traversalEvidence,options,sequenceEvidence);
            var finalLoad:Object=checkpoint.loadSerial; var finalRevision:Object=checkpoint.revision;var now:Object=source.getView();
            if(finalLoad!==load || finalRevision!==revision || now.owner!==before.owner || now.bindingGeneration!==before.bindingGeneration || now.bindingEpoch!==before.bindingEpoch || now.known.fresh!==true || now.known.requestId!==before.known.requestId || now.known.context!==before.known.context ||
                (selectionOnly && (now.selectedFresh!==true || now.runtimeEpoch!==before.runtimeEpoch || now.revision!==before.revision)))return fail("superseded_journey");
            return result;
        }
    }
}
