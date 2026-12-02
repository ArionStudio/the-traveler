        // Native journal prose scrolling. No new key or game-state action.
        private var dsStamp:Object;
        private var dsLine:int;
        private var dsSerial:int;
        private function dsField():TextField
        {
            return wpInfo!=null ? wpInfo["tfObjective"] as TextField : null;
        }
        private function dsCapture():Object
        {
            if(!wjUsable() || !wpOpen || !wpDetails || rsActive || coActive || !wpInfo || !wpInfo.visible) return null;
            var field:TextField=dsField();
            var focus:Object=cfCapture();
            if(field==null || focus==null) return null;
            var html:String=field.htmlText;
            if(html.length>262144 || !cfCurrent(focus)) return null;
            return {field:field,focus:focus,html:html};
        }
        private function dsCurrent(stamp:Object):Boolean
        {
            return stamp!=null && wjUsable() && wpOpen && wpDetails && !rsActive && !coActive && wpInfo!=null && wpInfo.visible &&
                dsField()===stamp.field && stamp.field.htmlText===stamp.html && cfCurrent(stamp.focus);
        }
        private function dsInit():void
        {
            dsLine=1;
            wpInfo.addEventListener(MouseEvent.MOUSE_WHEEL,dsWheel,false,4,true);
            wpUpHint.addEventListener(ButtonEvent.CLICK,dsUpClick,false,4,true);
            wpUpHint.addEventListener(GestureEventEx.GESTURE_TAP,dsUpClick,false,4,true);
            wpSelectHint.addEventListener(ButtonEvent.CLICK,dsDownClick,false,4,true);
            wpSelectHint.addEventListener(GestureEventEx.GESTURE_TAP,dsDownClick,false,4,true);
        }
        private function dsDraw():void
        {
            if(dsSerial>=2147483647) return;
            var serial:int=++dsSerial;
            var stamp:Object=dsCapture();
            if(dsSerial!=serial) return;
            if(stamp==null) {dsStamp=null;dsLine=1;dsHints();return;}
            var same:Boolean=dsCurrent(dsStamp);
            if(dsSerial!=serial || !dsCurrent(stamp) || dsSerial!=serial) return;
            if(!same) dsLine=1;
            dsStamp=stamp;
            var maximum:int=stamp.field.maxScrollV;
            if(!dsCurrent(stamp) || dsSerial!=serial || dsStamp!==stamp) return;
            dsLine=Math.max(1,Math.min(dsLine,maximum));
            stamp.field.scrollV=dsLine;
            dsHints();
        }
        private function dsHints():void
        {
            if(!wpUpHint || !wpSelectHint) return;
            var stamp:Object=dsStamp;
            var readable:Boolean=dsCurrent(stamp);
            var maximum:int=readable ? stamp.field.maxScrollV : 1;
            var first:int=readable ? stamp.field.scrollV : 1;
            var last:int=readable ? stamp.field.bottomScrollV : 1;
            var lines:int=readable ? stamp.field.numLines : 1;
            readable=readable && dsCurrent(stamp);
            if(dsStamp!==stamp) return;
            var overflow:Boolean=readable && maximum>1;
            wpInfo.mouseEnabled=readable;
            wpUpHint.clickable=wpUpHint.mouseEnabled=wpUpHint.mouseChildren=overflow && wpUpHint.visible;
            wpSelectHint.clickable=wpSelectHint.mouseEnabled=wpSelectHint.mouseChildren=overflow && wpSelectHint.visible;
            if(overflow && cfZone!="actions") wpSelectHint.label=wpText("scroll")+" · "+first+"–"+last+" / "+lines;
        }
        private function dsScroll(direction:int):Boolean
        {
            var stamp:Object=dsStamp;
            if(!dsCurrent(stamp) || direction==0) return false;
            var maximum:int=stamp.field.maxScrollV;
            var first:int=stamp.field.scrollV;
            if(!dsCurrent(stamp) || dsStamp!==stamp) return false;
            var target:int=Math.max(1,Math.min(maximum,first+Math.max(-12,Math.min(12,direction))));
            stamp.field.scrollV=target;
            if(!dsCurrent(stamp) || dsStamp!==stamp) return false;
            dsLine=stamp.field.scrollV;
            wpLayoutHints(true);
            return dsCurrent(stamp);
        }
        private function dsWheel(event:MouseEvent):void
        {
            if(!dsCurrent(dsStamp) || !isFinite(event.delta)) return;
            event.stopImmediatePropagation();
            dsScroll(event.delta>0 ? -Math.min(12,event.delta) : Math.min(12,-event.delta));
        }
        private function dsUpClick(event:Event):void
        {
            if(!dsCurrent(dsStamp) || !wpUpHint.clickable) return;
            event.stopImmediatePropagation();dsScroll(-1);
        }
        private function dsDownClick(event:Event):void
        {
            if(!dsCurrent(dsStamp) || !wpSelectHint.clickable) return;
            event.stopImmediatePropagation();dsScroll(1);
        }
