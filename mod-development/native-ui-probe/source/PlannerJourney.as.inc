        // Invoked after the existing correlated native policy projection accepts.
        // No graph is inferred from pin coordinates or native journal ordering.
        private var jpPlanner:TravelerJourneyPlanner;
        private var jpResult:Object=null;
        private var jpProjection:Object=null;
        private var jpEpoch:int=0;
        private function jpReset():void
        {
            jpResult=null;
            jpProjection=null;
            if(jpEpoch<2147483647)jpEpoch++;
        }
        private function jpConsumeProjection(projection:Object,data:Object):void
        {
            var epoch:int=jpEpoch;
            if(rpProjection!==projection || projection==null || data==null || jpEpoch==2147483647)return;
            var options:Object={fastTravelMode:data.fastTravelMode,fastTravelThresholdMetres:data.fastTravelThresholdMetres,ordinaryTravelMode:data.ordinaryTravelMode,
                allowBoatShortcuts:data.allowBoatShortcuts,preserveDestination:data.preserveDestination,currentMode:"unknown",destination:null};
            if(rpProjection!==projection || jpEpoch!==epoch)return;
            projection.loadSerial=projection.checkpointLoadSerial;
            if(jpPlanner==null)jpPlanner=new TravelerJourneyPlanner();
            // There is not yet an authenticated objective-linked native graph or
            // mandatory-prerequisite producer. Missing evidence remains null.
            var result:Object=jpPlanner.plan(projection,null,null,options);
            if(rpProjection!==projection || jpEpoch!==epoch || !wpOpen || !wjLive || stage==null)return;
            jpProjection=projection;
            jpResult=result;
            trace("TRAVELER_JOURNEY_UI|stage=planned|request="+data.requestId+"|rows="+(result.rows!=null?result.rows.length:0)+"|cost_known="+(result.travelCostKnown===true)+"|navigation=false");
        }
        private function jpCopy(value:Object,depth:int):Object
        {
            if(depth>8)return null;
            if(value==null || typeof value!="object")return value;
            if(value is Array)
            {
                var list:Array=[];
                if(value.length>8192)return null;
                for(var i:int=0;i<value.length;i++)list.push(jpCopy(value[i],depth+1));
                return list;
            }
            var output:Object={};
            var count:int=0;
            for(var key:String in value)
            { if(++count>64)return null;output[key]=jpCopy(value[key],depth+1); }
            return output;
        }
        public function GetTravelerJourneyPlan():Object
        {
            if(jpResult==null || jpProjection==null || rpProjection!==jpProjection)return {applied:false,reason:"fresh_policy_request_required",rows:[],legs:[],canNavigate:false};
            var projected:Object=GetTravelerRouteCandidateProjection();
            if(projected.applied!==true || projected.checkpointLoadSerial!==jpProjection.checkpointLoadSerial || projected.checkpointRevision!==jpProjection.checkpointRevision)
            {jpReset();return {applied:false,reason:"journey_stale",rows:[],legs:[],canNavigate:false};}
            var result:Object=jpCopy(jpResult,0);
            result.requiresFreshPolicyRequest=true;
            result.policyFreshnessVerified=false;
            result.nativeTraversalProducerAvailable=false;
            return result;
        }
