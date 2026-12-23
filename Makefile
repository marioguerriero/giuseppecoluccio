PY ?= python3
PORT ?= 8090

.PHONY: build images pages serve clean

build: images pages

images:
	$(PY) tools/build_images.py

pages:
	$(PY) tools/build.py

# Build and serve dist/ on http://localhost:$(PORT)
serve: build
	$(PY) -m http.server $(PORT) --directory dist

clean:
	rm -rf dist
