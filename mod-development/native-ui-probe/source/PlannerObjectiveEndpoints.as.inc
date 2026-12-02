        // Explicit selected-row endpoint read; original native marker geometry only.
        private var epPending:Object = null;
        private var epCache:Object = null;
        private var epLastToken:int = 0;
        private var epReceipts:int = 0;

        private function epReceipt(stageName:String,reason:String,count:int=0):void
        {
            if(epReceipts>=8) return;
            epReceipts++;
            trace("TRAVELER_ENDPOINT_UI|stage="+wjDiagnosticCode(stageName)+"|request="+(epPending!=null?epPending.token:epLastToken)+"|reason="+wjDiagnosticCode(reason)+"|count="+count+"|navigation=false");
        }
        private function epInit():void
        {
            dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.objective.endpoints",[epReceive]));
        }
        private function epCancel():void
        {
            var previous:Object=epPending;
            epPending=null;epCache=null;
            removeEventListener(Event.ENTER_FRAME,epFrame);
            if(previous!=null && previous.dispatched===true)
                dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerCancelObjectiveEndpoints",[previous.token,previous.owner,previous.generation]));
        }
        private function epInt(value:Object,minimum:int,maximum:int):Boolean
        {
            return typeof value=="number" && isFinite(Number(value)) && value>=minimum && value<=maximum && Math.floor(Number(value))==Number(value);
        }
        private function epScalar(value:Object,minimum:Number,maximum:Number):Boolean
        {
            return typeof value=="number" && isFinite(Number(value)) && value>=minimum && value<=maximum;
        }
        private function epCurrent(intent:Object):Boolean
        {
            if(intent==null || !wpOpen || !wjLive || stage==null || rpProjection!==intent.projection || !rpProjection || wpIndex<0 || wpIndex>=wpData.length) return false;
            var row:Object=wpData[wpIndex];
            if(row.questId!==intent.questId || row.id!==intent.objectiveId || wmTab!==intent.tab) return false;
            var current:Object=wmAdapter.getView();
            return current.owner===intent.owner && current.bindingGeneration===intent.generation && current.bindingEpoch===intent.bindingEpoch &&
                current.known.fresh===true && current.known.requestId===intent.catalogueRequest && current.known.context===intent.catalogueContext &&
                (intent.mode!="manual" || (current.selectedFresh===true && current.runtimeEpoch===intent.runtimeEpoch && current.revision===intent.revision)) &&
                wpOpen && wjLive && stage!=null && rpProjection===intent.projection;
        }
        public function RequestTravelerObjectiveEndpoints(token:Object):Boolean
        {
            if(!epInt(token,1,2147483647) || token<=epLastToken) return false;
            epLastToken=int(token);
            epReceipts=0;
            epCancel();
            if(epLastToken!==int(token) || epPending!=null) return false;
            epReceipt("request_attempt","explicit_selected_row");
            if(rpProjection==null || !wpOpen || !wjLive || stage==null || wpIndex<0 || wpIndex>=wpData.length) {epReceipt("request_rejected","fresh_policy_or_row_required");return false;}
            var projection:Object=rpProjection;
            var current:Object=wmAdapter.getView();
            var row:Object=wpData[wpIndex];
            if(!epInt(projection.checkpointLoadSerial,1,2147483647) || !epInt(projection.checkpointRevision,0,2147483647) ||
                projection.owner!==current.owner || projection.bindingGeneration!==current.bindingGeneration || projection.catalogueRequestId!==current.known.requestId || projection.catalogueContext!==current.known.context) {epReceipt("request_rejected","stale_policy");return false;}
            var matched:Boolean=false;
            for(var i:int=0;i<projection.rows.length;i++)
                if(projection.rows[i].questId===row.questId && projection.rows[i].id===row.id) matched=true;
            if(!matched) {epReceipt("request_rejected","pair_not_in_policy");return false;}
            var started:int=getTimer();
            var intent:Object={token:int(token),projection:projection,owner:current.owner,generation:current.bindingGeneration,bindingEpoch:current.bindingEpoch,
                catalogueRequest:current.known.requestId,catalogueContext:current.known.context,loadSerial:projection.checkpointLoadSerial,savedRevision:projection.checkpointRevision,
                questId:row.questId,objectiveId:row.id,mode:projection.mode,tab:wmTab,runtimeEpoch:current.runtimeEpoch,revision:current.revision,started:started,dispatched:false};
            if(started<0 || !epCurrent(intent) || epLastToken!==int(token) || epPending!=null) return false;
            epPending=intent;epReceipts=0;
            addEventListener(Event.ENTER_FRAME,epFrame,false,0,true);
            epReceipt("queued","explicit_selected_row");
            return true;
        }
        private function epFrame(event:Event):void
        {
            var intent:Object=epPending;
            if(intent==null) return;
            var now:int=getTimer();
            if(now<intent.started || now-intent.started>2000 || !epCurrent(intent))
            {if(epPending===intent){epReceipt("cancelled","stale_or_timeout");epCancel();}return;}
            if(epPending!==intent) return;
            if(intent.dispatched===true) return;
            intent.dispatched=true;
            epReceipt("dispatch","native_endpoint_read");
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerRequestObjectiveEndpoints",[intent.token,intent.questId,intent.objectiveId,intent.owner,intent.generation,intent.catalogueRequest,intent.catalogueContext,intent.loadSerial,intent.savedRevision]));
        }
        private function epReject(intent:Object,reason:String):void
        {
            if(epPending===intent){epReceipt("rejected",reason);epCancel();}
        }
        private function epReceive(data:Object):void
        {
            var intent:Object=epPending;
            if(intent==null || intent.dispatched!==true || data==null || typeof data!="object" || data is Array ||
                data.requestId!==intent.token || data.owner!==intent.owner || data.bindingGeneration!==intent.generation || data.questId!==intent.questId || data.objectiveId!==intent.objectiveId) return;
            epReceipt("received","matching");
            var now:int=getTimer();
            if(!epCurrent(intent) || now<intent.started || now-intent.started>2000) {epReject(intent,"stale_or_timeout");return;}
            if(data.schemaVersion!==1 || data.catalogueRequestId!==intent.catalogueRequest || data.catalogueContext!==intent.catalogueContext ||
                data.checkpointLoadSerial!==intent.loadSerial || data.checkpointRevision!==intent.savedRevision || typeof data.success!="boolean" ||
                typeof data.reason!="string" || data.reason.length>128 || typeof data.kind!="string" || typeof data.worldPath!="string" || data.worldPath.length>1024 ||
                data.catalogueCorrelationVerified!==false || data.groundVerified!==false || data.canNavigate!==false || !(data.endpoints is Array) || data.endpoints.length>32)
            {epReject(intent,"invalid_envelope");return;}
            if(data.success!==true || data.reason!=="") {epReject(intent,"native_read_failed");return;}
            var kind:String=data.kind;
            var path:String=data.worldPath;
            if(kind!="native_markers" && kind!="no_pin" && kind!="inactive_objective" && kind!="outside_current_world" && kind!="no_visible_native_pin")
            {epReject(intent,"invalid_kind");return;}
            var records:Array=data.endpoints;
            if((kind=="native_markers" && (records.length==0 || path.length==0)) || (kind!="native_markers" && records.length!=0))
            {epReject(intent,"invalid_geometry_kind");return;}
            var points:Array=[];
            var seen:Object={};
            for(var i:int=0;i<records.length;i++)
            {
                var record:Object=records[i];
                if(record==null || typeof record!="object" || record is Array) {epReject(intent,"invalid_marker");return;}
                var tag:Object=record.pinTag;
                var markerPath:Object=record.worldPath;
                var markerKind:Object=record.kind;
                var x:Object=record.x;var y:Object=record.y;var z:Object=record.z;
                var authored:Object=record.authoredRadius;var radius:Object=record.radius;var visible:Object=record.visibleRadius;
                var known:Object=record.known;var discovered:Object=record.discovered;
                if(typeof tag!="string" || tag.length<1 || tag.length>1024 || seen["$"+tag]===true || markerPath!==path ||
                    !epScalar(x,-1000000,1000000) || !epScalar(y,-1000000,1000000) || !epScalar(z,-1000000,1000000) ||
                    !epScalar(authored,0,100000) || !epScalar(radius,0,100000) || !epScalar(visible,0,100000) ||
                    typeof known!="boolean" || typeof discovered!="boolean" || (!known && !discovered) ||
                    markerKind!==((authored>0 || radius>0 || visible>0)?"search_area":"point_marker"))
                {epReject(intent,"invalid_marker");return;}
                seen["$"+tag]=true;
                points.push({pinTag:tag,worldPath:path,kind:markerKind,x:x,y:y,z:z,authoredRadius:authored,radius:radius,visibleRadius:visible,known:known,discovered:discovered});
            }
            now=getTimer();
            if(!epCurrent(intent) || epPending!==intent || now<intent.started || now-intent.started>2000) {epReject(intent,"superseded_read");return;}
            epCache={intent:intent,kind:kind,worldPath:path,endpoints:points};
            epReceipt("accepted","native_marker_snapshot",points.length);
            epPending=null;removeEventListener(Event.ENTER_FRAME,epFrame);
        }
        public function GetTravelerObjectiveEndpoints():Object
        {
            if(epCache==null || !epCurrent(epCache.intent)) {epCache=null;return {applied:false,reason:"fresh_endpoint_request_required",endpoints:[],canNavigate:false};}
            var copied:Array=[];
            for(var i:int=0;i<epCache.endpoints.length;i++)
            {
                var point:Object={};
                for(var key:String in epCache.endpoints[i]) point[key]=epCache.endpoints[i][key];
                copied.push(point);
            }
            return {applied:true,questId:epCache.intent.questId,objectiveId:epCache.intent.objectiveId,kind:epCache.kind,worldPath:epCache.worldPath,
                endpoints:copied,acceptedCatalogueCorrelated:true,checkpointLoadSerial:epCache.intent.loadSerial,checkpointRevision:epCache.intent.savedRevision,
                nativeFreshnessVerified:false,requiresFreshEndpointRequest:true,canNavigate:false,groundVerified:false};
        }
        private function epDecorateProjection(projection:Object):Object
        {
            // The policy getter already supplies owned-row copies. Only attach the
            // separately accepted location snapshot to its exact qualified pair.
            var location:Object=GetTravelerObjectiveEndpoints();
            if(projection.applied!==true || location.applied!==true || projection.checkpointLoadSerial!==location.checkpointLoadSerial || projection.checkpointRevision!==location.checkpointRevision) return projection;
            for(var i:int=0;i<projection.rows.length;i++)
            {
                var row:Object=projection.rows[i];
                if(row.questId!==location.questId || row.id!==location.objectiveId) continue;
                row.nativeEndpointKind=location.kind;
                row.nativeEndpointWorldPath=location.worldPath;
                row.nativeEndpoints=location.endpoints;
                row.locationVerified=location.kind=="native_markers" && location.endpoints.length>0;
                row.endpointFreshnessVerified=false;
                row.requiresFreshEndpointRequest=true;
            }
            return projection;
        }
