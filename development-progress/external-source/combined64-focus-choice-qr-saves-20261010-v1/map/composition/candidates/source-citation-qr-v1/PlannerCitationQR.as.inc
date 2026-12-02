        private var qrClip:Sprite;
        private function qrHide():void
        {if(qrClip!=null)qrClip.visible=false;}
        private function qrCurrent():Boolean
        {
            var view:Object=scView;var serial:int=scSerial;
            if(view==null || !scAvailable() || view!==scView || serial!==scSerial || view.sources!==scSources || view.stamp!==scStamp || view.sources.length!==1)return false;
            var row:Object=view.sources[0];
            return row.claimId=="lena-boundary" && row.canonicalHttps=="https://witcher.fandom.com/wiki/On_Death%27s_Bed" && row.sourceKind=="community-wiki" && row.verificationState=="source-conflict";
        }
        private function qrDraw():void
        {
            var view:Object=scView;var serial:int=scSerial;
            qrHide();
            if(!wpInfo || !wpInfo.visible || !qrCurrent())return;
            if(qrClip==null)
            {
                qrClip=new Sprite();qrClip.mouseEnabled=false;qrClip.mouseChildren=false;
                var rows:Array=[/*QR_ROWS*/];
                qrClip.graphics.beginFill(0xFFFFFF,1);qrClip.graphics.drawRect(0,0,123,123);qrClip.graphics.endFill();
                qrClip.graphics.beginFill(0x000000,1);
                for(var y:int=0;y<41;y++)for(var x:int=0;x<41;x++)if(rows[y].charAt(x)=="1")qrClip.graphics.drawRect(x*3,y*3,3,3);
                qrClip.graphics.endFill();wpInfo.addChild(qrClip);
            }
            var background:MovieClip=wpInfo["mcBackground"] as MovieClip;
            var current:Boolean=qrCurrent();
            if(view!==scView || serial!==scSerial)return;
            qrClip.x=background.x-139;qrClip.y=5;qrClip.visible=current;
        }
