        // Separate planner display channel; stock paths, breadcrumbs and pins
        // retain their original collections, visibility and tracked quest.
        private var tmmModel:TravelerMinimapRoute;
        private var tmmRoot:Sprite;
        private var tmmGeneration:int=0;
        private var tmmRegistered:Boolean=false;
        private var tmmReceivingEnabled:Boolean=false;
        private var tmmPreferencesReady:Boolean=false;
        private var tmmPreferenceToken:int=0;
        private var tmmGuidanceEnabled:Boolean=false;
        private var tmmNativeDirection:Boolean=false;
        private var tmmLookahead:int=5;
        private var tmmQuestArrow:MovieClip;

        private function tmmConfigure():void
        {
            tmmClearAll();
            if(tmmGeneration==2147483647) return;
            tmmGeneration++;
            if(tmmModel==null) tmmModel=new TravelerMinimapRoute();
            tmmModel.configure(tmmGeneration,m_worldName);
            if(!tmmRegistered)
            {
                tmmRegistered=true;
                registerDataBinding("hud.minimap.traveler.route",tmmReceive);
                registerDataBinding("hud.minimap.traveler.preferences",tmmReceivePreferences);
                addEventListener(Event.REMOVED_FROM_STAGE,tmmRemoved,false,0,true);
            }
            tmmReceivingEnabled=true;
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnTravelerMinimapConfigured",[tmmGeneration,m_worldName]));
        }

        private function tmmClear():void
        {
            if(tmmModel!=null) tmmModel.clear();
            if(tmmRoot!=null && tmmRoot.parent!=null) tmmRoot.parent.removeChild(tmmRoot);
            tmmRoot=null;
            tmmClearArrow();
        }

        private function tmmClearArrow():void
        {
            if(tmmQuestArrow!=null && tmmQuestArrow.parent!=null) tmmQuestArrow.parent.removeChild(tmmQuestArrow);
            tmmQuestArrow=null;
        }

        private function tmmClearAll():void
        {
            removeEventListener(Event.ENTER_FRAME,tmmFrame);
            tmmClear();tmmPreferencesReady=false;tmmPreferenceToken=0;
        }

        private function tmmRemoved(event:Event):void
        { if(event.target==this) tmmClearAll(); }

        private function tmmReceivePreferences(data:Object):void
        {
            if(!tmmReceivingEnabled || stage==null || data==null || data is Array || typeof data!="object") return;
            var token:Object=data.token;var gen:Object=data.generation;var world:Object=data.worldName;
            if(typeof token!="number" || !isFinite(token) || token<1 || token>2147483647 || Math.floor(token)!=token || gen!==tmmGeneration || world!==m_worldName || token<=tmmPreferenceToken) return;
            var guidance:Object=data.guidanceEnabled;var direction:Object=data.nativeQuestDirection;var count:Object=data.lookahead;
            var valid:Boolean=data.schemaVersion===1 && typeof guidance=="boolean" && typeof direction=="boolean" && typeof count=="number" && isFinite(count) && Math.floor(count)==count && count>=1 && count<=20;
            if(gen!==tmmGeneration || world!==m_worldName || token<=tmmPreferenceToken) return;
            tmmPreferenceToken=int(token);tmmPreferencesReady=valid;
            tmmGuidanceEnabled=valid && guidance===true;tmmNativeDirection=valid && direction===true;
            if(valid) tmmLookahead=int(count);
            if(!tmmGuidanceEnabled && tmmModel!=null) tmmModel.clear();
            if(!tmmNativeDirection) tmmClearArrow();
            addEventListener(Event.ENTER_FRAME,tmmFrame,false,0,true);
        }

        private function tmmReceive(data:Object):void
        {
            if(!tmmReceivingEnabled || tmmModel==null || stage==null) return;
            if(!tmmModel.accept(data))
            {
                if(tmmModel.window().length==0) tmmClear();
                return;
            }
            // No render or native call from the binding callback stack.
            addEventListener(Event.ENTER_FRAME,tmmFrame,false,0,true);
        }

        private function tmmFrame(event:Event):void
        {
            // A XY projection cannot establish interior/floor connectivity.
            // Discard rather than redisplay old geometry on exterior return.
            if(stage==null || m_isInterior || m_isDebug || !mcCommonMap || !mcCommonMap.mcCommonMapContainer || mcCommonMap.mask!=mcCommonMapMask || !isFinite(m_playerWorldPosZ)) {tmmClear();return;}
            if(!tmmPreferencesReady) {tmmClear();return;}
            tmmDrawNativeDirection();
            var rows:Array=tmmGuidanceEnabled?tmmModel.window(tmmLookahead):[];
            if(rows.length==0)
            {
                if(tmmRoot!=null && tmmRoot.parent!=null) tmmRoot.parent.removeChild(tmmRoot);
                tmmRoot=null;return;
            }
            if(tmmRoot==null)
            {
                tmmRoot=new Sprite();tmmRoot.name="theTravelerMinimapRoute";
                tmmRoot.mouseEnabled=tmmRoot.mouseChildren=false;
                // Inherit the existing native mask/rotation/zoom. Insert beneath
                // pin layers; preserve every native sibling's relative order.
                mcCommonMap.addChildAt(tmmRoot,0);
            }
            if(tmmRoot.parent!=mcCommonMap) {tmmClear();return;}
            var viewport:Rectangle=mcCommonMapMask.getBounds(this);
            if(!isFinite(viewport.x)||!isFinite(viewport.y)||!isFinite(viewport.width)||!isFinite(viewport.height)||viewport.width<=0||viewport.height<=0) {tmmClear();return;}
            var rx:Number=viewport.width/2;var ry:Number=viewport.height/2;
            var cx:Number=viewport.x+rx;var cy:Number=viewport.y+ry;
            var graphicsScale:Number=mcCommonMap.GetMapPinScale();
            if(!isFinite(graphicsScale)||graphicsScale<=0) {tmmClear();return;}
            tmmRoot.graphics.clear();tmmRoot.graphics.lineStyle(3*graphicsScale,0xE8B858,0.9);
            for(var i:int=0;i<rows.length;i++)
            {
                var points:Array=rows[i].points;
                for(var j:int=1;j<points.length;j++)
                {
                    var a:Object=points[j-1];var b:Object=points[j];
                    // Display safety band only, not a verified floor identifier.
                    if(Math.abs(a.z-m_playerWorldPosZ)>HEIGHT_THRESHOLD || Math.abs(b.z-m_playerWorldPosZ)>HEIGHT_THRESHOLD) continue;
                    var ag:Point=mcCommonMap.mcCommonMapContainer.localToGlobal(new Point(WorldToMapX(a.x),WorldToMapY(a.y)));
                    var bg:Point=mcCommonMap.mcCommonMapContainer.localToGlobal(new Point(WorldToMapX(b.x),WorldToMapY(b.y)));
                    var av:Point=globalToLocal(ag);var bv:Point=globalToLocal(bg);
                    var clipped:Array=tmmModel.clip((av.x-cx)/rx,(av.y-cy)/ry,(bv.x-cx)/rx,(bv.y-cy)/ry,0,0,1);
                    if(clipped.length!=2) continue;
                    var start:Point=tmmRoot.globalToLocal(localToGlobal(new Point(cx+clipped[0].x*rx,cy+clipped[0].y*ry)));
                    var end:Point=tmmRoot.globalToLocal(localToGlobal(new Point(cx+clipped[1].x*rx,cy+clipped[1].y*ry)));
                    if(!isFinite(start.x)||!isFinite(start.y)||!isFinite(end.x)||!isFinite(end.y)) {tmmClear();return;}
                    tmmRoot.graphics.moveTo(start.x,start.y);tmmRoot.graphics.lineTo(end.x,end.y);
                }
            }
        }

        private function tmmDrawNativeDirection():void
        {
            if(!tmmNativeDirection || !mcPlayerMarker) {tmmClearArrow();return;}
            var pin:Object=mcCommonMap.TravelerReadHighlightedQuest();
            if(pin==null || Math.abs(pin.z-m_playerWorldPosZ)>HEIGHT_THRESHOLD) {tmmClearArrow();return;}
            var dx:Number=pin.x-m_playerWorldPosX;var dy:Number=pin.y-m_playerWorldPosY;
            var distance:Number=dx*dx+dy*dy;
            // The stock offscreen direction remains untouched. This optional
            // extra native artwork points only toward a quest inside the map.
            if(!isFinite(distance)||distance<0.01||distance>m_radiusSquared) {tmmClearArrow();return;}
            if(tmmQuestArrow==null)
            {
                var artwork:Class=getDefinitionByName("QuestDirectionCurrentMain") as Class;
                tmmQuestArrow=new artwork() as MovieClip;
                if(tmmQuestArrow==null) return;
                tmmQuestArrow.name="theTravelerNativeQuestDirection";
                tmmQuestArrow.mouseEnabled=tmmQuestArrow.mouseChildren=false;
                tmmQuestArrow.alpha=0.65;tmmQuestArrow.scaleX=tmmQuestArrow.scaleY=0.75;
                addChild(tmmQuestArrow);
            }
            var center:Point=globalToLocal(mcPlayerMarker.localToGlobal(new Point(0,0)));
            tmmQuestArrow.x=center.x;tmmQuestArrow.y=center.y;
            tmmQuestArrow.rotation=GetCameraAngle()+Math.atan2(WorldToMapY(pin.y)-WorldToMapY(m_playerWorldPosY),WorldToMapX(pin.x)-WorldToMapX(m_playerWorldPosX))*180/Math.PI;
        }
