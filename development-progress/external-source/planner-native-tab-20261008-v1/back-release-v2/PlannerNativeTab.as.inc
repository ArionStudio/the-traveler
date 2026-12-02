        // PRIVATE: destination intent opens only our pane, on a later frame.
        private var ptQueryNeeded:Boolean = true;
        private var ptDisposed:Boolean = false;
        private var ptRead:int = 0;
        private var ptPendingRead:int = 0;
        private var ptSerial:int = 0;
        private var ptActive:Boolean = false;
        private var ptQueued:Boolean = false;
        private var ptOpened:Boolean = false;
        private var ptStarted:int = 0;
        private var ptReleaseSerial:int = 0;
        private function ptInit():void
        {
            dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.destination",[ptReceive]));
            addEventListener(Event.ENTER_FRAME,ptFrame,false,0,true);
        }
        private function ptReceive(value:Object):void
        {
            if(ptDisposed || value==null || value.schemaVersion!==1 || !(value.requestId is int) || !(value.intentSerial is int) || !(value.active is Boolean)) return;
            var request:int=value.requestId;
            var serial:int=value.intentSerial;
            var active:Boolean=value.active;
            if(request<0 || serial<=0 || serial<ptSerial || (request>0 && request!=ptPendingRead)) return;
            if(serial==ptSerial && active!=ptActive) return;
            if(request>0) ptPendingRead=0;
            if(serial==ptSerial) return;
            ptSerial=serial;ptActive=active;ptQueued=true;ptStarted=getTimer();
        }
        private function ptFrame(event:Event):void
        {
            if(ptDisposed) return;
            if(ptQueryNeeded)
            {
                ptQueryNeeded=false;
                if(ptRead>=2147483647) return;
                ptRead++;ptPendingRead=ptRead;
                dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerReadDestination",[ptRead]));
                return; // A synchronous publication never opens inside its query stack.
            }
            if(ptReleaseSerial>0)
            {
                var release:int=ptReleaseSerial;
                ptReleaseSerial=0;
                if(ptRead>=2147483647) return;
                ptRead++;ptPendingRead=ptRead;
                dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerReleaseDestination",[ptRead,release]));
                return;
            }
            if(!ptQueued) return;
            if(!ptActive)
            {
                ptQueued=false;
                if(ptOpened){ptOpened=false;wpClose();}
                return;
            }
            var now:int=getTimer();
            if(now<ptStarted || now-ptStarted>10000){ptQueued=false;return;}
            if(!wpReady || !IsLayer(LAYER_HUB) || m_blockNavigation || m_loadingState || m_userPinPanelShown) return;
            ptQueued=false;
            if(!wpOpen) wpShow();
            ptOpened=wpOpen;
        }
        private function ptPaneClosed():void
        {
            if(ptOpened && !ptDisposed)
            {
                ptOpened=false;
                if(ptActive) ptReleaseSerial=ptSerial;
            }
        }
        private function ptDispose():void
        {
            ptDisposed=true;ptQueued=false;ptQueryNeeded=false;ptPendingRead=0;ptOpened=false;ptReleaseSerial=0;
            removeEventListener(Event.ENTER_FRAME,ptFrame);
        }
