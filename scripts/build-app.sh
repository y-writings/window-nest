#!/bin/sh
set -eu

if [ "${YORORAJI_CONFIG_ROOT+x}" ]; then
    identity=$(python3 -I scripts/signing-identity.py)
    unset CODE_SIGN_IDENTITY
else
    identity=${CODE_SIGN_IDENTITY--}
fi

if [ "$identity" = - ]; then
    printf '%s\n' \
        'Warning: ad-hoc signing can invalidate macOS permissions after code changes.' \
        'Set CODE_SIGN_IDENTITY to a signing certificate to keep the app identity stable. See README.md for recovery steps.'
fi
swift build -c release
rm -rf .build/WindowNest.app
mkdir -p .build/WindowNest.app/Contents/MacOS .build/WindowNest.app/Contents/Resources
cp .build/release/WindowNest .build/WindowNest.app/Contents/MacOS/WindowNest
cp Resources/Info.plist .build/WindowNest.app/Contents/Info.plist
codesign --force --sign "$identity" .build/WindowNest.app
