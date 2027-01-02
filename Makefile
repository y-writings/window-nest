.PHONY: build test app clean uninstall

build:
	swift build

test:
	swift test

app:
	sh scripts/build-app.sh

clean:
	swift package clean

uninstall:
	rm -rf .build/WindowNest.app
