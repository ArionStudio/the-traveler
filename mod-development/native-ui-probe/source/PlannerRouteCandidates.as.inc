        // Explicit checkpoint-policy projection only. No automatic route request,
        // map movement, additional controls or native settings write.
        private var rpAdapter:TravelerRouteCandidateAdapter = new TravelerRouteCandidateAdapter();
        private var rpPending:Object = null;
        private var rpLastToken:int = 0;
        private var rpProjection:Object = null;
        private var rpReceipts:int = 0;

        private function rpReceipt(stageName:String, reason:String):void
        {
            if(rpReceipts>=8) return;
            rpReceipts++;
            trace("TRAVELER_ROUTE_POLICY_UI|stage="+wjDiagnosticCode(stageName)+"|request="+(rpPending!=null?rpPending.token:0)+"|reason="+wjDiagnosticCode(reason)+"|rows="+(rpProjection!=null?rpProjection.rows.length:0)+"|navigation=false");
        }
        private function rpInit():void
        {
            dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.route.policy",[rpReceive]));
        }
        private function rpCancel():void
        {
            var old:Object = rpPending;
            rpPending = null;
            rpProjection = null;
            removeEventListener(Event.ENTER_FRAME,rpFrame);
            if(old!=null)
                dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerCancelRoutePolicyRequest",[old.token,old.context]));
        }
        private function rpCurrent(pending:Object):Boolean
        {
            if(rpPending!==pending || !wpOpen || !wjLive || stage==null) return false;
            var view:Object=wmAdapter.getView();
            var now:int=getTimer();
            return now>=pending.started && now-pending.started<=2000 && view.owner===pending.owner && view.bindingGeneration===pending.generation && view.bindingEpoch===pending.bindingEpoch &&
                view.known.fresh===true && view.known.requestId===pending.catalogueRequestId && view.known.context===pending.catalogueContext &&
                (!pending.selectionOnly || (view.selectedFresh===true && view.runtimeEpoch===pending.runtimeEpoch && view.revision===pending.revision));
        }
        public function RequestTravelerRouteCandidatePolicy(token:Object,selectionOnly:Object):Boolean
        {
            if(typeof token!="number" || !isFinite(Number(token)) || token<=rpLastToken || token>2147483647 || Math.floor(Number(token))!=Number(token) || typeof selectionOnly!="boolean") return false;
            rpLastToken=int(token);
            rpCancel();
            if(rpLastToken!==int(token) || rpPending!=null) return false;
            rpReceipts=0;
            if(!wpOpen || !wjLive || stage==null) return false;
            var view:Object=wmAdapter.getView();
            if(view.known.fresh!==true || view.owner!==wjOwner || view.bindingGeneration!==wjGeneration || (selectionOnly && view.selectedFresh!==true)) return false;
            var started:int=getTimer();
            if(started<0 || rpLastToken!==int(token) || rpPending!=null || !wpOpen || !wjLive || stage==null) return false;
            rpPending={token:int(token),owner:view.owner,generation:view.bindingGeneration,bindingEpoch:view.bindingEpoch,
                catalogueRequestId:view.known.requestId,catalogueContext:view.known.context,selectionOnly:selectionOnly,
                runtimeEpoch:view.runtimeEpoch,revision:view.revision,context:view.owner+":g:"+view.bindingGeneration+":route-policy",started:started};
            addEventListener(Event.ENTER_FRAME,rpFrame,false,0,true);
            rpReceipt("request","pending");
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerBeginRoutePolicy",[int(token),selectionOnly,view.owner,view.bindingGeneration]));
            return true;
        }
        public function ConfigureTravelerRoutePolicyRequest(token:Object,selectionOnly:Object,loadSerial:Object,savedRevision:Object):Boolean
        {
            var pending:Object=rpPending;
            if(pending==null || token!==pending.token || selectionOnly!==pending.selectionOnly || !rpCurrent(pending) || pending.hasOwnProperty("checkpointLoadSerial")) return false;
            if(typeof loadSerial!="number" || !isFinite(Number(loadSerial)) || loadSerial<1 || loadSerial>2147483647 || Math.floor(Number(loadSerial))!=Number(loadSerial) ||
                typeof savedRevision!="number" || !isFinite(Number(savedRevision)) || savedRevision<0 || savedRevision>2147483647 || Math.floor(Number(savedRevision))!=Number(savedRevision)) return false;
            pending.checkpointLoadSerial=int(loadSerial);
            pending.checkpointRevision=int(savedRevision);
            pending.requestQueued=true;
            rpReceipt("queued","checkpoint_configured");
            return true;
        }
        private function rpFrame(event:Event):void
        {
            var pending:Object=rpPending;
            if(pending==null) return;
            var now:int=getTimer();
            if(!rpCurrent(pending) || now<pending.started || now-pending.started>2000)
            { rpReceipt("cancelled","stale_or_timeout");if(rpPending===pending)rpCancel();return; }
            if(pending.requestQueued===true && pending.requestDispatched!==true)
            {
                // Leave the native Configure callback stack before calling WS again.
                // Consume the queue before dispatch so reentry cannot replay it.
                pending.requestQueued=false;
                pending.requestDispatched=true;
                rpReceipt("dispatch","checkpoint_configured");
                if(!rpCurrent(pending)) {if(rpPending===pending)rpCancel();return;}
                dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerRequestRoutePolicy",[pending.token,pending.context,pending.owner,pending.generation,pending.checkpointLoadSerial,pending.checkpointRevision]));
            }
        }
        private function rpReceive(data:Object):void
        {
            var pending:Object=rpPending;
            if(pending==null || pending.requestDispatched!==true || data==null || typeof data!="object" || data is Array || data.requestId!==pending.token || data.context!==pending.context || data.owner!==pending.owner || data.bindingGeneration!==pending.generation) return;
            rpReceipt("received","matching");
            if(!rpCurrent(pending)) {if(rpPending===pending)rpCancel();return;}
            if(!pending.hasOwnProperty("checkpointLoadSerial") || data.checkpointLoadSerial!==pending.checkpointLoadSerial || data.checkpointRevision!==pending.checkpointRevision || data.schemaVersion!==1 || typeof data.success!="boolean" || typeof data.reason!="string" || data.reason.length>128 ||
                typeof data.checkpointLoadSerial!="number" || !isFinite(Number(data.checkpointLoadSerial)) || data.checkpointLoadSerial<1 || data.checkpointLoadSerial>2147483647 || Math.floor(Number(data.checkpointLoadSerial))!=Number(data.checkpointLoadSerial) ||
                typeof data.checkpointRevision!="number" || !isFinite(Number(data.checkpointRevision)) || data.checkpointRevision<0 || data.checkpointRevision>2147483647 || Math.floor(Number(data.checkpointRevision))!=Number(data.checkpointRevision) ||
                data.success!==true || data.reason!=="")
            {rpReceipt("rejected","invalid_or_failed_policy");if(rpPending===pending)rpCancel();return;}
            var loadSerial:int=int(data.checkpointLoadSerial);
            var savedRevision:int=int(data.checkpointRevision);
            var settings:Object={respectLevels:data.respectLevels,levelMargin:data.levelMargin,includeRevealedLocations:data.includeRevealedLocations,informationScope:data.informationScope,geraltLevel:data.geraltLevel};
            var projection:Object=rpAdapter.project(wmAdapter,settings,[],pending.selectionOnly);
            if(!rpCurrent(pending)) {if(rpPending===pending)rpCancel();return;}
            if(projection.applied!==true) {rpReceipt("rejected",projection.reason);if(rpPending===pending)rpCancel();return;}
            projection.checkpointLoadSerial=loadSerial;
            projection.checkpointRevision=savedRevision;
            rpProjection=projection;
            rpReceipt("projected","candidate_policy_only");
            rpPending=null;
            removeEventListener(Event.ENTER_FRAME,rpFrame);
        }
        public function GetTravelerRouteCandidateProjection():Object
        {
            if(rpProjection==null) return {applied:false,reason:"explicit_policy_request_required",rows:[],canNavigate:false};
            var view:Object=wmAdapter.getView();
            if(!wpOpen || !wjLive || stage==null || view.known.fresh!==true || view.owner!==rpProjection.owner || view.bindingGeneration!==rpProjection.bindingGeneration || view.known.requestId!==rpProjection.catalogueRequestId || view.known.context!==rpProjection.catalogueContext ||
                (rpProjection.mode=="manual" && (view.selectedFresh!==true || view.runtimeEpoch!==rpProjection.runtimeEpoch || view.revision!==rpProjection.revision)))
            {rpProjection=null;return {applied:false,reason:"projection_stale",rows:[],canNavigate:false};}
            // Never expose owned cached objects to external callers.
            var rows:Array=[];
            for(var i:int=0;i<rpProjection.rows.length;i++)
            {
                var copy:Object={};
                for(var key:String in rpProjection.rows[i]) copy[key]=rpProjection.rows[i][key];
                rows.push(copy);
            }
            return {applied:true,rows:rows,nextCandidate:rpProjection.nextCandidate,mode:rpProjection.mode,checkpointLoadSerial:rpProjection.checkpointLoadSerial,checkpointRevision:rpProjection.checkpointRevision,canNavigate:false,optimized:false,fullCatalogue:false,policyFreshnessVerified:false,requiresFreshPolicyRequest:true};
        }
