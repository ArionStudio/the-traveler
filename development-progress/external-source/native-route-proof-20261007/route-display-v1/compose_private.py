from pathlib import Path
import hashlib,json
root=Path('/home/user/projects/private/the-traveler')
work=Path(__file__).resolve().parent
base=root/'source/ui/MapMenu.as'
fragment=root/'mod-development/native-ui-probe/source/PlannerRouteDisplayProbe.as.inc'
s=base.read_text()
marker='\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;'
assert s.count(marker)==1
s=s.replace(marker,fragment.read_text()+'\n'+marker,1)
seams=[
('mcHubMap.SetMapSettings( mapSize, tileCount, textureSize, minLod, maxLod, imagePath, mcVisibleArea, previewAvailable, previewMode );','mcHubMap.SetMapSettings( mapSize, tileCount, textureSize, minLod, maxLod, imagePath, mcVisibleArea, previewAvailable, previewMode );\n            trpConfigureMap(mapSize,textureSize,imagePath);'),
('mcHubMap.ReinitializeMap();','trpInvalidateMap();\n            mcHubMap.ReinitializeMap();'),
('mcHubMap.setCurrentAreaId( areaId );','trpInvalidateMap();\n            mcHubMap.setCurrentAreaId( areaId );'),
("dispatchEvent( new GameEvent( GameEvent.CALL, 'OnCloseMenu' ) );","trpClose();\n            dispatchEvent( new GameEvent( GameEvent.CALL, 'OnCloseMenu' ) );")]
for before,after in seams:
 assert s.count(before)==1,before
 s=s.replace(before,after,1)
(work/'MapMenu.as').write_text(s)
(work/'compose-manifest.json').write_text(json.dumps({'baselineSha256':hashlib.sha256(base.read_bytes()).hexdigest(),'fragmentSha256':hashlib.sha256(fragment.read_bytes()).hexdigest(),'candidateSha256':hashlib.sha256((work/'MapMenu.as').read_bytes()).hexdigest(),'seams':len(seams),'liveFilesChanged':False,'nativeRuntimeVerified':False},indent=2)+'\n')
print('Private isolated candidate composed. Live files unchanged.')
