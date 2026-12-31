[app]

title = Aura VR
package.name = auravr
package.domain = com.carter
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,xml
source.exclude_dirs = tests,.github,.git,__pycache__
version = 1.0.0
requirements = python3,kivy==2.3.1,pyjnius
orientation = landscape
fullscreen = 0
icon.filename = %(source.dir)s/assets/icon.png
android.permissions = RECORD_AUDIO
android.api = 35
android.minapi = 26
android.ndk = 27c
android.archs = arm64-v8a
android.ant_path = /usr/share/ant
android.private_storage = True
android.allow_backup = False
android.extra_manifest_xml = %(source.dir)s/AndroidManifest-extra.xml
android.release_artifact = apk
android.accept_sdk_license = True
android.enable_androidx = True

[buildozer]
log_level = 2
warn_on_root = 0
