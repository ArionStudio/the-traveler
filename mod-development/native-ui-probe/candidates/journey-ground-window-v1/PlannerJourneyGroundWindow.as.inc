        // Optional read-only companion to GetTravelerJourneyPlan(). Initialize
        // once with Map listeners; reset whenever the journey/policy resets.
        private var jwModel:TravelerJourneyGroundWindow;
        private var jwPending:Object=null;
        private var jwCancellation:Object=null;
        private var jwProjection:Object=null;
        private var jwDeferrals:Object=null;
        private var jwEpoch:int=0;
        private function jwInit():void
        {
            jwModel=new TravelerJourneyGroundWindow();
            dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.journey.ground.window",[jwReceive]));
            addEventListener(Event.ENTER_FRAME,jwFrame,false,0,true);
        }
        private function jwReset():void
        {
            if(jwPending!=null)jwCancellation={requestId:jwPending.requestId,context:jwPending.context};
            jwPending=null;jwProjection=null;jwDeferrals=null;
            if(jwModel!=null)jwModel.close();
            if(jwEpoch<2147483647)jwEpoch++;
        }
        private function jwDispose():void { jwReset();removeEventListener(Event.ENTER_FRAME,jwFrame); }
        private function jwCurrent():Boolean
        {
            var p:Object=jwProjection;var d:Object=jwDeferrals;var before:int=jwEpoch;
            if(p==null || d==null || rpProjection!==p || dfSnapshot!==d || !wjUsable() || rsActive || dfPending!=null)return false;
            var projected:Object=GetTravelerRouteCandidateProjection();var deferralsCurrent:Boolean=dfCacheCurrent();
            return jwEpoch==before && jwProjection===p && jwDeferrals===d && rpProjection===p && dfSnapshot===d && wjUsable() && !rsActive && dfPending==null &&
                projected.applied===true && deferralsCurrent && p.mode==="manual" && p.checkpointLoadSerial===d.loadSerial && p.checkpointRevision===d.checkpointRevision &&
                p.owner===d.owner && p.bindingGeneration===d.generation && p.catalogueRequestId===d.catalogueRequest && p.catalogueContext===d.catalogueContext;
        }
        public function RequestTravelerJourneyGroundWindow():Boolean
        {
            if(jwModel==null || jwEpoch==2147483647)return false;
            jwReset();jwProjection=rpProjection;jwDeferrals=dfSnapshot;
            var before:int=jwEpoch;
            if(!jwCurrent() || jwEpoch!=before)return false;
            if(!jwModel.open(jwProjection,int(jwDeferrals.deferralRevision)) || !jwCurrent() || jwEpoch!=before)return false;
            var token:int=ndNonce();var now:int=getTimer();
            if(token<=0 || now<0 || !jwCurrent() || jwEpoch!=before)return false;
            var request:Object=jwModel.begin(token,now);
            if(request==null)return false;
            request.started=now;request.dispatched=false;jwPending=request;return true;
        }
        private function jwFrame(event:Event):void
        {
            var cancel:Object=jwCancellation;jwCancellation=null;
            if(cancel!=null)dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerCancelJourneyGroundWindow",[cancel.requestId,cancel.context]));
            var request:Object=jwPending;if(request==null)return;
            var now:int=getTimer();
            if(!jwCurrent() || now<request.started || now-request.started>5000) { if(jwPending===request)jwReset();return; }
            if(jwPending!==request || request.dispatched)return;
            request.dispatched=true;
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerReadJourneyGroundWindow",[request.requestId,request.context,request.owner,request.generation,
                request.catalogueRequestId,request.catalogueContext,request.loadSerial,request.checkpointRevision,request.deferralRevision]));
        }
        private function jwReceive(data:Object):void
        {
            var request:Object=jwPending;var before:int=jwEpoch;
            var p:Object=jwProjection;var d:Object=jwDeferrals;var model:TravelerJourneyGroundWindow=jwModel;
            if(request==null || !request.dispatched || !jwCurrent() || jwPending!==request || jwEpoch!=before)return;
            var accepted:Boolean=jwModel.receive(data,getTimer());
            if(jwPending!==request || jwEpoch!=before)return;
            var current:Boolean=jwCurrent();
            // The validation getter may synchronously create a newer request.
            if(jwEpoch!=before || jwPending!==request || jwProjection!==p || jwDeferrals!==d || jwModel!==model)return;
            if(!current) { jwReset();return; }
            if(accepted) { jwPending=null;wjRenderWanted=true; }
        }
        public function GetTravelerJourneyGroundWindow():Object
        {
            var before:int=jwEpoch;var request:Object=jwPending;
            var p:Object=jwProjection;var d:Object=jwDeferrals;var model:TravelerJourneyGroundWindow=jwModel;
            if(model==null || !jwCurrent() || jwEpoch!=before || jwPending!==request || jwProjection!==p || jwDeferrals!==d || jwModel!==model)
            {
                if(model!=null && jwEpoch==before && jwPending===request && jwProjection===p && jwDeferrals===d && jwModel===model)jwReset();
                return {available:false,reason:"fresh_manual_policy_and_deferrals_required",legs:[],knownDistanceMetres:null,travelSeconds:null,
                    windowOnly:true,canNavigate:false,travelTimeVerified:false,globalRouteVerified:false,optimized:false,prerequisiteCoverage:"unknown",nativeFreshnessVerified:false,requiresFreshRead:true};
            }
            return model.view(p,int(d.deferralRevision),getTimer());
        }
        public function GetTravelerJourneyWithGroundWindow():Object
        {
            var p:Object=rpProjection;
            var journey:Object=GetTravelerJourneyPlan();var window:Object=GetTravelerJourneyGroundWindow();
            if(p!==rpProjection || journey.applied!==true)return {applied:false,reason:"journey_stale",rows:[],legs:[],canNavigate:false};
            journey.groundWindow=window;return journey;
        }
