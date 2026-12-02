        // Isolated explicit request/response driver; never queries navigation on load.
        private var trdRegistered:Boolean = false;
        private var trdActive:Boolean = false;
        private var trdPending:Boolean = false;
        private var trdReceiving:Boolean = false;
        private var trdDispatching:Boolean = false;
        private var trdLastToken:int = 0;
        private var trdToken:int = 0;
        private var trdExpectedGeneration:int = 0;
        private var trdExpectedArea:String = "";
        private var trdExpectedWorld:String = "";
        private var trdRequestedAt:int = -1;
        private var trdQueued:Array;

        private function trdInit():void
        {
            trdCancel();
            trdActive = true;
            addEventListener(Event.REMOVED_FROM_STAGE, trdRemoved, false, 0, true);
            if (trdRegistered) return;
            trdRegistered = true;
            dispatchEvent(new GameEvent(GameEvent.REGISTER, "map.traveler.route.probe", [trdReceive]));
        }

        private function trdInteger(value:Object, minimum:Number, maximum:Number):Boolean
        {
            return typeof value == "number" && isFinite(value) && value >= minimum && value <= maximum && Math.floor(value) == value;
        }

        private function trdContext():Boolean
        {
            return trdActive && stage != null && trpConfigured && trdExpectedGeneration > 0 && trpGeneration == trdExpectedGeneration && trpArea == trdExpectedArea && IsLayer(LAYER_HUB) && !m_loadingState;
        }

        private function trdFresh():Boolean
        {
            var now:Number = getTimer();
            if (!trdInteger(now, 0, 2147483647) || trdRequestedAt < 0 || now < trdRequestedAt) return false;
            return now - trdRequestedAt <= 2000;
        }

        private function trdCancel(reason:String = "cancel"):void
        {
            var oldToken:int = trdPending ? trdToken : 0;
            if (trdPending || trdQueued || trpRoot) trpReceipt("clear", "reason=" + reason);
            removeEventListener(Event.ENTER_FRAME, trdFrame);
            trdPending = false;
            trdQueued = null;
            trdToken = 0;
            trdExpectedGeneration = 0;
            trdExpectedArea = "";
            trdExpectedWorld = "";
            trdRequestedAt = -1;
            ClearTravelerRouteProbe();
            // trdLastToken is retained across area/reinitialization boundaries.
            if (oldToken > 0)
                dispatchEvent(new GameEvent(GameEvent.CALL, "OnTravelerRouteProbeCancel", [oldToken]));
        }

        private function trdClose():void
        {
            trdCancel("close");
            trdActive = false;
            removeEventListener(Event.REMOVED_FROM_STAGE, trdRemoved);
        }

        private function trdRemoved(event:Event):void
        {
            if (event.target != this) return;
            trdClose();
            trpClose();
        }

        private function trdRejectAccepted(token:int, reason:String):void
        {
            trpReceipt("rejected", "reason=" + reason);
            // WS allocated this fresh context before calling into Flash.
            dispatchEvent(new GameEvent(GameEvent.CALL, "OnTravelerRouteProbeRejected", [token, reason]));
            dispatchEvent(new GameEvent(GameEvent.CALL, "OnTravelerRouteProbeCancel", [token]));
        }

        public function RequestTravelerRouteProbe(token:int, worldPath:String, dx:int, dy:int, mapSize:Number, textureSize:int, imagePath:String):void
        {
            // A reused/foreign nonce cannot displace the currently owned route.
            if (!trdInteger(token, 1, 2147483647) || token <= trdLastToken) return;
            trdLastToken = token;
            trdCancel("new_request");
            trpBeginDiagnostics(token);
            if (!trdActive) { trdRejectAccepted(token, "inactive"); return; }
            if (stage == null) { trdRejectAccepted(token, "stage_unavailable"); return; }
            if (!IsLayer(LAYER_HUB)) { trdRejectAccepted(token, "wrong_layer"); return; }
            if (m_loadingState) { trdRejectAccepted(token, "loading"); return; }
            if (typeof worldPath != "string" || !worldPath || worldPath.length > 512)
            {
                trdRejectAccepted(token, "invalid_world");
                return;
            }
            if (!trdInteger(dx, -2, 2) || !trdInteger(dy, -2, 2) || (dx == 0 && dy == 0))
            {
                trdRejectAccepted(token, "invalid_target");
                return;
            }
            if (typeof mapSize != "number" || !isFinite(mapSize) || mapSize < 1 || mapSize > 2147483647)
            {
                trdRejectAccepted(token, "invalid_map_size");
                return;
            }
            if (!trdInteger(textureSize, 1, 2147483647))
            {
                trdRejectAccepted(token, "invalid_texture_size");
                return;
            }
            if (typeof imagePath != "string" || !imagePath || imagePath.length > 512)
            {
                trdRejectAccepted(token, "invalid_image_path");
                return;
            }
            var now:Number = getTimer();
            if (!trdInteger(now, 0, 2147483647))
            {
                trdRejectAccepted(token, "invalid_clock");
                return;
            }
            // Explicit WS settings establish a coherent projection context even
            // when the native current-area binding arrived after SetMapSettings.
            // This configures only our overlay; native map state is untouched.
            trpConfigureMap(mapSize, textureSize, imagePath);
            if (!trpConfigured)
            {
                trdRejectAccepted(token, "map_configuration_unavailable");
                return;
            }
            trdToken = token;
            trdExpectedGeneration = trpGeneration;
            trdExpectedArea = trpArea;
            trdExpectedWorld = worldPath;
            trdRequestedAt = int(now);
            trdPending = true;
            addEventListener(Event.ENTER_FRAME, trdFrame, false, 0, true);
            trpReceipt("request_dispatched", "generation=" + trdExpectedGeneration);
            trdDispatching = true;
            try
            {
                dispatchEvent(new GameEvent(GameEvent.CALL, "OnTravelerRouteProbeRequest", [token, trdExpectedGeneration, trdExpectedArea, worldPath, dx, dy]));
            }
            finally
            {
                trdDispatching = false;
            }
        }

        private function trdReceive(data:Object):void
        {
            if (trdReceiving) return;
            trpReceipt("receive_called", "pending=" + trdPending + "|data_type=" + typeof data + "|array=" + (data is Array));
            trdReceiving = true;
            try
            {
                trdReceiveChecked(data);
            }
            finally
            {
                trdReceiving = false;
            }
        }

        private function trdReceiveChecked(data:Object):void
        {
            if (!trdPending || !data || typeof data != "object" || data is Array) return;
            var token:int = trdToken;
            var generation:int = trdExpectedGeneration;
            var area:String = trdExpectedArea;
            var world:String = trdExpectedWorld;
            var responseToken:Object = data.token;
            var responseGeneration:Object = data.generation;
            if (!trdInteger(responseToken, 1, 2147483647) || !trdInteger(responseGeneration, 1, 2147483647))
            {
                trpReceipt("receive_ignored", "reason=invalid_identity_type_or_value|token_type=" + typeof responseToken + "|generation_type=" + typeof responseGeneration);
                return;
            }
            if (responseToken != token || responseGeneration != generation)
            {
                trpReceipt("receive_ignored", "reason=foreign_identity");
                return;
            }
            var image:Object = data.imagePath;
            var responseWorld:Object = data.worldPath;
            var status:Object = data.status;
            var records:Object = data.points;
            if (!trdSameSession(token, generation, area, world)) return;
            // Correctly typed foreign area/world responses are ignored entirely.
            if (typeof image == "string" && image != area) return;
            if (typeof responseWorld == "string" && responseWorld != world) return;
            trpReceipt("received_matching", "records_type=" + typeof records + "|array=" + (records is Array) + "|count=" + ((records is Array) ? records.length : -1) + "|status_type=" + typeof status);
            if (!trdContext())
            {
                trdCancel("driver_context");
                return;
            }
            if (!trdFresh())
            {
                trdCancel("freshness");
                return;
            }
            if (typeof image != "string" || typeof responseWorld != "string" || typeof status != "string" || status != "ok" || !(records is Array) || records.length < 2 || records.length > 25)
            {
                trdCancel("response_metadata_or_count");
                return;
            }
            var count:int = records.length;
            var copied:Array = [];
            for (var i:int = 0; i < count; i++)
            {
                var p:Object = records[i];
                if (!p || typeof p != "object" || p is Array)
                {
                    if (trdSameSession(token, generation, area, world)) trdCancel("response_point_record");
                    return;
                }
                var x:Object = p.x;
                var y:Object = p.y;
                var z:Object = p.z;
                var marker:Object = p.source;
                if (typeof marker != "string" || marker != "the-traveler-owned-fixture" || typeof x != "number" || typeof y != "number" || typeof z != "number" || !isFinite(x) || !isFinite(y) || !isFinite(z) || Math.abs(x) > 1000000 || Math.abs(y) > 1000000 || Math.abs(z) > 1000000)
                {
                    if (trdSameSession(token, generation, area, world)) trdCancel("response_point_values");
                    return;
                }
                copied.push({x:x, y:y, z:z, source:marker});
            }
            // A reentrant binding/request cannot commit into a newer session.
            if (!trdSameSession(token, generation, area, world)) return;
            if (!trdContext())
            {
                trdCancel("driver_context");
                return;
            }
            if (!trdFresh())
            {
                trdCancel("freshness");
                return;
            }
            trdQueued = copied;
            trpReceipt("queued", "count=" + copied.length);
        }

        private function trdSameSession(token:int, generation:int, area:String, world:String):Boolean
        {
            return trdPending && trdToken == token && trdExpectedGeneration == generation && trdExpectedArea == area && trdExpectedWorld == world;
        }

        private function trdFrame(event:Event):void
        {
            if (trdDispatching || trdReceiving) return;
            if (!trdPending)
            {
                removeEventListener(Event.ENTER_FRAME, trdFrame);
                return;
            }
            if (!trdContext())
            {
                trdCancel("driver_context");
                return;
            }
            if (!trdFresh())
            {
                trdCancel("freshness");
                return;
            }
            if (!trdQueued) return;
            var copied:Array = trdQueued;
            var area:String = trdExpectedArea;
            var generation:int = trdExpectedGeneration;
            trdQueued = null;
            trdPending = false;
            removeEventListener(Event.ENTER_FRAME, trdFrame);
            trpReceipt("frame_consumed", "count=" + copied.length + "|generation=" + generation);
            SetTravelerRouteProbe(copied, area, generation);
        }
