.DEFAULT_GOAL := help
.PHONY: help info l_gsp_course gsp_course tag_hub push l_gsp_course_run l_gsp_course_shell check_docker check_notebooks_docker

IMAGE_GSP_COURSE ?= gsp_course
COURSE_VERSION ?= 0.1
HUB_USER ?= ea42gh
HUB_IMAGE ?= $(HUB_USER)/$(IMAGE_GSP_COURSE)
BASE_IMAGE ?= ea42gh/julia-python-jupyter:1.0
PLATFORMS ?= linux/amd64,linux/arm64
DOCKER_BUILDX_BUILD ?= docker buildx build
NO_CACHE ?= 0
PORT ?= 8888
CONTAINER ?= gsp-course
COURSE_DIR := /home/jovyan/GSP_course
export BUILDX_GIT_INFO := false

ifneq ($(filter 1 true yes,$(NO_CACHE)),)
DOCKER_CACHE_FLAG := --no-cache
endif

# Build and load the host architecture; also prepare the versioned Hub tag.
l_gsp_course:
	$(DOCKER_BUILDX_BUILD) -f binder/Dockerfile.gsp_course --build-arg BASE_IMAGE=$(BASE_IMAGE) --build-arg COURSE_VERSION=$(COURSE_VERSION) -t $(IMAGE_GSP_COURSE):$(COURSE_VERSION) -t $(IMAGE_GSP_COURSE):latest -t $(HUB_IMAGE):$(COURSE_VERSION) --progress=plain $(DOCKER_CACHE_FLAG) --load .

# Like ELA's la_course target: build both architectures and publish to Docker Hub.
gsp_course:
	$(DOCKER_BUILDX_BUILD) --platform $(PLATFORMS) -f binder/Dockerfile.gsp_course --build-arg BASE_IMAGE=$(BASE_IMAGE) --build-arg COURSE_VERSION=$(COURSE_VERSION) -t $(HUB_IMAGE):$(COURSE_VERSION) --progress=plain $(DOCKER_CACHE_FLAG) --push .

tag_hub:
	docker tag $(IMAGE_GSP_COURSE):$(COURSE_VERSION) $(HUB_IMAGE):$(COURSE_VERSION)

# Publish the locally loaded architecture only. Use gsp_course for multiarch.
push: tag_hub
	docker push $(HUB_IMAGE):$(COURSE_VERSION)

# Mount the checkout so notebook edits survive --rm and library edits are live.
l_gsp_course_run:
	docker run --rm -it --name $(CONTAINER) -p 127.0.0.1:$(PORT):8888 --mount "type=bind,source=$(CURDIR),target=$(COURSE_DIR)" $(IMAGE_GSP_COURSE):$(COURSE_VERSION)

l_gsp_course_shell:
	docker run --rm -it --mount "type=bind,source=$(CURDIR),target=$(COURSE_DIR)" $(IMAGE_GSP_COURSE):$(COURSE_VERSION) bash

# Check the baked image, without relying on a host checkout or local environment.
check_docker:
	docker run --rm $(IMAGE_GSP_COURSE):$(COURSE_VERSION) python -m pip check
	docker run --rm $(IMAGE_GSP_COURSE):$(COURSE_VERSION) python -m pytest tests -q

check_notebooks_docker:
	docker run --rm $(IMAGE_GSP_COURSE):$(COURSE_VERSION) python scripts/check_notebooks.py --execute

info:
	@echo Local: $(IMAGE_GSP_COURSE):$(COURSE_VERSION)
	@echo Hub: $(HUB_IMAGE):$(COURSE_VERSION)
	@echo Base: $(BASE_IMAGE)
	@echo Publish platforms: $(PLATFORMS)

help:
	@echo l_gsp_course - build/load local image and versioned Hub tag
	@echo l_gsp_course_run - start JupyterLab with the checkout mounted
	@echo l_gsp_course_shell - open a shell with the checkout mounted
	@echo check_docker / check_notebooks_docker - verify the baked image
	@echo gsp_course - build AMD64 and ARM64 images and publish to Docker Hub
	@echo push - publish only the locally built architecture
	@echo Overrides: COURSE_VERSION=0.1 NO_CACHE=1 PORT=8888
