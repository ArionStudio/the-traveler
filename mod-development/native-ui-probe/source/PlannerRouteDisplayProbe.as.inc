        // Isolated display-only probe. No fixture is loaded automatically.
        // Insert into a PRIVATE MapMenu candidate, never the deployed resource.
        private var trpRoot:Sprite;
        private var trpLine:Sprite;
        private var trpMask:Sprite;
        private var trpPoints:Array;
        private var trpMapSize:Number = 0;
        private var trpTextureSize:Number = 0;
        private var trpArea:String = "";
        private var trpGeneration:int = 0;
        private var trpConfigured:Boolean = false;
        private var trpGeometry:String = "";

        private var trpDiagnosticToken:int = 0;
        private var trpDiagnosticCount:int = 0;
        private var trpDiagnosticStatus:String = "idle";
        private var trpReportedRender:Boolean = false;
        private var trpReportedIntersection:int = -1;

        private function trpBeginDiagnostics(token:int):void
        {
            trpDiagnosticToken = token;
            trpDiagnosticCount = 0;
            trpDiagnosticStatus = "request_started";
            trpReportedRender = false;
            trpReportedIntersection = -1;
        }

        private function trpReceipt(stageName:String, details:String):void
        {
            if (trpDiagnosticToken <= 0) return;
            trpDiagnosticStatus = "TRAVELER_ROUTE_UI|token=" + trpDiagnosticToken + "|stage=" + stageName + "|" + details;
            // At most 16 trace lines per explicit request, including pan changes.
            // Never serialize the full route or native objects.
            if (trpDiagnosticCount >= 16) return;
            trpDiagnosticCount += 1;
            trace(trpDiagnosticStatus);
        }

        public function GetTravelerRouteProbeStatus():String
        {
            return trpDiagnosticStatus;
        }

        private function trpFail(reason:String):void
        {
            trpReceipt("clear", "reason=" + reason);
            ClearTravelerRouteProbe();
        }

        // Hook after the stock SetMapSettings call. Its imagePath is the token.
        private function trpConfigureMap(mapSize:Number, textureSize:int, imagePath:String):void
        {
            trpInvalidateMap();
            if (trpGeneration == 2147483647) return;
            trpGeneration += 1;
            // HubMap stores mapSize in an int; use the same conversion.
            if (!isFinite(mapSize) || mapSize < 1 || mapSize > 2147483647 || textureSize <= 0 || !imagePath) return;
            trpMapSize = int(mapSize);
            trpTextureSize = textureSize;
            trpArea = imagePath;
            trpConfigured = true;
        }

        public function GetTravelerRouteProbeGeneration():int
        {
            if (!trpConfigured) return 0;
            return trpGeneration;
        }

        public function SetTravelerRouteProbe(points:Array, expectedArea:String, generation:int):void
        {
            // Rejected replacement data cannot leave a previous route visible.
            ClearTravelerRouteProbe();
            if (!trpConfigured || generation <= 0 || generation != trpGeneration || expectedArea != trpArea) { trpFail("display_identity"); return; }
            if (!points || points.length < 2 || points.length > 64 || !IsLayer(LAYER_HUB) || m_loadingState) { trpFail("display_context_or_count"); return; }
            var copied:Array = [];
            for (var i:int = 0; i < points.length; i++)
            {
                var p:Object = points[i];
                if (!p || typeof p != "object" || p is Array || p.source != "the-traveler-owned-fixture") { trpFail("display_point_record"); return; }
                if (typeof p.x != "number" || typeof p.y != "number" || typeof p.z != "number") { trpFail("display_point_type"); return; }
                if (!isFinite(p.x) || !isFinite(p.y) || !isFinite(p.z)) { trpFail("display_point_nonfinite"); return; }
                // Same safety envelope as the owned world-coordinate WS probe.
                if (Math.abs(p.x) > 1000000 || Math.abs(p.y) > 1000000 || Math.abs(p.z) > 1000000) { trpFail("display_point_envelope"); return; }
                copied.push({x:p.x, y:p.y, z:p.z, source:p.source});
            }
            // Public stock instance names establish the insertion seam. Fail if
            // this candidate's timeline does not have that exact hierarchy.
            if (!mcHubMap || !mcHubMap.mcHubMapPinContainer || mcHubMap.mcHubMapPinContainer.parent != mcHubMap) { trpFail("display_pin_parent"); return; }
            if (!mcHubMap.mcHubMapZoomContainer || !mcHubMap.mcHubMapZoomContainer.mcHubMapContainer || !mcVisibleArea) { trpFail("display_container_missing"); return; }
            trpRoot = new Sprite();
            trpRoot.name = "theTravelerOwnedRouteProbe";
            trpRoot.mouseEnabled = false;
            trpRoot.mouseChildren = false;
            trpLine = new Sprite();
            trpLine.mouseEnabled = false;
            trpLine.mouseChildren = false;
            trpMask = new Sprite();
            trpMask.mouseEnabled = false;
            trpMask.mouseChildren = false;
            trpRoot.addChild(trpLine);
            trpRoot.addChild(trpMask);
            trpLine.mask = trpMask;
            // Diagnostic occlusion isolation: raise only our overlay above the
            // native pins/crosshair. Native siblings retain their relative order.
            mcHubMap.addChild(trpRoot);
            trpPoints = copied;
            var crosshairIndex:int = -1;
            if (mcHubMap.mcHubMapCrosshair && mcHubMap.mcHubMapCrosshair.parent == mcHubMap)
                crosshairIndex = mcHubMap.getChildIndex(mcHubMap.mcHubMapCrosshair);
            trpReceipt("display_attached", "count=" + copied.length + "|root_index=" + mcHubMap.getChildIndex(trpRoot) + "|pin_index=" + mcHubMap.getChildIndex(mcHubMap.mcHubMapPinContainer) + "|crosshair_index=" + crosshairIndex + "|placement=above-native-markers");
            trpRender();
            if (trpRoot) addEventListener(Event.ENTER_FRAME, trpFrame, false, 0, true);
        }

        public function ClearTravelerRouteProbe():void
        {
            removeEventListener(Event.ENTER_FRAME, trpFrame);
            if (trpLine) trpLine.mask = null;
            if (trpRoot && trpRoot.parent) trpRoot.parent.removeChild(trpRoot);
            trpRoot = null;
            trpLine = null;
            trpMask = null;
            trpPoints = null;
            trpGeometry = "";
        }

        // Hook current-area changes/reinitialization BEFORE the native call.
        // Stock SetMapSettings or an explicit WS request can establish new settings.
        private function trpInvalidateMap():void
        {
            ClearTravelerRouteProbe();
            trpConfigured = false;
            trpArea = "";
            trpMapSize = 0;
            trpTextureSize = 0;
        }

        // Hook before native close dispatch; no native listeners are removed.
        private function trpClose():void
        {
            trpInvalidateMap();
        }

        private function trpFrame(event:Event):void
        {
            if (!IsLayer(LAYER_HUB) || m_loadingState || !trpConfigured)
            {
                trpFail("render_context");
                return;
            }
            trpRender();
        }

        private function trpRender():void
        {
            if (!trpRoot || !trpPoints || !mcHubMap || trpRoot.parent != mcHubMap || !mcHubMap.mcHubMapZoomContainer || !mcHubMap.mcHubMapZoomContainer.mcHubMapContainer || !mcVisibleArea)
            {
                trpFail("render_hierarchy");
                return;
            }
            var container:Object = mcHubMap.mcHubMapZoomContainer.mcHubMapContainer;
            var bounds:Rectangle = mcVisibleArea.getBounds(trpRoot);
            if (!isFinite(bounds.x) || !isFinite(bounds.y) || !isFinite(bounds.width) || !isFinite(bounds.height) || bounds.width <= 0 || bounds.height <= 0)
            {
                trpFail("render_viewport");
                return;
            }
            var signature:String = bounds.x + "," + bounds.y + "," + bounds.width + "," + bounds.height;
            var projected:Array = [];
            var minX:Number = Number.POSITIVE_INFINITY;
            var minY:Number = Number.POSITIVE_INFINITY;
            var maxX:Number = Number.NEGATIVE_INFINITY;
            var maxY:Number = Number.NEGATIVE_INFINITY;
            // Same conversion as HubMap.WorldXToMapX/WorldYToMapY. The real
            // container transform accounts for pan, zoom and parent transforms.
            var worldToMap:Number = 2 * trpTextureSize / trpMapSize;
            for (var i:int = 0; i < trpPoints.length; i++)
            {
                var world:Object = trpPoints[i];
                var global:Point = container.localToGlobal(new Point(world.x * worldToMap, -world.y * worldToMap));
                var local:Point = trpRoot.globalToLocal(global);
                if (!isFinite(local.x) || !isFinite(local.y))
                {
                    trpFail("render_projection_nonfinite");
                    return;
                }
                minX = Math.min(minX, local.x);
                minY = Math.min(minY, local.y);
                maxX = Math.max(maxX, local.x);
                maxY = Math.max(maxY, local.y);
                projected.push(local);
                signature += ";" + local.x + "," + local.y;
            }
            if (signature == trpGeometry) return;
            trpGeometry = signature;
            trpMask.graphics.clear();
            trpMask.graphics.beginFill(0xFFFFFF, 1);
            trpMask.graphics.drawRect(bounds.x, bounds.y, bounds.width, bounds.height);
            trpMask.graphics.endFill();
            trpLine.graphics.clear();
            trpLine.graphics.lineStyle(3, 0xE8B858, 0.9);
            trpLine.graphics.moveTo(projected[0].x, projected[0].y);
            for (i = 1; i < projected.length; i++)
                trpLine.graphics.lineTo(projected[i].x, projected[i].y);
            // Small source-coordinate endpoints keep the short local probe visible.
            trpLine.graphics.beginFill(0xE8B858, 0.95);
            trpLine.graphics.drawCircle(projected[0].x, projected[0].y, 3.5);
            trpLine.graphics.drawCircle(projected[projected.length - 1].x, projected[projected.length - 1].y, 3.5);
            trpLine.graphics.endFill();
            var intersection:int = (maxX + 3.5 >= bounds.x && minX - 3.5 <= bounds.x + bounds.width && maxY + 3.5 >= bounds.y && minY - 3.5 <= bounds.y + bounds.height) ? 1 : 0;
            if (!trpReportedRender || intersection != trpReportedIntersection)
            {
                trpReportedRender = true;
                trpReportedIntersection = intersection;
                trpReceipt("draw_commands_issued", "count=" + projected.length + "|projected_bounds=" + minX + "," + minY + "," + maxX + "," + maxY + "|viewport=" + bounds.x + "," + bounds.y + "," + bounds.width + "," + bounds.height + "|viewport_aabb_intersection=" + intersection + "|root_visible=" + trpRoot.visible + "|root_alpha=" + trpRoot.alpha + "|hub_visible=" + mcHubMap.visible + "|hub_alpha=" + mcHubMap.alpha + "|line_visible=" + trpLine.visible + "|line_alpha=" + trpLine.alpha + "|owned_mask=" + (trpLine.mask == trpMask));
            }
        }
