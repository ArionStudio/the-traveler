        // Read-only view of the actual native highlighted quest pin. Returning a
        // copy avoids exposing the pin, pool, arrows or tracking state to callers.
        public function TravelerReadHighlightedQuest():Object
        {
            var pin:MapPin=_highlightedMapPin;
            if(pin==null || _mapPins[pin.id]!==pin || !pin.highlighted || !pin.isQuestPin) return null;
            var x:Number=pin.posX;var y:Number=pin.posY;var z:Number=pin.posZ;
            if(!isFinite(x)||!isFinite(y)||!isFinite(z)||Math.abs(x)>1000000||Math.abs(y)>1000000||Math.abs(z)>1000000) return null;
            if(_highlightedMapPin!==pin || _mapPins[pin.id]!==pin || !pin.highlighted || !pin.isQuestPin) return null;
            return {x:x,y:y,z:z};
        }
