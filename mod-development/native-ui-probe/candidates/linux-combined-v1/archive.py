#!/usr/bin/env python3
"""Archive verified Linux artifacts; never contacts a device or installs files."""
import argparse,datetime,hashlib,json,shutil
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_package(root,manifest_name):
    pins=json.loads((root/manifest_name).read_text())
    for name,digest in pins.items():
        path=(root/name).resolve()
        if not path.is_relative_to(root.resolve()) or sha(path)!=digest:
            raise ValueError('Package mismatch: '+str(path))
    return sha(root/manifest_name)


def archive(map_package,menu_package,native_bundle,output,reviews):
    map_pin=verify_package(map_package,'package-sha256.json')
    menu_pin=verify_package(menu_package,'package-sha256.json')
    bundle_pin=verify_package(native_bundle,'bundle-sha256.json')
    map_native=json.loads((map_package/'native-staged-source-hashes.json').read_text())
    bundle_native=json.loads((native_bundle/'native-staged-source-hashes.json').read_text())
    if map_native!=bundle_native or len(map_native)!=64:
        raise ValueError('UI build and prepared native compiler sources differ')
    for name,digest in map_native.items():
        if sha(map_package/'source'/name)!=digest or sha(native_bundle/'source'/name)!=digest:
            raise ValueError('Native source bytes changed: '+name)
    if output.exists() or not output.resolve().is_relative_to(Path('/mnt/data/user/agent-state/the-traveler')):
        raise ValueError('New owned archive directory required')
    for review in reviews:
        if not review.is_file():raise ValueError('Missing independent review: '+str(review))
    output.mkdir(parents=True,mode=0o700)
    for key,root in [('map',map_package),('menu',menu_package),('native-compile',native_bundle)]:
        shutil.copytree(root,output/key)
    review_dir=output/'reviews';review_dir.mkdir()
    for index,path in enumerate(reviews):shutil.copy2(path,review_dir/(str(index)+'-'+path.name))
    payload=output/'payload';payload.mkdir()
    for source in [map_package/'panel_worldmap.candidate.swf',menu_package/'panel_ingamemenu.candidate.swf',menu_package/'LocalEditorStringDataBaseW3_UTF8_mod.db']:
        shutil.copy2(source,payload/source.name)
    shutil.copytree(map_package/'source',payload/'source')
    report=dict(schemaVersion=1,kind='combined_linux_reviewable_candidate',createdAtUtc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                sourcePackages=dict(map=str(map_package),menu=str(menu_package),native=str(native_bundle)),
                sourceManifestSHA256=dict(map=map_pin,menu=menu_pin,native=bundle_pin),nativeSourceCount=64,
                payloadSHA256={p.relative_to(payload).as_posix():sha(p)for p in sorted(payload.rglob('*'))if p.is_file()},
                nativeCompiled=False,nativeResourceImported=False,nativeRuntimeVerified=False,installed=False,WindowsOperationsPerformed=False,
                previousInstalledVersion='scanner+insertion61',authorization='Linux only',
                limits=['No production verified choice mappings or forced-sequence producer.',
                        'No immutable save-byte identity or before-decision save label proof.',
                        'QR exact article scope only; phone scan and native text/layout pending.',
                        'Native save/load and legacy preference migration need runtime acceptance.',
                        'No release or full68-requirement completion claimed.'])
    acceptance=dict(schemaVersion=1,kind='checklist_not_runner_commands',state='pending_windows_authorization',originalProjectWritesAllowed=False,personalSaveWritesAllowed=False,
        cases=[
            dict(id='native-build',expect='Compile all64 pinned scripts with isolated official WCC, inspect diagnostics; import/read back both exact SWFs.'),
            dict(id='migration',expect='Load owned legacy11-preference fixture, nearby default0; persist together1, cold reload exact owned saved bytes, independently compare all captured fields.'),
            dict(id='onboarding',expect='First-loaded setup and explicit Start complete once; ordinary restored save does not fabricate a new run; named styles copy preferences only.'),
            dict(id='acquisition',expect='Newly revealed active objective offers explicit review; load/restored baseline is not newly revealed; no automatic manual-order mutation.'),
            dict(id='planner-regression',expect='Map/list/details/Back/reopen work; native mission tracking unchanged; no reserved map keys stolen; unknown evidence cannot certify routes.'),
            dict(id='source-qr',expect='Revealed GUID-matched On Deaths Bed fixture shows exact article metadata and scannable QR; wrong quest has no citation; Back restores body width/scroll/controller focus.',requiresFixture='owned save where the reviewed quest is revealed'),
            dict(id='save-menu',expect='Filters preserve original native tags; no selected row means no Load/delete; screenshots clear; C/L2 cloud and stock popups retain priority; notes never count as immutable identity.'),
            dict(id='layout-input',expect='Keyboard, mouse and controller interaction; all17 language rendering including Arabic and longer strings; native contrast, clipping, QR phone scan and frame cost.'),
            dict(id='cleanup',expect='End owned diagnostics and close owned test processes; verify protected project/personal-save baseline unchanged.')])
    (output/'native-acceptance.json').write_text(json.dumps(acceptance,indent=2)+'\n')
    (output/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    manifest={p.relative_to(output).as_posix():sha(p)for p in sorted(output.rglob('*'))if p.is_file()}
    (output/'sha256-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    verify_package(output,'sha256-manifest.json')
    return dict(archive=str(output),filesVerified=len(manifest),manifestSHA256=sha(output/'sha256-manifest.json'),payloadSHA256=report['payloadSHA256'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['map','menu','native-bundle','output']:parser.add_argument('--'+name,required=True,type=Path)
    parser.add_argument('--review',action='append',type=Path,default=[])
    args=parser.parse_args();result=archive(args.map,args.menu,args.native_bundle,args.output,args.review)
    print(json.dumps({k:v for k,v in result.items()if k!='payloadSHA256'},indent=2))
