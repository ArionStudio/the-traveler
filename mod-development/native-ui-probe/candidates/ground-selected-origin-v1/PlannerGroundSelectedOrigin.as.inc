        // Only the actual ordered Selected Next flow may declare this role.
        // Native code independently reads saved order/progress/deferrals.
        private function gsAuthorizeNext(intent:Object,endpointToken:int,ordinal:Object):Boolean
        {
            var projection:Object=rpProjection;
            var deferred:Object=dfSnapshot;
            if(intent==null || ndFlow!==intent || !ndCurrent(intent) || intent.tab!="selected" || endpointToken<=0 ||
                projection==null || projection.mode!=="manual" || deferred==null || !dfCacheCurrent() ||
                rpLastToken!==intent.policyToken || dfResultToken!==intent.deferralToken ||
                !epInt(ordinal,0,63) || !epInt(projection.checkpointLoadSerial,1,2147483647) || !epInt(projection.checkpointRevision,0,2147483647) ||
                deferred.loadSerial!==projection.checkpointLoadSerial || deferred.checkpointRevision!==projection.checkpointRevision || !epInt(deferred.deferralRevision,0,2147483647)) return false;
            var chosen:Object=dfGuide(projection,int(intent.deferralToken));
            if(ndFlow!==intent || rpProjection!==projection || dfSnapshot!==deferred || !ndCurrent(intent) || chosen.applied!==true || chosen.destination==null ||
                chosen.destination.questId!==intent.questId || chosen.destination.id!==intent.id || chosen.destination.orderIndex!==ordinal) return false;
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerMarkSelectedGroundOrigin",[endpointToken,intent.questId,intent.id,int(ordinal),intent.policyToken,
                intent.owner,intent.generation,intent.catalogueRequest,intent.catalogueContext,int(projection.checkpointLoadSerial),int(projection.checkpointRevision),int(deferred.deferralRevision)]));
            return ndFlow===intent && rpProjection===projection && dfSnapshot===deferred && ndCurrent(intent) && dfCacheCurrent() &&
                rpLastToken===intent.policyToken && dfResultToken===intent.deferralToken;
        }
