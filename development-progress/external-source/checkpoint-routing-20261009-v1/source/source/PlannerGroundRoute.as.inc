        // One explicit accepted point-marker read starts a bounded FOOT search.
        // Native calls are queued on subsequent frames, never nested callbacks.
        private var grPending:Object=null;
        private var grCache:Object=null;
        private var grLastToken:int=0;
        private function grInit():void
        {dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.ground.route",[grReceive]));}
        private function grReset():void
        {
            var old:Object=grPending;
            grPending=grCache=null;
            removeEventListener(Event.ENTER_FRAME,grFrame);
            if(old!=null && old.begun===true)dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerCancelGroundRoute",[old.token,old.context]));
        }
        private function grCurrent(intent:Object):Boolean
        {
            if(intent==null || epCache!==intent.cache || !epCurrent(intent.cache.intent))return false;
            var now:int=getTimer();
            return grPending===intent && now>=intent.started && now-intent.started<=120000 && epCache===intent.cache;
        }
        private function grQueue():void
        {
            var cache:Object=epCache;
            grReset();
            if(cache==null || epCache!==cache || !epCurrent(cache.intent) || cache.kind!="native_markers" || cache.endpoints.length!=1 || cache.endpoints[0].kind!="point_marker")return;
            var source:Object=cache.intent;
            if(source.token<=grLastToken)return;
            grLastToken=source.token;
            var intent:Object={cache:cache,token:source.token,context:source.owner+":g:"+source.generation+":ground-route",started:getTimer(),begun:false,waiting:false,sequence:0};
            if(!epCurrent(source) || epCache!==cache || grLastToken!==source.token || grPending!=null || intent.started<0)return;
            grPending=intent;
            addEventListener(Event.ENTER_FRAME,grFrame,false,0,true);
        }
        private function grFrame(event:Event):void
        {
            var intent:Object=grPending;
            if(intent==null)return;
            if(!grCurrent(intent)){if(grPending===intent)grReset();return;}
            if(intent.waiting===true)return;
            var source:Object=intent.cache.intent;
            if(intent.begun!==true)
            {
                intent.begun=true;intent.waiting=true;
                dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerBeginGroundRoute",[intent.token,intent.context,source.questId,source.objectiveId,intent.cache.endpoints[0].pinTag,source.owner,source.generation,source.catalogueRequest,source.catalogueContext,source.loadSerial,source.savedRevision]));
                return;
            }
            if(intent.sequence>=8192){grReset();return;}
            intent.sequence++;intent.waiting=true;
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerStepGroundRoute",[intent.token,intent.context,intent.sequence]));
        }
        private function grStatusKnown(value:Object):Boolean
        { return typeof value=="string" && ["pending","complete","outside_streamed_range","no_path_within_streamed_corridor","frontier_cap","corridor_changed","invalid_position","already_near_marker","outside_local_range","outside_original_z_band","context_changed","invalid_work_or_cap","invalid_clock","frame_budget_or_context","endpoint_not_walkable","endpoint_floor_mismatch","call_cap","invalid_edge_length","no_path_within_local_corridor","invalid_parent_chain","route_point_bound","endpoint_unavailable", "endpoint_changed"].indexOf(value)>=0; }
        private function grReject(intent:Object):void
        {if(grPending===intent)grReset();}
        private function grReceive(data:Object):void
        {
            var intent:Object=grPending;
            if(intent==null || intent.waiting!==true || data==null || typeof data!="object" || data is Array || data.requestId!==intent.token || data.context!==intent.context || data.sequence!==intent.sequence)return;
            var source:Object=intent.cache.intent;
            data={schemaVersion:data.schemaVersion,requestId:data.requestId,context:data.context,sequence:data.sequence,owner:data.owner,bindingGeneration:data.bindingGeneration,catalogueRequestId:data.catalogueRequestId,catalogueContext:data.catalogueContext,checkpointLoadSerial:data.checkpointLoadSerial,checkpointRevision:data.checkpointRevision,questId:data.questId,objectiveId:data.objectiveId,pinTag:data.pinTag,worldPath:data.worldPath,scope:data.scope,status:data.status,complete:data.complete,durationKnown:data.durationKnown,globalRouteVerified:data.globalRouteVerified,canNavigate:data.canNavigate,nativeCalls:data.nativeCalls,metres:data.metres,points:data.points};
            if(!grCurrent(intent)) {if(grPending===intent)grReset();return;}
            if(data.schemaVersion!==1 || data.owner!==source.owner || data.bindingGeneration!==source.generation || data.catalogueRequestId!==source.catalogueRequest || data.catalogueContext!==source.catalogueContext ||
                data.checkpointLoadSerial!==source.loadSerial || data.checkpointRevision!==source.savedRevision || data.questId!==source.questId || data.objectiveId!==source.objectiveId || data.pinTag!==intent.cache.endpoints[0].pinTag || data.worldPath!==intent.cache.worldPath ||
                data.scope!=="verified_local_corridor" || !grStatusKnown(data.status) || typeof data.complete!="boolean" || data.complete!==(data.status=="complete") ||
                data.durationKnown!==false || data.globalRouteVerified!==false || data.canNavigate!==false || !epInt(data.nativeCalls,0,24000) || !epScalar(data.metres,0,1000000) || !(data.points is Array) || data.points.length>64 ||
                (data.complete && data.points.length<2) || (!data.complete && data.points.length!=0))
            {grReject(intent);return;}
            var count:int=data.points.length;
            var points:Array=[];
            for(var i:int=0;i<count;i++)
            {
                var incoming:Object=data.points[i];
                if(incoming==null || incoming is Array){grReject(intent);return;}
                incoming={x:incoming.x,y:incoming.y,z:incoming.z};
                if( !epScalar(incoming.x,-1000000,1000000) || !epScalar(incoming.y,-1000000,1000000) || !epScalar(incoming.z,-1000000,1000000)) {grReject(intent);return;}
                points.push({x:incoming.x,y:incoming.y,z:incoming.z});
            }
            var finalCount:int=data.points.length;
            if(finalCount!=count || !grCurrent(intent) || grPending!==intent)return;
            if(data.complete)
            {
                var marker:Object=intent.cache.endpoints[0];var last:Object=points[points.length-1];
                if(last.x!==marker.x || last.y!==marker.y || Math.abs(last.z-marker.z)>0.6 || data.metres<=0){grReject(intent);return;}
                grCache={cache:intent.cache,status:data.status,requestId:intent.token,sequence:intent.sequence,points:points,metres:data.metres,nativeCalls:data.nativeCalls};
                grPending=null;removeEventListener(Event.ENTER_FRAME,grFrame);
            }
            else if(data.status=="pending")intent.waiting=false;
            else {grCache={cache:intent.cache,status:data.status,requestId:intent.token,sequence:intent.sequence,points:[],metres:0,nativeCalls:data.nativeCalls};grPending=null;removeEventListener(Event.ENTER_FRAME,grFrame);}
            if(intent.sequence%64==0 || data.status!="pending")trace("TRAVELER_GROUND_ROUTE_UI|request="+intent.token+"|sequence="+intent.sequence+"|status="+data.status+"|points="+points.length+"|global_route=false|duration_known=false");
        }
        public function GetTravelerGroundRoute():Object
        {
            if(grCache==null || epCache!==grCache.cache || !epCurrent(grCache.cache.intent))return {applied:false,reason:"fresh_endpoint_route_required",points:[],canNavigate:false};
            var points:Array=[];
            for(var i:int=0;i<grCache.points.length;i++)points.push({x:grCache.points[i].x,y:grCache.points[i].y,z:grCache.points[i].z});
            return {applied:true,status:grCache.status,requestId:grCache.requestId,sequence:grCache.sequence,questId:grCache.cache.intent.questId,objectiveId:grCache.cache.intent.objectiveId,worldPath:grCache.cache.worldPath,
                scope:"verified_local_corridor",points:points,metres:grCache.metres,nativeCalls:grCache.nativeCalls,durationKnown:false,globalRouteVerified:false,canNavigate:false,nativeFreshnessVerified:false};
        }
