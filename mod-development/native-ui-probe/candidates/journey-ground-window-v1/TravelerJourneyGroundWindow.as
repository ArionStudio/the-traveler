package
{
    // A bounded observation alongside the journey; never input to its time graph.
    public final class TravelerJourneyGroundWindow
    {
        private var scope:Object=null;
        private var pending:Object=null;
        private var snapshot:Object=null;
        private var epoch:int=0;
        private var lastRequest:int=0;
        public function TravelerJourneyGroundWindow() { super(); }
        private function integer(v:Object,lo:int,hi:int):Boolean
        { return typeof v=="number" && isFinite(Number(v)) && Math.floor(Number(v))==Number(v) && Number(v)>=lo && Number(v)<=hi; }
        private function text(v:Object,max:int):Boolean { return typeof v=="string" && v.length>0 && v.length<=max; }
        private function identity(v:Object,prefix:String):Boolean { return text(v,1024+prefix.length) && v.length>prefix.length && v.indexOf(prefix)==0; }
        private function distance(v:Object):Boolean { return typeof v=="number" && isFinite(Number(v)) && Number(v)>=0 && Number(v)<=10000000; }
        private function capture(p:Object,deferralRevision:int):Object
        {
            if(p==null || p is Array || deferralRevision<0)return null;
            var c:Object={applied:p.applied,mode:p.mode,owner:p.owner,generation:p.bindingGeneration,catalogue:p.catalogueRequestId,catalogueContext:p.catalogueContext,
                load:p.checkpointLoadSerial,revision:p.checkpointRevision,runtimeEpoch:p.runtimeEpoch,membershipRevision:p.revision,deferral: deferralRevision};
            var source:Object=p.rows;
            if(c.applied!==true || c.mode!=="manual" || !text(c.owner,96) || !integer(c.generation,1,2147483647) || !integer(c.catalogue,1,2147483647) || !text(c.catalogueContext,128) ||
                !integer(c.load,1,2147483647) || !integer(c.revision,0,2147483647) || !integer(c.runtimeEpoch,0,2147483647) || !integer(c.membershipRevision,0,2147483647) || !(source is Array))return null;
            var count:int=source.length;if(count<1 || count>64)return null;c.rows=[];
            for(var i:int=0;i<count;i++)
            {
                var item:Object=source[i];if(item==null || item is Array)return null;
                var row:Object={questId:item.questId,objectiveId:item.id,ordinal:item.orderIndex};
                if(!identity(row.questId,"quest:") || !identity(row.objectiveId,"journal:") || row.ordinal!==i)return null;
                for(var j:int=0;j<i;j++)if(c.rows[j].questId===row.questId && c.rows[j].objectiveId===row.objectiveId)return null;
                c.rows.push(row);
            }
            if(source.length!=count)return null;return c;
        }
        private function same(a:Object,b:Object):Boolean
        {
            if(a==null || b==null || a.owner!==b.owner || a.generation!==b.generation || a.catalogue!==b.catalogue || a.catalogueContext!==b.catalogueContext ||
                a.load!==b.load || a.revision!==b.revision || a.deferral!==b.deferral || a.runtimeEpoch!==b.runtimeEpoch || a.membershipRevision!==b.membershipRevision || a.rows.length!=b.rows.length)return false;
            for(var i:int=0;i<a.rows.length;i++)if(a.rows[i].questId!==b.rows[i].questId || a.rows[i].objectiveId!==b.rows[i].objectiveId)return false;
            return true;
        }
        public function close():void { if(epoch<2147483647)epoch++;scope=null;pending=null;snapshot=null; }
        public function open(projection:Object,deferralRevision:int):Boolean
        {
            var before:int=epoch;var captured:Object=capture(projection,deferralRevision);
            if(epoch!=before || epoch>=2147483647)return false;
            close();if(captured==null)return false;scope=captured;return true;
        }
        public function begin(requestId:int,now:int):Object
        {
            if(scope==null || requestId<=lastRequest || now<0)return null;
            lastRequest=requestId;snapshot=null;
            pending={requestId:requestId,started:now};
            return {requestId:requestId,context:scope.owner+":g:"+scope.generation+":journey-window",owner:scope.owner,generation:scope.generation,
                catalogueRequestId:scope.catalogue,catalogueContext:scope.catalogueContext,loadSerial:scope.load,checkpointRevision:scope.revision,deferralRevision:scope.deferral};
        }
        public function receive(data:Object,now:int):Boolean
        {
            var bound:Object=scope;var request:Object=pending;var before:int=epoch;
            if(bound==null || request==null || data==null || data is Array || now<request.started || now-request.started>5000)return false;
            var d:Object={schemaVersion:data.schemaVersion,requestId:data.requestId,context:data.context,owner:data.owner,bindingGeneration:data.bindingGeneration,
                catalogueRequestId:data.catalogueRequestId,catalogueContext:data.catalogueContext,loadSerial:data.loadSerial,checkpointRevision:data.checkpointRevision,deferralRevision:data.deferralRevision,
                corridorSerial:data.corridorSerial,lookaheadEpoch:data.lookaheadEpoch,observedAt:data.observedAt,leaseRemainingMs:data.leaseRemainingMs,worldPath:data.worldPath,
                corridorScope:data.corridorScope,reason:data.reason,windowOnly:data.windowOnly,completeWindowCoverage:data.completeWindowCoverage,travelTimeVerified:data.travelTimeVerified,
                globalRouteVerified:data.globalRouteVerified,optimized:data.optimized,prerequisiteCoverage:data.prerequisiteCoverage,knownDistanceMetres:data.knownDistanceMetres,legs:data.legs};
            if(d.schemaVersion!==1 || d.requestId!==request.requestId || d.context!==bound.owner+":g:"+bound.generation+":journey-window" || d.owner!==bound.owner || d.bindingGeneration!==bound.generation ||
                d.catalogueRequestId!==bound.catalogue || d.catalogueContext!==bound.catalogueContext || d.loadSerial!==bound.load || d.checkpointRevision!==bound.revision || d.deferralRevision!==bound.deferral ||
                !integer(d.corridorSerial,1,2147483647) || !integer(d.lookaheadEpoch,1,2147483647) || !integer(d.observedAt,0,2147483647) || !integer(d.leaseRemainingMs,1,15000) || !text(d.worldPath,1024) ||
                d.corridorScope!=="adjacent_selected_corridors" || typeof d.reason!="string" || d.reason.length>128 || d.windowOnly!==true || typeof d.completeWindowCoverage!="boolean" ||
                d.travelTimeVerified!==false || d.globalRouteVerified!==false || d.optimized!==false || d.prerequisiteCoverage!=="unknown" || !distance(d.knownDistanceMetres) || !(d.legs is Array))return false;
            var count:int=d.legs.length;if(count<1 || count>20)return false;
            var copy:Array=[];var subtotal:Number=0;var allKnown:Boolean=true;var last:int=-1;
            for(var i:int=0;i<count;i++)
            {
                var item:Object=d.legs[i];if(item==null || item is Array)return false;
                var leg:Object={fromOrdinal:item.fromOrdinal,ordinal:item.ordinal,fromQuestId:item.fromQuestId,fromObjectiveId:item.fromObjectiveId,
                    questId:item.questId,objectiveId:item.objectiveId,coverage:item.coverage,reason:item.reason,distanceMetres:item.distanceMetres};
                if(!integer(leg.ordinal,last+1,bound.rows.length-1) || !integer(leg.fromOrdinal,-1,63) || leg.questId!==bound.rows[leg.ordinal].questId || leg.objectiveId!==bound.rows[leg.ordinal].objectiveId ||
                    typeof leg.reason!="string" || leg.reason.length>128 || !distance(leg.distanceMetres))return false;
                if(i==0) { if(leg.fromOrdinal!==-1 || leg.fromQuestId!=="" || leg.fromObjectiveId!=="")return false; }
                else if(leg.fromOrdinal!==last || leg.fromQuestId!==copy[i-1].questId || leg.fromObjectiveId!==copy[i-1].objectiveId)return false;
                if(leg.coverage==="verified_directed_corridor") { if(leg.reason!=="")return false;subtotal+=Number(leg.distanceMetres); }
                else if(leg.coverage==="unknown") { if(leg.reason.length==0 || leg.distanceMetres!==0)return false;leg.distanceMetres=null;allKnown=false; }
                else return false;
                leg.travelSeconds=null;copy.push(leg);last=leg.ordinal;
            }
            var remaining:int=int(d.leaseRemainingMs)-(now-request.started);
            if(d.legs.length!=count || Math.abs(subtotal-Number(d.knownDistanceMetres))>Math.max(0.01,subtotal*0.00001) ||
                (d.completeWindowCoverage && (!allKnown || d.reason!=="")) || remaining<=0 || now>2147483647-remaining || scope!==bound || pending!==request || epoch!=before)return false;
            d.legs=copy;d.knownDistanceMetres=subtotal;d.received=now;d.expires=now+remaining;snapshot=d;pending=null;return true;
        }
        private function unavailable(reason:String):Object
        { return {available:false,reason:reason,legs:[],knownDistanceMetres:null,travelSeconds:null,windowOnly:true,canNavigate:false,travelTimeVerified:false,globalRouteVerified:false,optimized:false,prerequisiteCoverage:"unknown",nativeFreshnessVerified:false,requiresFreshRead:true}; }
        public function view(projection:Object,deferralRevision:int,now:int):Object
        {
            var before:int=epoch;var bound:Object=scope;var saved:Object=snapshot;
            var current:Object=capture(projection,deferralRevision);
            if(epoch!=before || scope!==bound || snapshot!==saved)return unavailable("scope_changed");
            if(!same(bound,current)) { close();return unavailable("scope_changed"); }
            if(saved==null)return unavailable(pending!=null?"read_pending":"native_window_unavailable");
            if(now<saved.received || now>=saved.expires) { snapshot=null;return unavailable("observation_expired"); }
            var rows:Array=[];
            for(var i:int=0;i<saved.legs.length;i++)
            {
                var r:Object=saved.legs[i];rows.push({fromOrdinal:r.fromOrdinal,ordinal:r.ordinal,fromQuestId:r.fromQuestId,fromObjectiveId:r.fromObjectiveId,questId:r.questId,objectiveId:r.objectiveId,
                    coverage:r.coverage,reason:r.reason,distanceMetres:r.distanceMetres,travelSeconds:null});
            }
            return {available:true,reason:saved.reason,legs:rows,knownDistanceMetres:saved.knownDistanceMetres,travelSeconds:null,windowOnly:true,canNavigate:false,travelTimeVerified:false,completeWindowCoverage:saved.completeWindowCoverage,
                worldPath:saved.worldPath,corridorScope:saved.corridorScope,corridorSerial:saved.corridorSerial,lookaheadEpoch:saved.lookaheadEpoch,observedAt:saved.observedAt,
                loadSerial:saved.loadSerial,checkpointRevision:saved.checkpointRevision,deferralRevision:saved.deferralRevision,globalRouteVerified:false,optimized:false,
                prerequisiteCoverage:"unknown",nativeFreshnessVerified:false,requiresFreshRead:true};
        }
    }
}
